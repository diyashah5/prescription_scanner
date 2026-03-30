import os
import io
import uvicorn
import numpy as np
from fastapi import FastAPI, File, UploadFile, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pathlib import Path
import pytesseract
from PIL import Image, ImageEnhance, ImageFilter
import cv2

# Initialize FastAPI app
app = FastAPI()

# Create necessary directories
os.makedirs("static", exist_ok=True)
os.makedirs("templates", exist_ok=True)
os.makedirs("uploads", exist_ok=True)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Templates
templates = Jinja2Templates(directory="templates")

# Set Tesseract path (update if different on your system)
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

def preprocess_image(image: Image.Image) -> Image.Image:
    """Enhance image for better OCR results"""
    # Convert to OpenCV format
    img_cv = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
    
    # Convert to grayscale
    gray = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)
    
    # Apply adaptive thresholding
    thresh = cv2.adaptiveThreshold(
        gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
        cv2.THRESH_BINARY, 11, 2
    )
    
    # Convert back to PIL Image
    return Image.fromarray(thresh)

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """Serve the main page"""
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    """Handle file upload and process it"""
    try:
        # Read the uploaded file
        contents = await file.read()
        image = Image.open(io.BytesIO(contents)).convert('RGB')
        
        # Save the original image
        upload_path = f"uploads/{file.filename}"
        image.save(upload_path)
        
        # Preprocess and save the enhanced image
        enhanced = preprocess_image(image)
        enhanced_path = "static/enhanced.png"
        enhanced.save(enhanced_path)
        
        # Perform OCR
        text = pytesseract.image_to_string(enhanced, config='--psm 6')
        
        # Clean up the text
        text = '\n'.join(line.strip() for line in text.split('\n') if line.strip())
        
        return JSONResponse({
            "status": "success",
            "text": text,
            "image_url": f"/{enhanced_path}",
            "original_filename": file.filename
        })
        
    except Exception as e:
        return JSONResponse(
            status_code=400,
            content={"status": "error", "message": str(e)}
        )

if __name__ == "__main__":
    # Create HTML template if it doesn't exist
    template_path = Path("templates/index.html")
    if not template_path.exists():
        template_path.parent.mkdir(parents=True, exist_ok=True)
        template_path.write_text("""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Prescription OCR</title>
            <style>
                body { font-family: Arial, sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; }
                .container { margin-top: 20px; }
                .upload-area {
                    border: 2px dashed #ccc;
                    padding: 40px;
                    text-align: center;
                    margin: 20px 0;
                    cursor: pointer;
                    border-radius: 8px;
                }
                .upload-area:hover { border-color: #666; }
                #preview { max-width: 100%; margin-top: 20px; display: none; }
                #result { white-space: pre-wrap; background: #f5f5f5; padding: 15px; border-radius: 5px; }
                .btn {
                    background: #4CAF50;
                    color: white;
                    border: none;
                    padding: 10px 20px;
                    border-radius: 4px;
                    cursor: pointer;
                    font-size: 16px;
                    margin-top: 10px;
                }
                .btn:disabled { background: #cccccc; }
            </style>
        </head>
        <body>
            <div class="container">
                <h1>Prescription OCR</h1>
                <p>Upload a prescription image to extract text</p>
                
                <form id="uploadForm">
                    <div class="upload-area" id="dropZone">
                        <p>Drag & drop an image here or click to select</p>
                        <input type="file" id="fileInput" accept="image/*" style="display: none;">
                    </div>
                    <img id="preview" alt="Preview">
                    <div>
                        <button type="submit" class="btn" id="submitBtn" disabled>Extract Text</button>
                    </div>
                </form>
                
                <h2>Extracted Text:</h2>
                <div id="result">The extracted text will appear here...</div>
                
                <div id="imagePreview" style="margin-top: 20px;">
                    <h3>Processed Image:</h3>
                    <img id="processedImage" style="max-width: 100%; display: none;">
                </div>
            </div>
            
            <script>
                const dropZone = document.getElementById('dropZone');
                const fileInput = document.getElementById('fileInput');
                const preview = document.getElementById('preview');
                const submitBtn = document.getElementById('submitBtn');
                const resultDiv = document.getElementById('result');
                const processedImage = document.getElementById('processedImage');
                
                // Handle drag and drop
                ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
                    dropZone.addEventListener(eventName, preventDefaults, false);
                });
                
                function preventDefaults(e) {
                    e.preventDefault();
                    e.stopPropagation();
                }
                
                // Highlight drop zone when item is dragged over it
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
                    resultDiv.textContent = 'Processing image...';
                    
                    try {
                        const response = await fetch('/upload', {
                            method: 'POST',
                            body: formData
                        });
                        
                        const result = await response.json();
                        
                        if (result.status === 'success') {
                            resultDiv.textContent = result.text;
                            
                            if (result.image_url) {
                                processedImage.src = result.image_url;
                                processedImage.style.display = 'block';
                            }
                        } else {
                            resultDiv.textContent = 'Error: ' + (result.message || 'Unknown error occurred');
                        }
                    } catch (error) {
                        resultDiv.textContent = 'Error: ' + error.message;
                    } finally {
                        submitBtn.disabled = false;
                        submitBtn.textContent = 'Extract Text';
                    }
                });
            </script>
        </body>
        </html>
        """)
    
    # Start the server
    uvicorn.run("web_app:app", host="0.0.0.0", port=8000, reload=True)
