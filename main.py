import os
import glob
from pathlib import Path
from dotenv import load_dotenv
from PIL import Image
import requests
import json
import base64
from io import BytesIO
import random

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

import time

def analyze_product_vision(image_path):
    """
    Uses Nano Banana 3 Pro (Gemini 3 Pro Image) to extract product identity.
    If this fails, we return None to stop the process as requested.
    Includes retry logic for rate limits.
    """
    url = f"https://generativelanguage.googleapis.com/v1beta/{VISION_MODEL}:generateContent?key={api_key}"
    headers = {'Content-Type': 'application/json'}
    
    retries = 3
    backoff = 10
    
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
        
        while retries > 0:
            print(f"[LOG] Attempting Analysis with {VISION_MODEL}...")
            response = requests.post(url, headers=headers, json=payload)
            
            if response.status_code == 200:
                result = response.json()
                try:
                    description = result['candidates'][0]['content']['parts'][0]['text']
                    print(f"[LOG] Product Analysis Successful: {description[:100]}...")
                    return description
                except (KeyError, IndexError):
                    print(f"[ERROR] Unexpected response format: {result}")
                    return None
            elif response.status_code == 429:
                print(f"[WARN] Analysis Rate Limit Hit. Waiting {backoff}s...")
                time.sleep(backoff)
                backoff *= 2 # Exponential backoff
                retries -= 1
            else:
                print(f"[ERROR] Product Analysis Failed ({response.status_code}): {response.text}")
                return None
                
        print("[ERROR] Analysis failed after retries.")
        return None

    except Exception as e:
        print(f"[EXCEPTION] Analysis: {e}")
        return None

def generate_image_rest(prompt, output_path):
    """
    Calls the Imagen 4.0 Ultra API (most powerful generator available).
    Includes retry logic for rate limits.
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
    
    retries = 5
    backoff = 20 # Slower start for generation as it's more expensive
    
    try:
        while retries > 0:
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
            elif response.status_code == 429:
                print(f"[WARN] Generation Rate Limit Hit. Waiting {backoff}s...")
                time.sleep(backoff)
                backoff += 10 # Linear backoff for generation
                # retries -= 1 # Infinite retries? No, let's limit it.
            else:
                print(f"[ERROR] Generation Failed ({response.status_code}): {response.text}")
                return False
            
            retries -= 1
            
    except Exception as e:
        print(f"[EXCEPTION] Generation: {e}")

    return False

def generate_variants(base_name, img_path):
    """
    Step-by-step logic: Analyze -> Verify -> Generate for all styles.
    """
    # 1. Identity Analysis (The "Nano Banana 3 Pro" part)
    print(f"\n[LOG] Starting pipeline for: {base_name}")
    
    # Check if ALL variants already exist to potentially skip analysis too?
    # For now, let's just analyze anyway as it might be needed for one missing style.
    # But to be safer/faster: only analyze if at least one style is missing.
    missing_styles = []
    for style_name in STYLE_PRESETS.keys():
        base_output_name = f"{base_name}_{style_name.lower().replace(' ', '_')}"
        output_filename = f"{base_output_name}.png"
        output_path = os.path.join(OUTPUT_DIR, output_filename)
        if not os.path.exists(output_path):
            missing_styles.append((style_name, output_path))
            
    if not missing_styles:
        print(f"[SKIP] All styles exist for {base_name}. Skipping.")
        return

    identity = analyze_product_vision(img_path)
    
    if not identity:
        print(f"[CRITICAL] Analysis failed for {base_name}. Aborting this product.")
        return

    # 2. Iterate through missing styles
    for style_name, output_path in missing_styles:
        style_desc = STYLE_PRESETS[style_name]
        print(f"\n[LOG] Style: {style_name} for {base_name}")
        
        # Add random jitter to stagger parallel requests
        time.sleep(random.uniform(1.0, 5.0))
        
        # 3. Hybrid Prompting
        final_prompt = (
            f"A professional product photography shot of the following item: {identity}. "
            f"The item is placed in a {style_desc}. "
            f"The background and atmosphere are {style_name}, but the product's color, materials, design, and details MUST remain exactly as described. "
            f"Maintain the exact geometry and unique features. Architectural digest level lighting and quality."
        )
        
        generate_image_rest(final_prompt, output_path)

def process_batch(batch_id, image_paths):
    """
    Worker function to process a list of images sequentially within a thread.
    """
    total = len(image_paths)
    print(f"[Group {batch_id}] Started. Queue size: {total} images.")
    
    for idx, img_path in enumerate(image_paths):
        base_name = Path(img_path).stem
        print(f"[Group {batch_id}] Processing item {idx+1}/{total}: {base_name}")
        
        # Call the existing generation logic
        # We catch exceptions here to ensure one bad apple doesn't kill the thread
        try:
            generate_variants(base_name, img_path)
        except Exception as e:
            print(f"[Group {batch_id}] ERROR processing {base_name}: {e}")
            
    print(f"[Group {batch_id}] COMPLETED.")

def main():
    image_files = set()
    for ext in ['*.jpg', '*.jpeg', '*.png', '*.webp']:
        image_files.update(glob.glob(os.path.join(INPUT_DIR, ext)))
        image_files.update(glob.glob(os.path.join(INPUT_DIR, ext.upper())))

    image_list = sorted(list(image_files))
    total_images = len(image_list)

    if not total_images:
        print(f"No images found in {INPUT_DIR}.")
        return

    print(f"[LOG] Found {total_images} images. Preparing 7 parallel queues...")

    # Split into 7 chunks
    num_queues = 7
    chunks = [[] for _ in range(num_queues)]
    for i, img in enumerate(image_list):
        chunks[i % num_queues].append(img)
    
    # Remove empty chunks if any (e.g. if fewer than 7 images)
    chunks = [c for c in chunks if c]

    import concurrent.futures
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(chunks)) as executor:
        futures = []
        for i, chunk in enumerate(chunks):
            # i+1 for 1-based group ID
            futures.append(executor.submit(process_batch, i+1, chunk))
        
        # Wait for all to complete
        concurrent.futures.wait(futures)

    print("[LOG] All parallel processing queues finished.")

if __name__ == "__main__":
    main()
