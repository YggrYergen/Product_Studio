# NanoBanana Product Studio

**Professional-Grade Architectural Visualization Automation**

This Python suite transforms standard product photos into high-end, photorealistic architectural visualizations. 
It uses a sophisticated **two-stage AI pipeline** to ensure product identity is preserved while generating premium "Rustic Architectural" environments.

---

## 🚀 Key Features

### 1. Dual-Model Architecture (The "Nano Banana 3 Pro" Pipeline)
- **Stage 1 (Vision):** Uses **Gemini 3 Pro Image** (`gemini-3-pro-image-preview`) to perform a deep technical analysis of your product photo. It extracts precise details about materials, colors, hardware, and geometry.
- **Stage 2 (Generation):** Uses **Imagen 4.0 Ultra** (`imagen-4.0-ultra-generate-001`)—Google's most powerful image model—to generate the final visualization based on the technical analysis and selected style.

### 2. Smart Automation
- **Fail-Safe Processing:** If the AI cannot confidently analyze your product (Stage 1), the process halts for that item. This prevents "hallucinated" generic furniture and ensures only accurate variants are produced.
- **Anti-Overwrite System:** Automatically appends counters (e.g., `_1`, `_2`) to filenames so you never lose a generated image.
- **Batch Processing:** Handles multiple images in the `input_products` folder sequentially.
- **Deduplication:** Smartly handles file extensions to avoid processing the same image twice on case-insensitive systems (Windows/macOS).

### 3. Professional Styles
The system automatically generates variants in three curated architectural styles:
- **Modern Farmhouse**: Clean white shiplap, natural wood beams, soft daylight.
- **Industrial Rustic**: Exposed brick, polished concrete, warm ambient lighting.
- **Nature Architectural**: Stone masonry, large glass walls, golden hour cinematic lighting.

---

## 🛠️ Prerequisites

- **Python 3.12+**
- **Google Cloud API Key** with the **Generative Language API** enabled.
- Access to the **Gemini 3 Pro** and **Imagen 4.0 Ultra** models (usually requires a billed project or specific preview access).

---

## ⚙️ Setup

1.  **Clone/Download** this repository.
2.  **Install Dependencies**:
    ```powershell
    pip install -r requirements.txt
    ```
3.  **Configure Environment**:
    - Create a file named `.env` in the root directory.
    - Add your API key:
      ```env
      GOOGLE_API_KEY=your_actual_api_key_here
      ```
4.  **Prepare Input**:
    - Place your raw product photos (JPG, PNG, WEBP) into the `input_products/` folder.

---

## 📸 Usage

Run the main script:
```powershell
python main.py
```

### The Process:
1.  The script scans `input_products/`.
2.  For each image, it sends it to **Gemini 3 Pro** for analysis.
3.  If analysis succeeds, it generates prompts for all 3 styles.
4.  It sends these prompts to **Imagen 4.0 Ultra**.
5.  Final high-resolution images are saved to `output_variants/`.

---

## ⚠️ Troubleshooting

- **404 Errors**: Usually means your API Key does not have access to the specific model version (e.g. `imagen-4.0-ultra`). Check your Google Cloud Console.
- **Analysis Failed**: The image might be too blurry or the API simply refused the request. The script will skip this file and move to the next.

---

**CONFIDENTIAL - Internal Tool for High-Fidelity Visualization**
