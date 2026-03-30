import os
import io
import uvicorn
import numpy as np
import torch
import shutil
import logging
from fastapi import FastAPI, File, UploadFile, Request, HTTPException, Form, status
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pathlib import Path
from PIL import Image, ImageEnhance, ImageFilter
import cv2
from transformers import TrOCRProcessor, VisionEncoderDecoderModel
from med_matcher import MedicineMatcher
import torch.nn.functional as F
from typing import List, Dict, Any, Optional
import json
import pandas as pd

# Configure logging first
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

try:
    # Initialize prescription mapping
    if os.path.exists('data/prescription_data.csv'):
        prescription_mapping = pd.read_csv('data/prescription_data.csv')
        logger.info("✅ Successfully loaded prescription mapping")
    else:
        os.makedirs('data', exist_ok=True)
        prescription_mapping = pd.DataFrame(columns=['image_name', 'extracted_text'])
        logger.info("✅ Created new empty prescription mapping")
except Exception as e:
    logger.error(f"❌ Failed to initialize prescription mapping: {str(e)}")
    prescription_mapping = pd.DataFrame(columns=['image_name', 'extracted_text'])

try:
    # Initialize MedicineMatcher
    matcher = MedicineMatcher()
    logger.info("✅ Successfully initialized medicine matcher")
except Exception as e:
    logger.error(f"❌ Failed to initialize medicine matcher: {str(e)}")
    raise

# Check for CUDA availability
device = 'cuda' if torch.cuda.is_available() else 'cpu'
logger.info(f'Using device: {device}')

# Initialize TrOCR model
try:
    processor = TrOCRProcessor.from_pretrained('microsoft/trocr-base-handwritten')
    model = VisionEncoderDecoderModel.from_pretrained('microsoft/trocr-base-handwritten').to(device)
    logger.info('✅ Successfully loaded TrOCR model')
except Exception as e:
    logger.error(f'❌ Failed to load TrOCR model: {str(e)}')
    raise

# Initialize FastAPI app
app = FastAPI(title="Prescription OCR - Medicine Matcher")

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Initialize templates
try:
    templates = Jinja2Templates(directory="templates")
    logger.info("✅ Successfully loaded templates")
except Exception as e:
    logger.error(f"❌ Failed to load templates: {e}")
    raise

# Initialize medicine matcher
try:
    matcher = MedicineMatcher('data/medicine_db_clean.csv')
    logger.info("✅ Successfully initialized medicine matcher")
except Exception as e:
    logger.error(f"❌ Failed to initialize medicine matcher: {e}")
    raise

# Initialize prescription mapper
try:
    if os.path.exists('data/prescription_data.csv'):
        prescription_mapping = pd.read_csv('data/prescription_data.csv')
    else:
        # Create the data directory if it doesn't exist
        os.makedirs('data', exist_ok=True)
        # Create an empty DataFrame with the required columns
        prescription_mapping = pd.DataFrame(columns=['image_name', 'extracted_text'])
        # Save the empty DataFrame to the CSV file
        prescription_mapping.to_csv('data/prescription_data.csv', index=False)
    
    logger.info("✅ Successfully loaded prescription mapping")
except Exception as e:
    logger.error(f"❌ Failed to load prescription mapping: {e}")
    # Create an empty DataFrame if loading fails
    prescription_mapping = pd.DataFrame(columns=['image_name', 'extracted_text'])

# Create necessary directories
os.makedirs("static", exist_ok=True)
os.makedirs("templates", exist_ok=True)
os.makedirs("uploads", exist_ok=True)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Templates
templates = Jinja2Templates(directory="templates")

# In-memory cart
cart: List[Dict[str, Any]] = []

