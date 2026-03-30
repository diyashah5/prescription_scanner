from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse
from PIL import Image
from io import BytesIO
import pytesseract
import time
import uuid
import logging
import traceback
import re
import cv2
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Tuple, List, Optional, Dict, Any
from rapidfuzz import fuzz as rapidfuzz_fuzz
import json

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('ocr_service.log')
    ]
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(title="High-Accuracy Prescription OCR")

# Load medicine database
MEDICINE_DB_PATH = Path(__file__).parent / 'data' / 'medicine_db_clean.csv'
MEDICINE_DB = None
def load_medicine_db():
    """Load and prepare the medicine database"""
    try:
        df = pd.read_csv(MEDICINE_DB_PATH, encoding='utf-8')
        # Clean and prepare medicine names for matching
        df['clean_generic'] = df['Generic Name'].str.lower().str.replace(r'[^a-z0-9\s]', '', regex=True)
        df['clean_brand'] = df['Brand Name'].fillna('').str.lower().str.replace(r'[^a-z0-9\s]', '', regex=True)
        return df
    except Exception as e:
        logger.error(f"Failed to load medicine database: {str(e)}")
        return pd.DataFrame()

# Load medicine database on startup
MEDICINE_DB = load_medicine_db()

def find_medicines_in_text(text: str, threshold: int = 80) -> List[Dict[str, Any]]:
    """Find medicine names in the extracted text using fuzzy matching"""
    if MEDICINE_DB.empty:
        return []
    
    # Clean the input text
    clean_text = text.lower()
    clean_text = re.sub(r'[^a-z0-9\s]', ' ', clean_text)
    
    found_medicines = []
    
    # Check for matches in generic names
    for _, row in MEDICINE_DB.iterrows():
        # Check generic name
        if isinstance(row['clean_generic'], str) and row['clean_generic']:
            ratio = rapidfuzz_fuzz.token_set_ratio(clean_text, row['clean_generic'])
            if ratio >= threshold:
                found_medicines.append({
                    'name': row['Generic Name'],
                    'type': 'generic',
                    'confidence': ratio,
                    'details': {
                        'Brand Name': row['Brand Name'],
                        'Dosage': row['Dosage'],
                        'Use of Medicine': row['Use of Medicine'],
                        'MRP': row['MRP']
                    }
                })
        
        # Check brand name if available
        if isinstance(row['clean_brand'], str) and row['clean_brand']:
            ratio = rapidfuzz_fuzz.token_set_ratio(clean_text, row['clean_brand'])
            if ratio >= threshold:
                found_medicines.append({
                    'name': row['Brand Name'],
                    'type': 'brand',
                    'confidence': ratio,
                    'details': {
                        'Generic Name': row['Generic Name'],
                        'Dosage': row['Dosage'],
                        'Use of Medicine': row['Use of Medicine'],
                        'MRP': row['MRP']
                    }
                })
    
    # Sort by confidence (highest first) and remove duplicates
    seen = set()
    unique_medicines = []
    for med in sorted(found_medicines, key=lambda x: x['confidence'], reverse=True):
        key = (med['name'], med['type'])
        if key not in seen:
            seen.add(key)
            unique_medicines.append(med)
    
    return unique_medicines

# Configure Tesseract parameters for better accuracy
TESSERACT_CONFIG = r'--oem 3 --psm 6 -c '
TESSERACT_CONFIG += r'tessedit_pageseg_mode=6 '
TESSERACT_CONFIG += r'load_system_dawg=0 load_freq_dawg=0 '
TESSERACT_CONFIG += r'textord_min_linesize=2.5 textord_max_linesize=10 '
TESSERACT_CONFIG += r'tessedit_adapt_to_char_fragments=1 '
TESSERACT_CONFIG += r'textord_min_xheight=10 textord_heavy_nr=1 '
TESSERACT_CONFIG += r'preserve_interword_spaces=1 '
TESSERACT_CONFIG += r'user_defined_dpi=300 '
TESSERACT_CONFIG += r'tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-.,:;()%$#@!&* '
TESSERACT_CONFIG += r'debug_file=nul'

