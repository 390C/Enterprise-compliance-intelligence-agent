# ocr_to_raw.py
"""
STEP 1 — Convert scanned PDFs in documents/ → markdown files in raw/

Run once per new document batch:
    python ocr_to_raw.py

Each PDF becomes one .md file in raw/ — immutable source of truth.
The LLM reads raw/ files during compilation but never writes to them.
"""
import os
import sys
import fitz          # PyMuPDF
import pytesseract
from PIL import Image
import numpy as np
import cv2
from datetime import datetime
from config import DOCUMENTS_DIR, RAW_DIR, TESSERACT_CMD

pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD


def is_scanned(page) -> bool:
    return len(page.get_text("text").strip()) < 80


def preprocess(img_array: np.ndarray) -> np.ndarray:
    """Denoise, deskew, binarize for better OCR on low-quality scans."""
    gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
    gray = cv2.fastNlMeansDenoising(gray, h=15)

    # Deskew
    coords = np.column_stack(np.where(gray < 200))
    if len(coords) > 100:
        angle = cv2.minAreaRect(coords.astype(np.float32))[-1]
        if angle < -45:
            angle = 90 + angle
        if abs(angle) > 0.5:
            h, w = gray.shape
            M = cv2.getRotationMatrix2D((w//2, h//2), angle, 1.0)
            gray = cv2.warpAffine(gray, M, (w, h),
                                   flags=cv2.INTER_CUBIC,
                                   borderMode=cv2.BORDER_REPLICATE)

    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return binary


def ocr_page(page) -> str:
    mat = fitz.Matrix(2.5, 2.5)  # 300 DPI equivalent
    pix = page.get_pixmap(matrix=mat, colorspace=fitz.csRGB)
    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
    processed = preprocess(np.array(img))
    # Change lang to "eng+tam" for Tamil documents
    return pytesseract.image_to_string(processed, lang="eng", config="--psm 6 --oem 3").strip()


def pdf_to_markdown(pdf_path: str) -> str:
    """Extract full text from a PDF (handles mixed digital/scanned pages)."""
    doc = fitz.open(pdf_path)
    lines = [
        f"# Source: {os.path.basename(pdf_path)}",
        f"Extracted: {datetime.now().strftime('%Y-%m-%d')}",
        f"Pages: {len(doc)}",
        "---\n",
    ]

    for i, page in enumerate(doc):
        print(f"    Page {i+1}/{len(doc)} — ", end="", flush=True)
        if is_scanned(page):
            text = ocr_page(page)
            method = "OCR"
        else:
            text = page.get_text("text")
            method = "digital"
        print(method)
        lines.append(f"\n## Page {i+1}\n\n{text}")

    doc.close()
    return "\n".join(lines)


def run():
    os.makedirs(DOCUMENTS_DIR, exist_ok=True)
    os.makedirs(RAW_DIR, exist_ok=True)

    pdfs = [f for f in os.listdir(DOCUMENTS_DIR) if f.lower().endswith(".pdf")]
    if not pdfs:
        print(f"No PDFs found in {DOCUMENTS_DIR}/")
        print("Drop your PDFs there and re-run.")
        sys.exit(0)

    # Only process PDFs not yet in raw/
    already_done = {f.replace(".md", ".pdf") for f in os.listdir(RAW_DIR) if f.endswith(".md")}
    new_pdfs = [f for f in pdfs if f not in already_done]

    if not new_pdfs:
        print("All PDFs already processed. Nothing to do.")
        print("(To reprocess, delete the corresponding .md file from raw/)")
        sys.exit(0)

    print(f"Found {len(new_pdfs)} new PDF(s) to process.\n")

    for pdf_file in new_pdfs:
        print(f"📄 {pdf_file}")
        path = os.path.join(DOCUMENTS_DIR, pdf_file)
        markdown = pdf_to_markdown(path)

        # Save to raw/ with .md extension
        out_name = os.path.splitext(pdf_file)[0] + ".md"
        out_path = os.path.join(RAW_DIR, out_name)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(markdown)
        print(f"  ✓ Saved to raw/{out_name}\n")

    print(f"✅ OCR complete. {len(new_pdfs)} file(s) saved to raw/")
    print("   Next step: python compile.py")


if __name__ == "__main__":
    run()