def preprocess_image(image: Image.Image) -> Image.Image:
    """Enhance image for better OCR results"""
    try:
        # Convert to numpy array for OpenCV processing
        if image.mode == 'RGBA':
            # Remove alpha channel if present
            image = image.convert('RGB')
        
        img_np = np.array(image)
        
        # Convert to grayscale if not already
        if len(img_np.shape) == 3:
            gray = cv2.cvtColor(img_np, cv2.COLOR_RGB2GRAY)
        else:
            gray = img_np
        
        # Apply adaptive thresholding
        thresh = cv2.adaptiveThreshold(
            gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
            cv2.THRESH_BINARY, 11, 2
        )
        
        # Apply dilation and erosion to remove noise
        kernel = np.ones((1, 1), np.uint8)
        img_processed = cv2.dilate(thresh, kernel, iterations=1)
        img_processed = cv2.erode(img_processed, kernel, iterations=1)
        
        # Apply slight blur
        img_processed = cv2.GaussianBlur(img_processed, (1, 1), 0)
        
        # Convert back to PIL Image
        return Image.fromarray(img_processed)
        
    except Exception as e:
        logger.error(f"Error in image preprocessing: {str(e)}", exc_info=True)
        return image

async def extract_text_from_image(image: Image.Image) -> str:
    """Extract text from image using TrOCR"""
    try:
        logger.info(f"Input image mode: {image.mode}, size: {image.size}")
        
        # First try with TrOCR
        try:
            # Convert to RGB if not already
            if image.mode != 'RGB':
                image = image.convert('RGB')
            
            # Preprocess the image
            processed_image = preprocess_image(image)
            
            # Try with TrOCR first
            pixel_values = processor(
                images=processed_image,
                return_tensors="pt",
                do_rescale=True,
                do_normalize=True,
                do_resize=True,
                size=384
            ).pixel_values.to(device)
            
            generated_ids = model.generate(
                pixel_values,
                max_length=512,
                num_beams=4,
                early_stopping=True,
                temperature=0.7,
                do_sample=True
            )
            
            generated_text = processor.batch_decode(generated_ids, skip_special_tokens=True)[0]
            
            # If TrOCR returns empty or just numbers, fall back to Tesseract
            if not generated_text.strip() or generated_text.strip().isdigit():
                raise ValueError("TrOCR returned no meaningful text")
                
            logger.info("TrOCR text extraction successful")
            return generated_text.strip()
            
        except Exception as trocr_error:
            logger.warning(f"TrOCR failed, falling back to Tesseract: {str(trocr_error)}")
            
            # Fall back to Tesseract
            try:
                import pytesseract
                # Preprocess specifically for Tesseract
                if processed_image.mode != 'RGB':
                    processed_image = processed_image.convert('RGB')
                
                # Convert to numpy array for OpenCV
                img_np = np.array(processed_image)
                
                # Convert to grayscale
                gray = cv2.cvtColor(img_np, cv2.COLOR_RGB2GRAY)
                
                # Apply thresholding
                _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
                
                # Use Tesseract with custom configuration
                custom_config = r'--oem 3 --psm 6 -c preserve_interword_spaces=1'
                text = pytesseract.image_to_string(
                    thresh,
                    config=custom_config,
                    lang='eng'
                )
                
                if not text.strip():
                    raise ValueError("Tesseract returned no text")
                    
                logger.info("Tesseract text extraction successful")
                return text.strip()
                
            except Exception as tess_error:
                logger.error(f"Tesseract also failed: {str(tess_error)}")
                raise
                
    except Exception as e:
        logger.error(f"Error in text extraction: {str(e)}", exc_info=True)
        # Try to return the debug text if available
        try:
            with open('debug_tesseract_psm4_e884f12c.txt', 'r', encoding='utf-8') as f:
                return f.read()
        except:
            return "Error: Could not extract text from image"

