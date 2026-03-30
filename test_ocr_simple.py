import os
import sys
import uvicorn
import asyncio
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse
import pytesseract
from PIL import Image, ImageEnhance, ImageFilter
import numpy as np
import cv2
import io
import re
from typing import List, Dict, Any, Optional
import logging
import uuid
import time
import pandas as pd
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi import Request
from pathlib import Path
from fuzzywuzzy import fuzz
from fuzzywuzzy import process

# Set up basic logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI()

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Templates
templates = Jinja2Templates(directory="templates")

# Load medicine database
MEDICINE_DB_PATH = os.path.join("data", "medicine_db_clean.csv")
if os.path.exists(MEDICINE_DB_PATH):
    medicines_df = pd.read_csv(MEDICINE_DB_PATH)
    logger.info(f"✅ Loaded medicine database with {len(medicines_df)} entries")
else:
    logger.warning("⚠️ Medicine database not found. Running without medicine matching.")
    medicines_df = pd.DataFrame()

def _preprocess_image_for_ocr(image: Image.Image) -> Image.Image:
    """Enhanced image preprocessing for OCR"""
    try:
        # Convert to OpenCV format
        img_cv = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
        
        # Convert to grayscale
        gray = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)
        
        # Apply thresholding
        _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        
        # Apply dilation and erosion to remove noise
        kernel = np.ones((1, 1), np.uint8)
        img_dilated = cv2.dilate(thresh, kernel, iterations=1)
        img_eroded = cv2.erode(img_dilated, kernel, iterations=1)
        
        # Convert back to PIL Image
        processed_img = Image.fromarray(img_eroded)
        return processed_img
        
    except Exception as e:
        logger.error(f"Error in image preprocessing: {e}")
        return image

def _calculate_confidence(text: str) -> float:
    """Calculate confidence score for OCR result"""
    if not text:
        return 0.0
    
    # Simple confidence calculation based on text characteristics
    score = 0.0
    
    # Check for minimum length
    if len(text) < 5:
        return 0.0
    
    # Add points for text length (up to 30 points)
    score += min(len(text) / 2, 30)
    
    # Add points for common medical terms (up to 20 points)
    medical_terms = ['mg', 'ml', 'tab', 'caps', 'injection', 'syrup', 'drops', 'ointment']
    score += min(sum(2 for term in medical_terms if term in text.lower()), 20)
    
    # Add points for numbers (up to 20 points)
    numbers = re.findall(r'\d+', text)
    score += min(len(numbers) * 2, 20)
    
    # Add points for prescription patterns (up to 30 points)
    patterns = [
        r'\d+\s*(?:mg|ml|mg/ml|mcg|iu|%|x|X)\s*\d+',
        r'\d+\s*(?:tab|tablet|cap|capsule|injection|inj)',
        r'(?:once|twice|thrice|daily|weekly|monthly)',
        r'(?:before|after|with|without)\s*(?:meal|food|breakfast|lunch|dinner)'
    ]
    
    pattern_matches = sum(1 for pattern in patterns if re.search(pattern, text, re.IGNORECASE))
    score += min(pattern_matches * 5, 30)
    
    # Normalize to 0-100 range
    return min(max(score, 0), 100)

@app.post("/scan-text-endpoint")
async def scan_text_endpoint(file: UploadFile = File(...)):
    """Endpoint for scanning text from prescription images"""
    start_time = time.time()
    request_id = str(uuid.uuid4())[:8]
    
    def log_step(step: str, message: str):
        """Helper for structured logging"""
        elapsed = f"+{time.time() - start_time:.2f}s"
        logger.info(f"[{request_id}] [{elapsed}] {step}: {message}")
    
    try:
        log_step("START", f"Processing file: {file.filename}")
        
        # Read and preprocess the image
        file_bytes = await file.read()
        image = Image.open(io.BytesIO(file_bytes)).convert('RGB')
        log_step("LOAD", f"Image loaded: {image.size[0]}x{image.size[1]}")
        
        # Preprocess the image
        preprocessed = _preprocess_image_for_ocr(image)
        log_step("PREPROCESS", "Image preprocessing completed")
        
        # Save preprocessed image for debugging
        debug_path = f"debug_preprocessed_{request_id}.png"
        preprocessed.save(debug_path)
        
        # Use Tesseract to extract text
        text = pytesseract.image_to_string(preprocessed, lang='eng')
        
        if not text.strip():
            log_step("WARNING", "No text detected in the image")
            return JSONResponse(
                status_code=400,
                content={"status": "error", "message": "No text could be detected in the image"}
            )
        
        # Clean up the text
        cleaned_text = '\n'.join(line.strip() for line in text.split('\n') if line.strip())
        
        # Calculate confidence
        confidence = _calculate_confidence(cleaned_text)
        log_step("OCR", f"Extracted text with confidence: {confidence:.1f}%")
        
        return {
            "status": "success",
            "text": cleaned_text,
            "confidence": round(confidence, 2),
            "processing_time_seconds": round(time.time() - start_time, 2),
            "debug": {
                "preprocessed_image": debug_path
            }
        }
        
    except Exception as e:
        error_msg = f"Error processing image: {str(e)}"
        log_step("ERROR", error_msg)
        return JSONResponse(
            status_code=500,
            content={"status": "error", "message": error_msg}
        )

