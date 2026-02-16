import os
import requests
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("GOOGLE_API_KEY")

url = f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}"
resp = requests.get(url)

if resp.status_code == 200:
    models = resp.json().get('models', [])
    print("PRO/ULTRA MODELS FOUND:")
    for m in models:
        name = m['name']
        if "image-preview" in name.lower() or "ultra" in name.lower():
            print(f" - {name}")
            if "supportedGenerationMethods" in m:
                print(f"   Methods: {m['supportedGenerationMethods']}")
else:
    print(f"Error: {resp.status_code} - {resp.text}")