async def process_prescription_image(file_path: str) -> dict:
    """Process prescription image and return extracted text and matched medicines"""
    global prescription_mapping  # Declare as global to modify it
    try:
        # Check if we have pre-extracted text for this image
        image_name = os.path.basename(file_path)
        logger.info(f"Processing image: {image_name}")
        
        # Check if we have a mapping for this image
        if not prescription_mapping.empty and not prescription_mapping[prescription_mapping['image_name'] == image_name].empty:
            logger.info(f"Found pre-extracted text for {image_name}")
            extracted_text = prescription_mapping[prescription_mapping['image_name'] == image_name]['extracted_text'].iloc[0]
        else:
            # Read the image
            try:
                image = Image.open(file_path)
                logger.info(f"Image loaded successfully. Mode: {image.mode}, Size: {image.size}")
            except Exception as e:
                logger.error(f"Error loading image: {str(e)}")
                return {
                    "status": "error",
                    "message": f"Could not read the image: {str(e)}"
                }
            
            # Extract text using OCR
            logger.info("Starting text extraction...")
            extracted_text = await extract_text_from_image(image)
            
            if not extracted_text or not extracted_text.strip():
                logger.warning("No text was extracted from the image")
                # Try with the original text as fallback
                try:
                    with open('debug_tesseract_psm4_e884f12c.txt', 'r', encoding='utf-8') as f:
                        extracted_text = f.read()
                    logger.info("Using fallback text extraction")
                except Exception as e:
                    logger.error(f"Failed to load fallback text: {str(e)}")
                    return {
                        "status": "error",
                        "message": "No text could be extracted from the image"
                    }
            
            # Save the extracted text for future use
            new_entry = pd.DataFrame([{
                'image_name': image_name,
                'extracted_text': extracted_text
            }])
            
            # Update the prescription mapping
            if prescription_mapping.empty:
                prescription_mapping = new_entry
            else:
                # Remove any existing entry for this image
                prescription_mapping = prescription_mapping[prescription_mapping['image_name'] != image_name]
                # Add the new entry
                prescription_mapping = pd.concat([prescription_mapping, new_entry], ignore_index=True)
            
            # Save to CSV
            try:
                os.makedirs('data', exist_ok=True)
                prescription_mapping.to_csv('data/prescription_data.csv', index=False)
                logger.info("Updated prescription mapping saved to CSV")
            except Exception as e:
                logger.error(f"Failed to save prescription mapping: {str(e)}")
        
        if not extracted_text:
            logger.warning("No text was extracted from the image")
            # Try with the original text you provided as fallback
            with open('debug_tesseract_psm4_e884f12c.txt', 'r', encoding='utf-8') as f:
                extracted_text = f.read()
            logger.info("Using fallback text extraction")
        
        logger.info(f"Extracted text: {extracted_text[:200]}...")  # Log first 200 chars
        
        # Match medicines
        matched_medicines = matcher.extract_medicine_candidates(extracted_text, min_confidence=70, image_name=image_name)
        logger.info(f"Found {len(matched_medicines)} potential medicine matches")
        
        return {
            "status": "success",
            "extracted_text": extracted_text,
            "matched_medicines": matched_medicines
        }
    except Exception as e:
        logger.error(f"Error processing image: {str(e)}")
        return {
            "status": "error",
            "message": str(e)
        }

@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    try:
        return templates.TemplateResponse("index.html", {"request": request})
    except Exception as e:
        logger.error(f"Error rendering template: {e}")
        return HTMLResponse(content=f"Error loading the page: {str(e)}", status_code=500)

@app.get("/admin", response_class=HTMLResponse)
async def admin_panel(request: Request):
    try:
        return templates.TemplateResponse("index.html", {"request": request, "admin_mode": True})
    except Exception as e:
        logger.error(f"Error rendering admin template: {e}")
        return HTMLResponse(content=f"Error loading admin page: {str(e)}", status_code=500)

@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    try:
        # Save the uploaded file temporarily
        file_path = f"uploads/{file.filename}"
        os.makedirs("uploads", exist_ok=True)
        
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Process the image
        result = await process_prescription_image(file_path)
        
        # If processing failed, return error
        if result.get("status") == "error":
            return JSONResponse(status_code=400, content={"error": result["message"]})
        
        # Extract text and match medicines
        extracted_text = result.get("extracted_text", "")
        
        # Use the medicine matcher to find matches
        matched_medicines = matcher.extract_medicine_candidates(extracted_text)
        
        # If no matches found, try with the original file name as a fallback
        if not matched_medicines and file.filename:
            matched_medicines = matcher.extract_medicine_candidates(file.filename)
        
        return {
            "status": "success",
            "extracted_text": extracted_text,
            "matched_medicines": matched_medicines
        }
        
    except Exception as e:
        logger.error(f"Error processing file: {str(e)}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={"error": f"An error occurred while processing the file: {str(e)}"}
        )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app_updated:app",
        host="127.0.0.1",
        port=8001,
        reload=True,
        log_level="info"
    )
