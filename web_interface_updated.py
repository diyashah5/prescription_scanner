import os
import io
import uvicorn
import numpy as np
import torch
import shutil
from fastapi import FastAPI, File, UploadFile, Request, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pathlib import Path
from PIL import Image, ImageEnhance, ImageFilter
import cv2
import logging
from transformers import TrOCRProcessor, VisionEncoderDecoderModel
from med_matcher import MedicineMatcher
import torch.nn.functional as F

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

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
app = FastAPI()

# Initialize medicine matcher
matcher = MedicineMatcher('data/medicine_db_clean.csv')

# Create necessary directories
os.makedirs("static", exist_ok=True)
os.makedirs("templates", exist_ok=True)
os.makedirs("uploads", exist_ok=True)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Templates
templates = Jinja2Templates(directory="templates")

def preprocess_image(image: Image.Image) -> Image.Image:
    """Enhance image for better OCR results"""
    try:
        # Convert to grayscale
        if image.mode != 'L':
            image = image.convert('L')
        
        # Enhance contrast
        enhancer = ImageEnhance.Contrast(image)
        image = enhancer.enhance(2.0)
        
        # Apply threshold to get binary image
        image = image.point(lambda x: 0 if x < 128 else 255, '1')
        
        return image
    except Exception as e:
        logger.error(f"Error in image preprocessing: {str(e)}")
        return image

async def extract_text_from_image(image: Image.Image) -> str:
    """Extract text from image using TrOCR"""
    try:
        # Preprocess the image
        processed_image = preprocess_image(image)
        
        # Prepare image for the model
        pixel_values = processor(images=processed_image, return_tensors="pt").pixel_values.to(device)
        
        # Generate text
        generated_ids = model.generate(pixel_values, max_length=512)
        generated_text = processor.batch_decode(generated_ids, skip_special_tokens=True)[0]
        
        logger.info("Text extraction successful")
        return generated_text.strip()
    except Exception as e:
        logger.error(f"Error in text extraction: {str(e)}")
        return ""

async def process_prescription_image(file_path: str) -> dict:
    """Process prescription image and return extracted text and matched medicines"""
    try:
        # Read the image
        image = Image.open(file_path).convert('RGB')
        
        # Extract text
        extracted_text = await extract_text_from_image(image)
        if not extracted_text:
            return {
                "status": "error",
                "message": "No text could be extracted from the image"
            }
        
        # Match medicines
        matched_medicines = matcher.extract_medicine_candidates(extracted_text)
        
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
async def read_root():
    with open("templates/index_new.html", "r") as f:
        return f.read()

@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    try:
        # Ensure uploads directory exists
        os.makedirs("uploads", exist_ok=True)
        
        # Save the uploaded file temporarily
        file_path = f"uploads/{file.filename}"
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
            
        # Process the image
        result = await process_prescription_image(file_path)
        
        # Clean up the temporary file
        try:
            os.remove(file_path)
        except Exception as e:
            logger.warning(f"Could not remove temporary file {file_path}: {str(e)}")
            
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing file: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="An error occurred while processing the image")

if __name__ == "__main__":
    uvicorn.run("web_interface_updated:app", host="0.0.0.0", port=8001, reload=True)
