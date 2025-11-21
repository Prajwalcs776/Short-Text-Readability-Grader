import requests
import json

url = "https://api.languagetool.org/v2/check"
data = {
    'text': 'This are a test.',
    'language': 'en-US'
}
try:
    response = requests.post(url, data=data)
    print(f"Status: {response.status_code}")
    print(f"Response: {response.text}")
except Exception as e:
    print(f"Error: {e}")
