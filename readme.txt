Readability Grader & Grammar Corrector
======================================

This application analyzes text for readability, provides grade levels, and offers AI-powered grammar correction and rewriting.

Prerequisites
-------------
- Python 3.7 or higher installed on your system.
- Internet connection (for AI grammar correction).

Installation
------------
1. Open a terminal or command prompt.
2. Navigate to the project directory containing this file.
3. Install the required dependencies by running:
   
   pip install -r requirements.txt

Running the Application
-----------------------
1. In the terminal, run the following command:

   python app.py

2. You will see output indicating the server is running (usually "Running on http://127.0.0.1:5000").
3. Open your web browser and go to:

   http://127.0.0.1:5000

Usage
-----
1. **Analyze Text**: Paste text or upload a PDF/TXT file and click "Analyze Text" to see readability scores and grammar errors (marked with a red "GRAMMAR" tag).
2. **Fix Grammar**: Click "Fix Grammar & Improve" to automatically correct errors using AI.
3. **Export**: After correction, use the "Download TXT" or "Download PDF" buttons to save the improved text.

Troubleshooting
---------------
- If you see a "TemplateNotFound" error, ensure the `templates` folder exists and contains `index.html`.
- If AI correction fails, check your internet connection (it uses the public LanguageTool API).