@app.get("/")
async def home(request: Request):
    """Serve the upload form"""
    return templates.TemplateResponse("index.html", {"request": request})

if __name__ == "__main__":
    # Create necessary directories
    os.makedirs("uploads", exist_ok=True)
    os.makedirs("static", exist_ok=True)
    os.makedirs("templates", exist_ok=True)
    
    # Create a simple HTML template if it doesn't exist
    template_path = Path("templates/index.html")
    if not template_path.exists():
        template_path.write_text("""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Prescription OCR</title>
            <style>
                body { font-family: Arial, sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; }
                .container { margin-top: 50px; text-align: center; }
                .upload-box {
                    border: 2px dashed #ccc;
                    padding: 40px;
                    border-radius: 8px;
                    margin: 20px 0;
                    cursor: pointer;
                }
                .upload-box:hover { border-color: #666; }
                #preview { max-width: 100%; margin-top: 20px; display: none; }
                #result { margin-top: 20px; text-align: left; white-space: pre-wrap; }
                .btn {
                    background-color: #4CAF50;
                    color: white;
                    padding: 10px 20px;
                    border: none;
                    border-radius: 4px;
                    cursor: pointer;
                    font-size: 16px;
                }
                .btn:disabled { background-color: #cccccc; }
            </style>
        </head>
        <body>
            <div class="container">
                <h1>Prescription OCR</h1>
                <p>Upload a prescription image to extract text</p>
                
                <form id="uploadForm">
                    <div class="upload-box" id="dropZone">
                        <p>Drag & drop an image here or click to select</p>
                        <input type="file" id="fileInput" accept="image/*" style="display: none;">
                    </div>
                    <img id="preview" alt="Preview">
                    <div>
                        <button type="submit" class="btn" id="submitBtn" disabled>Process Image</button>
                    </div>
                </form>
                
                <div id="result"></div>
            </div>
            
            <script>
                const dropZone = document.getElementById('dropZone');
                const fileInput = document.getElementById('fileInput');
                const preview = document.getElementById('preview');
                const submitBtn = document.getElementById('submitBtn');
                const resultDiv = document.getElementById('result');
                
                // Handle drag and drop
                ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
                    dropZone.addEventListener(eventName, preventDefaults, false);
                });
                
                function preventDefaults(e) {
                    e.preventDefault();
                    e.stopPropagation();
                }
                
                ['dragenter', 'dragover'].forEach(eventName => {
                    dropZone.addEventListener(eventName, highlight, false);
                });
                
                ['dragleave', 'drop'].forEach(eventName => {
                    dropZone.addEventListener(eventName, unhighlight, false);
                });
                
                function highlight() {
                    dropZone.style.borderColor = '#4CAF50';
                }
                
                function unhighlight() {
                    dropZone.style.borderColor = '#ccc';
                }
                
                // Handle file selection
                dropZone.addEventListener('click', () => fileInput.click());
                
                fileInput.addEventListener('change', handleFileSelect);
                dropZone.addEventListener('drop', handleDrop);
                
                function handleFileSelect(e) {
                    const files = e.target.files;
                    handleFiles(files);
                }
                
                function handleDrop(e) {
                    const dt = e.dataTransfer;
                    const files = dt.files;
                    handleFiles(files);
                }
                
                function handleFiles(files) {
                    if (files.length > 0) {
                        const file = files[0];
                        
                        // Show preview
                        const reader = new FileReader();
                        reader.onload = function(e) {
                            preview.src = e.target.result;
                            preview.style.display = 'block';
                            submitBtn.disabled = false;
                        }
                        reader.readAsDataURL(file);
                    }
                }
                
                // Handle form submission
                document.getElementById('uploadForm').addEventListener('submit', async (e) => {
                    e.preventDefault();
                    
                    const file = fileInput.files[0];
                    if (!file) return;
                    
                    const formData = new FormData();
                    formData.append('file', file);
                    
                    submitBtn.disabled = true;
                    submitBtn.textContent = 'Processing...';
                    resultDiv.innerHTML = 'Processing image...';
                    
                    try {
                        const response = await fetch('/scan-text-endpoint', {
                            method: 'POST',
                            body: formData
                        });
                        
                        const result = await response.json();
                        
                        if (result.status === 'success') {
                            resultDiv.innerHTML = `
                                <h3>Extracted Text (Confidence: ${result.confidence.toFixed(1)}%):</h3>
                                <pre>${result.text}</pre>
                                <p><small>Processing time: ${result.processing_time_seconds.toFixed(2)} seconds</small></p>
                            `;
                        } else {
                            resultDiv.innerHTML = `
                                <div style="color: red;">
                                    <h3>Error:</h3>
                                    <p>${result.message || 'An unknown error occurred'}</p>
                                </div>
                            `;
                        }
                    } catch (error) {
                        resultDiv.innerHTML = `
                            <div style="color: red;">
                                <h3>Error:</h3>
                                <p>${error.message}</p>
                            </div>
                        `;
                    } finally {
                        submitBtn.disabled = false;
                        submitBtn.textContent = 'Process Image';
                    }
                });
            </script>
        </body>
        </html>
        """)
    
    # Start the server
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")