def _preprocess_image_for_ocr(image: Image.Image) -> Image.Image:
    """Enhanced image preprocessing pipeline for OCR"""
    try:
        # Convert to OpenCV format
        img_cv = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
        
        # 1. Convert to grayscale
        gray = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)
        
        # 2. Resize if image is too large or too small
        height, width = gray.shape
        if max(width, height) > 2000:
            scale = 2000.0 / max(width, height)
            gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
        elif min(width, height) < 300:
            scale = 300.0 / min(width, height)
            gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
        
        # 3. Apply bilateral filter for noise reduction while preserving edges
        denoised = cv2.bilateralFilter(gray, 9, 75, 75)
        
        # 4. Apply adaptive histogram equalization
        clahe = cv2.createCLAHE(clipLimit=4.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(denoised)
        
        # 5. Adaptive thresholding with Gaussian
        thresh = cv2.adaptiveThreshold(
            enhanced, 255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY, 11, 7
        )
        
        # 6. Noise removal with morphological operations
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
        processed = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
        
        # 7. Sharpen the image
        kernel = np.array([[-1, -1, -1],
                          [-1, 9, -1],
                          [-1, -1, -1]])
        sharpened = cv2.filter2D(processed, -1, kernel)
        
        # 8. Convert back to PIL Image
        return Image.fromarray(sharpened)
        
    except Exception as e:
        logger.error(f"Error in image preprocessing: {e}")
        return image  # Return original if preprocessing fails

def _calculate_confidence(text: str) -> float:
    """Calculate confidence score based on text characteristics"""
    if not text:
        return 0.0
    
    score = 50.0  # Base score
    
    # Longer text is generally better
    score += min(len(text) / 10, 30)
    
    # Check for common medical terms
    medical_terms = ['mg', 'ml', 'tab', 'caps', 'injection', 'syrup', 'drops', 'ointment']
    score += sum(10 for term in medical_terms if term in text.lower())
    
    # Check for numbers (dosages, quantities)
    if re.search(r'\d+', text):
        score += 10
    
    # Check for common prescription patterns
    if re.search(r'\d+\s*(mg|ml|mg/ml|mcg|iu|%|x|X)\s*\d+', text, re.IGNORECASE):
        score += 15
    
    # Normalize to 0-100 range
    return min(max(score, 0), 100)

@app.post("/scan-text-only")
async def scan_text_only(file: UploadFile = File(...), min_confidence: int = 70):
    """
    High-accuracy OCR endpoint that processes prescription images and extracts medicine information.
    
    Args:
        file: Prescription image file
        min_confidence: Minimum confidence threshold for medicine matching (0-100)
        
    Returns:
        JSON with extracted text and matched medicines
    """
    start_time = time.time()
    request_id = str(uuid.uuid4())[:8]
    
    def log_step(step: str, message: str, details: str = ""):
        """Helper for structured logging"""
        elapsed = f"+{time.time() - start_time:.2f}s"
        logger.info(f"[{request_id}] [{elapsed}] {step}: {message}")
        if details:
            logger.debug(f"[{request_id}] Details: {details}")
            
    # Validate min_confidence
    min_confidence = max(0, min(100, min_confidence))
    
    try:
        log_step("START", f"Processing file: {file.filename}")
        
        # Read and preprocess the image
        file_bytes = await file.read()
        image = Image.open(BytesIO(file_bytes)).convert('RGB')  # Ensure RGB mode
        log_step("LOAD", f"Image loaded: {image.size[0]}x{image.size[1]}")
        
        # Preprocess the image
        preprocessed = _preprocess_image_for_ocr(image)
        log_step("PREPROCESS", "Image preprocessing completed")
        
        # Save preprocessed image for debugging
        debug_path = f"debug_preprocessed_{request_id}.png"
        preprocessed.save(debug_path)
        
        results = []
        
        # Define different Tesseract configurations to try
        tesseract_configs = [
            (6, "Single uniform block of text"),
            (11, "Sparse text with OSD"),
            (4, "Single column of text"),
            (3, "Fully automatic page segmentation"),
            (1, "Automatic page segmentation with OSD")
        ]
        
        for psm, desc in tesseract_configs:
            try:
                config = re.sub(r'--psm \\d+', f'--psm {psm}', TESSERACT_CONFIG)
                text = pytesseract.image_to_string(
                    preprocessed,
                    config=config,
                    timeout=30
                ).strip()
                
                if text:
                    # Clean up the text
                    cleaned_text = '\n'.join(
                        line.strip() 
                        for line in text.split('\n') 
                        if line.strip()
                    )
                    
                    # Calculate confidence
                    confidence = _calculate_confidence(cleaned_text)
                    method_name = f"tesseract_psm{psm}"
                    results.append((cleaned_text, confidence, method_name))
                    
                    log_step(
                        "OCR", 
                        f"{method_name}: {confidence:.1f}% confidence ({len(cleaned_text)} chars)",
                        f"First 100 chars: {cleaned_text[:100]}..."
                    )
                    
                    # Save intermediate result for debugging
                    with open(f"debug_{method_name}_{request_id}.txt", 'w', encoding='utf-8') as f:
                        f.write(cleaned_text)
                        
            except Exception as e:
                log_step(
                    "WARNING", 
                    f"Tesseract PSM{psm} failed",
                    f"{str(e)}\n{traceback.format_exc()}"
                )
        
        # If no results, try with a simpler configuration
        if not results:
            log_step("WARNING", "All Tesseract methods failed, trying with default config")
            try:
                text = pytesseract.image_to_string(preprocessed).strip()
                if text:
                    cleaned_text = '\n'.join(line.strip() for line in text.split('\n') if line.strip())
                    confidence = _calculate_confidence(cleaned_text)
                    results.append((cleaned_text, confidence, "tesseract_default"))
                    log_step("OCR", f"Tesseract Default: {confidence:.1f}% confidence")
            except Exception as e:
                log_step("ERROR", "Default Tesseract config also failed", str(e))
        
        # If still no results, raise an error
        if not results:
            log_step("ERROR", "All OCR methods failed completely")
            raise HTTPException(
                status_code=400, 
                detail="Could not extract any text from the image using any OCR method"
            )
        
        # Sort results by confidence and text length
        results.sort(key=lambda x: (x[1], len(x[0])), reverse=True)
        best_text, confidence, method = results[0]
        
        # Find medicines in the extracted text
        medicines = find_medicines_in_text(best_text, min_confidence)
        log_step(
            "MEDICINE_MATCH", 
            f"Found {len(medicines)} potential medicines",
            json.dumps(medicines, indent=2) if medicines else "No medicines found"
        )
        
        # Prepare response
        response = {
            "status": "success",
            "method": method,
            "confidence": confidence,
            "text": best_text,
            "medicines": medicines,
            "processing_time_seconds": round(time.time() - start_time, 2),
            "debug": {
                "preprocessed_image": debug_path,
                "all_results": [
                    {"method": m, "confidence": c, "text_length": len(t)}
                    for t, c, m in results
                ]
            }
        }
        
        log_step("COMPLETE", "Request processed successfully")
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        error_msg = f"Unexpected error: {str(e)}"
        log_step("ERROR", error_msg, traceback.format_exc())
        raise HTTPException(status_code=500, detail=error_msg)

if __name__ == "__main__":
    import uvicorn
    import asyncio
    
    config = uvicorn.Config(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info",
        reload=True
    )
    server = uvicorn.Server(config)
    
    try:
        print("Starting OCR server on http://127.0.0.1:8000")
        print("Press Ctrl+C to stop the server")
        asyncio.run(server.serve())
    except KeyboardInterrupt:
        print("\nStopping server...")
    except Exception as e:
        print(f"Error: {str(e)}")
    finally:
        print("Server stopped")
