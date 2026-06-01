import os
from pypdf import PdfReader

# Global status indicators
EASYOCR_AVAILABLE = False
TESSERACT_AVAILABLE = False

# Try loading EasyOCR
try:
    import easyocr
    # Cache reader instance for 'en' language
    reader = easyocr.Reader(['en'], gpu=False) # run on CPU by default for portability
    EASYOCR_AVAILABLE = True
    print("EasyOCR is successfully loaded.")
except Exception as e:
    print(f"EasyOCR not available, falling back. Error: {e}")

# Try loading PyTesseract
try:
    import pytesseract
    import sys
    TESSERACT_AVAILABLE = True
    print("Tesseract fallback is available.")
    
    # Configure Windows binary path automatically
    if sys.platform.startswith('win32'):
        windows_paths = [
            r'C:\Program Files\Tesseract-OCR\tesseract.exe',
            r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe',
            os.path.expanduser(r'~\AppData\Local\Programs\Tesseract-OCR\tesseract.exe')
        ]
        for path in windows_paths:
            if os.path.exists(path):
                pytesseract.pytesseract.tesseract_cmd = path
                print(f"Windows Tesseract executable found at: {path}")
                break
except Exception as e:
    print(f"Tesseract not available. Error: {e}")

def run_image_ocr(image_path: str) -> str:
    """
    Performs OCR on an image. Uses EasyOCR if available, falls back to Tesseract.
    """
    if not os.path.exists(image_path):
        return ""

    # 1. Try EasyOCR
    if EASYOCR_AVAILABLE:
        try:
            results = reader.readtext(image_path)
            # EasyOCR returns a list of tuples: (bounding_box, text, confidence)
            extracted = " ".join([item[1] for item in results])
            if extracted.strip():
                return extracted.strip()
        except Exception as e:
            print(f"EasyOCR failed on {image_path}: {e}. Trying Tesseract fallback...")

    # 2. Fall back to Tesseract
    if TESSERACT_AVAILABLE:
        try:
            from PIL import Image
            img = Image.open(image_path)
            extracted = pytesseract.image_to_string(img)
            if extracted.strip():
                return extracted.strip()
        except Exception as e:
            print(f"Tesseract OCR failed on {image_path}: {e}")

    # No OCR engines worked
    return "No text extracted. (OCR engines failed or no text found)"

def extract_pdf_text(pdf_path: str) -> str:
    """
    Extracts plain text from a PDF file using pypdf.
    """
    if not os.path.exists(pdf_path):
        return ""

    try:
        reader = PdfReader(pdf_path)
        extracted = []
        for i, page in enumerate(reader.pages):
            text = page.extract_text()
            if text:
                extracted.append(text)
        
        full_text = "\n\n".join(extracted).strip()
        if full_text:
            return full_text
    except Exception as e:
        print(f"Failed to parse PDF {pdf_path}: {e}")

    return "No text extracted. (PDF might be scanned/image-only or encrypted)"

def run_ocr_pipeline(file_path: str) -> str:
    """
    Processes a file based on its extension, extracting text.
    Supports JPG, JPEG, PNG, and PDF.
    """
    ext = os.path.splitext(file_path)[1].lower()
    if ext in ['.png', '.jpg', '.jpeg', '.bmp', '.tiff', '.webp']:
        return run_image_ocr(file_path)
    elif ext == '.pdf':
        return extract_pdf_text(file_path)
    return "Unsupported file format for OCR pipeline."
