import os
import requests
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("GOOGLE_API_KEY")

print(f"Checking models for API Key: {api_key[:10]}...")

url = f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}"
resp = requests.get(url)

if resp.status_code == 200:
    models = resp.json().get('models', [])
    print(f"Found {len(models)} models:")
    for m in models:
        print(f" - {m['name']}")
        if "supportedGenerationMethods" in m:
            print(f"   Methods: {m['supportedGenerationMethods']}")
else:
    print(f"Error: {resp.status_code} - {resp.text}")
