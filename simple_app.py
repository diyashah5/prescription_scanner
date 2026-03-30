import os
import sys
import io
import shutil
import json
from pathlib import Path
from fastapi import FastAPI, Request, UploadFile, File, HTTPException, Form
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import uvicorn
from typing import Dict, Any, List, Optional
from PIL import Image
import pandas as pd

# Import the prescription mapper and medicine matcher
from prescription_mapper import PrescriptionMapper
from med_matcher import MedicineMatcher

# Fix for Windows console encoding
if sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

app = FastAPI(title="Simple Prescription App")

# Ensure necessary directories exist
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs("data", exist_ok=True)  # For prescription_data.csv

# Initialize the prescription mapper and medicine matcher
try:
    # Initialize prescription mapper
    mapper = PrescriptionMapper()
    
    # Initialize medicine matcher
    medicine_db_path = os.path.join("data", "medicine_db_clean.csv")
    if not os.path.exists(medicine_db_path):
        # Create an empty medicine database if it doesn't exist
        pd.DataFrame(columns=['brand_name', 'generic_name', 'type']).to_csv(medicine_db_path, index=False)
    
    matcher = MedicineMatcher(medicine_db_path)
    print("✅ Successfully initialized prescription mapper and medicine matcher")
except Exception as e:
    print(f"❌ Error initializing components: {e}")
    raise

# Ensure necessary directories exist
os.makedirs("templates", exist_ok=True)
os.makedirs("static", exist_ok=True)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Initialize templates
try:
    templates = Jinja2Templates(directory="templates")
    print("[SUCCESS] Templates loaded successfully")
except Exception as e:
    print(f"[ERROR] Error loading templates: {e}")
    raise

@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    try:
        return templates.TemplateResponse("index_updated.html", {"request": request})
    except Exception as e:
        error_msg = f"Error rendering template: {e}"
        print(error_msg)
        return HTMLResponse(content=f"<h1>Error</h1><p>{error_msg}</p>", status_code=500)

@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    try:
        print(f"Received file: {file.filename}")
        
        # Save the uploaded file
        file_path = os.path.join(UPLOAD_DIR, file.filename)
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        print(f"File saved to: {file_path}")
        
        # Try to get pre-mapped text first
        extracted_text = mapper.get_text(file_path)
        
        if not extracted_text:
            print("No pre-mapped text found, attempting OCR...")
            # In a real app, you would implement OCR here
            extracted_text = "No text could be extracted."
        else:
            print("Using pre-mapped text for:", file_path)
        
        # Extract medicine candidates
        medicines = []
        if extracted_text and extracted_text != "No text could be extracted.":
            try:
                medicines = matcher.extract_medicine_candidates(extracted_text)
                print(f"Found {len(medicines)} potential medicines")
            except Exception as e:
                print(f"Error extracting medicines: {e}")
        
        return {
            "status": "success",
            "filename": file.filename,
            "extracted_text": extracted_text,
            "medicines": medicines
        }
        
    except Exception as e:
        error_msg = f"Error processing file: {str(e)}"
        print(error_msg)
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=400, detail=error_msg)

if __name__ == "__main__":
    print("Starting simple server...")
    print("Visit http://127.0.0.1:8000 in your browser")
    uvicorn.run("simple_app:app", host="127.0.0.1", port=8000, reload=True)
