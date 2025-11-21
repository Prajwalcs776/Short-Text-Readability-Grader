from flask import Flask, render_template, request, jsonify, send_file, Response
import syllapy
import re
import PyPDF2
import requests
import io
import os
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.utils import ImageReader

app = Flask(__name__)

def extract_text_from_file(file):
    if file.filename.endswith('.pdf'):
        try:
            pdf_reader = PyPDF2.PdfReader(file)
            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text() + "\n"
            return text
        except Exception as e:
            return f"Error reading PDF: {str(e)}"
    elif file.filename.endswith('.txt'):
        try:
            return file.read().decode('utf-8')
        except Exception as e:
            return f"Error reading text file: {str(e)}"
    return ""

def get_grammar_suggestions(text):
    try:
        url = "https://api.languagetool.org/v2/check"
        data = {
            'text': text,
            'language': 'en-US'
        }
        response = requests.post(url, data=data)
        result = response.json()
        
        suggestions = []
        for match in result.get('matches', []):
            suggestions.append({
                "type": "grammar_error",
                "text": match['context']['text'][match['context']['offset']:match['context']['offset'] + match['context']['length']],
                "message": match['message'],
                "replacement": match['replacements'][0]['value'] if match['replacements'] else None
            })
        return suggestions
    except Exception:
        return []

def calculate_readability(text, include_grammar=False):
    if not text or not text.strip():
        return {"grade": 0, "reading_ease": 0, "suggestions": []}
    
    words = re.findall(r'\b\w+\b', text)
    sentences = re.split(r'[.!?]+', text)
    sentences = [s for s in sentences if s.strip()]
    
    num_words = len(words)
    num_sentences = len(sentences)
    num_syllables = sum(syllapy.count(w) for w in words)
    
    if num_words == 0 or num_sentences == 0:
        return {"grade": 0, "reading_ease": 0, "suggestions": []}

    # Flesch-Kincaid Grade Level
    grade = 0.39 * (num_words / num_sentences) + 11.8 * (num_syllables / num_words) - 15.59
    
    # Flesch Reading Ease
    reading_ease = 206.835 - 1.015 * (num_words / num_sentences) - 84.6 * (num_syllables / num_words)

    suggestions = []
    
    # Grammar suggestions
    if include_grammar:
        grammar_suggestions = get_grammar_suggestions(text)
        suggestions.extend(grammar_suggestions)

    # Long sentence detection
    for s in sentences:
        s_words = re.findall(r'\b\w+\b', s)
        if len(s_words) > 25:
            suggestions.append({
                "type": "long_sentence",
                "text": s.strip(),
                "message": "Consider splitting this long sentence."
            })

    # Complex word detection
    for w in words:
        if syllapy.count(w) >= 4:
             suggestions.append({
                "type": "complex_word",
                "text": w,
                "message": "Consider using a simpler word."
            })

    return {
        "grade": round(grade, 1),
        "reading_ease": round(reading_ease, 1),
        "suggestions": suggestions
    }

def correct_grammar_with_tool(text):
    try:
        url = "https://api.languagetool.org/v2/check"
        data = {
            'text': text,
            'language': 'en-US'
        }
        response = requests.post(url, data=data)
        result = response.json()
        
        # Apply corrections
        corrected_text = text
        # Sort matches by offset in descending order to avoid shifting indices
        matches = sorted(result.get('matches', []), key=lambda x: x['offset'], reverse=True)
        
        for match in matches:
            offset = match['offset']
            length = match['length']
            replacements = match['replacements']
            
            if replacements:
                replacement = replacements[0]['value']
                corrected_text = corrected_text[:offset] + replacement + corrected_text[offset + length:]
                
        return corrected_text
    except Exception as e:
        return f"Correction Error: {str(e)}"

def generate_pdf(text):
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter
    
    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, height - 50, "Corrected Text")
    
    c.setFont("Helvetica", 12)
    text_object = c.beginText(50, height - 80)
    
    # Simple text wrapping
    lines = text.split('\n')
    for line in lines:
        # Wrap long lines manually if needed, for now just basic split
        # A robust solution would use reportlab's Paragraph or simple split
        words = line.split(' ')
        current_line = ""
        for word in words:
            if c.stringWidth(current_line + " " + word, "Helvetica", 12) < (width - 100):
                current_line += " " + word
            else:
                text_object.textLine(current_line)
                current_line = word
        text_object.textLine(current_line)
        
    c.drawText(text_object)
    c.showPage()
    c.save()
    buffer.seek(0)
    return buffer

@app.route('/', methods=['GET', 'POST'])
def index():
    text = ""
    results = None
    corrected_text = ""
    corrected_results = None
    error = ""

    if request.method == 'POST':
        action = request.form.get('action')
        text = request.form.get('text', '')
        
        # Handle File Upload
        if 'file' in request.files:
            file = request.files['file']
            if file.filename:
                extracted = extract_text_from_file(file)
                if extracted.startswith("Error"):
                    error = extracted
                else:
                    text = extracted

        # Handle Actions
        if action == 'analyze':
            # Include grammar check in analysis
            results = calculate_readability(text, include_grammar=True)
        
        elif action == 'fix':
            corrected_text = correct_grammar_with_tool(text)
            if corrected_text.startswith("Correction Error"):
                error = corrected_text
                results = calculate_readability(text, include_grammar=True)
            else:
                results = calculate_readability(text, include_grammar=True)
                corrected_results = calculate_readability(corrected_text)

        elif action == 'download':
            download_text = request.form.get('corrected_text_content', '')
            return Response(
                download_text,
                mimetype="text/plain",
                headers={"Content-disposition": "attachment; filename=corrected_text.txt"}
            )
            
        elif action == 'download_pdf':
            download_text = request.form.get('corrected_text_content', '')
            pdf_buffer = generate_pdf(download_text)
            return send_file(
                pdf_buffer,
                as_attachment=True,
                download_name='corrected_text.pdf',
                mimetype='application/pdf'
            )

    return render_template('index.html', text=text, results=results, corrected_text=corrected_text, corrected_results=corrected_results, error=error)

if __name__ == '__main__':
    app.run(debug=True)
