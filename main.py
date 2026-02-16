import os
import glob
from pathlib import Path
from dotenv import load_dotenv
from PIL import Image
import requests
import json
import base64
from io import BytesIO

# ==========================================
# CONFIGURATION SECTION
# ==========================================
MODE = "BATCH"
INPUT_DIR = "input_products"
OUTPUT_DIR = "output_variants"

# The high-end models found in your project's allowed list
# Nano Banana 3 Pro / Gemini 3 Pro Image for analysis & generation
VISION_MODEL = "models/gemini-3-pro-image-preview" 
IMAGEN_MODEL = "models/imagen-4.0-ultra-generate-001" 

STYLE_PRESETS = {
    "Modern Farmhouse": "high-end interior design photography, modern farmhouse style, white shiplap walls, exposed natural wood beams, soft daylight pouring through large windows, neutral color palette, architectural digest quality.",
    "Industrial Rustic": "loft-style interior, exposed brick walls, polished concrete floor, warm ambient lighting, iron fixtures, cozy but sophisticated atmosphere.",
    "Nature Architectural": "luxury rustic home, large glass walls looking out to a forest, stone masonry walls, warm timber accents, golden hour lighting, cinematic composition."
}

# ==========================================
# INITIALIZATION
# ==========================================
load_dotenv()
api_key = os.getenv("GOOGLE_API_KEY")

# Ensure directories exist
Path(INPUT_DIR).mkdir(exist_ok=True)
Path(OUTPUT_DIR).mkdir(exist_ok=True)

def analyze_product_vision(image_path):
    """
    Uses Nano Banana 3 Pro (Gemini 3 Pro Image) to extract product identity.
    If this fails, we return None to stop the process as requested.
    """
    url = f"https://generativelanguage.googleapis.com/v1beta/{VISION_MODEL}:generateContent?key={api_key}"
    headers = {'Content-Type': 'application/json'}
    
    try:
        with open(image_path, "rb") as f:
            img_data = base64.b64encode(f.read()).decode('utf-8')
            
        payload = {
            "contents": [{
                "parts": [
                    {"text": "Analyze this furniture product image. Provide a concise but extremely detailed technical description of the item itself (type, color, material, hardware, finish, geometry, specific features like glass panes or wood knots). Focus ONLY on the product, ignore the background. Avoid flowery language."},
                    {"inline_data": {"mime_type": "image/jpeg", "data": img_data}}
                ]
            }]
        }
        
        print(f"[LOG] Attempting Analysis with {VISION_MODEL}...")
        response = requests.post(url, headers=headers, json=payload)
        
        if response.status_code == 200:
            result = response.json()
            description = result['candidates'][0]['content']['parts'][0]['text']
            print(f"[LOG] Product Analysis Successful: {description[:100]}...")
            return description
        else:
            print(f"[ERROR] Product Analysis Failed ({response.status_code}): {response.text}")
            return None
    except Exception as e:
        print(f"[EXCEPTION] Analysis: {e}")
        return None

def generate_image_rest(prompt, output_path):
    """
    Calls the Imagen 4.0 Ultra API (most powerful generator available).
    """
    headers = {'Content-Type': 'application/json'}
    url = f"https://generativelanguage.googleapis.com/v1beta/{IMAGEN_MODEL}:predict?key={api_key}"
    
    payload = {
        "instances": [{"prompt": prompt}],
        "parameters": {
            "sampleCount": 1,
            "aspectRatio": "1:1",
            "outputMimeType": "image/png"
        }
    }
    
    try:
        print(f"[LOG] Generating with {IMAGEN_MODEL}...")
        response = requests.post(url, headers=headers, json=payload)
        
        if response.status_code == 200:
            result = response.json()
            predictions = result.get('predictions', [])
            if predictions:
                b64_data = predictions[0].get('bytesBase64Encoded')
                if b64_data:
                    img_data = base64.b64decode(b64_data)
                    img = Image.open(BytesIO(img_data))
                    img.save(output_path)
                    print(f"[SUCCESS] Image saved: {output_path}")
                    return True
        else:
            print(f"[ERROR] Generation Failed ({response.status_code}): {response.text}")
            
    except Exception as e:
        print(f"[EXCEPTION] Generation: {e}")

    return False

def generate_variants(base_name, img_path):
    """
    Step-by-step logic: Analyze -> Verify -> Generate for all styles.
    """
    # 1. Identity Analysis (The "Nano Banana 3 Pro" part)
    print(f"\n[LOG] Starting pipeline for: {base_name}")
    identity = analyze_product_vision(img_path)
    
    if not identity:
        print(f"[CRITICAL] Analysis failed for {base_name}. Aborting this product.")
        return

    # 2. Iterate through all defined styles
    for style_name, style_desc in STYLE_PRESETS.items():
        print(f"\n[LOG] Style: {style_name}")
        
        # 3. Hybrid Prompting
        final_prompt = (
            f"A professional product photography shot of the following item: {identity}. "
            f"The item is placed in a {style_desc}. "
            f"The background and atmosphere are {style_name}, but the product's color, materials, design, and details MUST remain exactly as described. "
            f"Maintain the exact geometry and unique features. Architectural digest level lighting and quality."
        )
        
        # 4. Generate unique filename (no overwriting)
        base_output_name = f"{base_name}_{style_name.lower().replace(' ', '_')}"
        output_filename = f"{base_output_name}.png"
        output_path = os.path.join(OUTPUT_DIR, output_filename)
        
        counter = 1
        while os.path.exists(output_path):
            output_filename = f"{base_output_name}_{counter}.png"
            output_path = os.path.join(OUTPUT_DIR, output_filename)
            counter += 1
            
        generate_image_rest(final_prompt, output_path)

def main():
    image_files = set()
    for ext in ['*.jpg', '*.jpeg', '*.png', '*.webp']:
        image_files.update(glob.glob(os.path.join(INPUT_DIR, ext)))
        image_files.update(glob.glob(os.path.join(INPUT_DIR, ext.upper())))

    if not image_files:
        print(f"No images found in {INPUT_DIR}.")
        return

    print(f"[LOG] Batch processing {len(image_files)} unique products using Nano Banana 3 Pro pipeline...")

    for img_path in image_files:
        base_name = Path(img_path).stem
        generate_variants(base_name, img_path)

if __name__ == "__main__":
    main()
