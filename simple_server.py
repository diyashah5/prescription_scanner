from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from fastapi.requests import Request
import os
import shutil
from pathlib import Path

app = FastAPI()

# Create necessary directories
os.makedirs("uploads", exist_ok=True)
os.makedirs("static", exist_ok=True)
os.makedirs("templates", exist_ok=True)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Prescription OCR Test</title>
        <style>
            body { font-family: Arial, sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; }
            .container { text-align: center; margin-top: 50px; }
            .btn { 
                background: #3498db; 
                color: white; 
                border: none; 
                padding: 10px 20px; 
                border-radius: 5px; 
                cursor: pointer; 
                font-size: 16px;
                margin: 10px;
            }
            #preview { max-width: 100%; margin: 20px 0; display: none; }
            #result { margin-top: 20px; text-align: left; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>Prescription OCR Test</h1>
            <input type="file" id="fileInput" accept="image/*">
            <button class="btn" onclick="processImage()">Process Image</button>
            <img id="preview" />
            <div id="result"></div>
        </div>
        <script>
            let selectedFile = null;
            
            document.getElementById('fileInput').addEventListener('change', function(e) {
                const file = e.target.files[0];
                if (file) {
                    selectedFile = file;
                    const reader = new FileReader();
                    reader.onload = function(e) {
                        const preview = document.getElementById('preview');
                        preview.src = e.target.result;
                        preview.style.display = 'block';
                    }
                    reader.readAsDataURL(file);
                }
            });
            
            async function processImage() {
                if (!selectedFile) {
                    alert('Please select an image first');
                    return;
                }
                
                const formData = new FormData();
                formData.append('file', selectedFile);
                
                try {
                    const response = await fetch('/upload', {
                        method: 'POST',
                        body: formData
                    });
                    
                    const result = await response.json();
                    document.getElementById('result').innerHTML = 
                        `<h3>Extracted Text:</h3>
                         <pre>${result.extracted_text || 'No text found'}</pre>
                         <h3>Matched Medicines:</h3>
                         <pre>${JSON.stringify(result.matched_medicines || [], null, 2)}</pre>`;
                } catch (error) {
                    console.error('Error:', error);
                    document.getElementById('result').innerHTML = 
                        `<div style="color: red;">Error processing image: ${error.message}</div>`;
                }
            }
        </script>
    </body>
    </html>
    """

@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    try:
        # Save the uploaded file
        file_path = f"uploads/{file.filename}"
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # For now, return a simple response
        return {
            "status": "success",
            "message": "File uploaded successfully",
            "extracted_text": "This is a test response. Full OCR functionality will be implemented here.",
            "matched_medicines": [
                {"name": "Sample Medicine 1", "dosage": "500mg", "frequency": "Twice daily"},
                {"name": "Sample Medicine 2", "dosage": "250mg", "frequency": "Once daily"}
            ]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("simple_server:app", host="0.0.0.0", port=8000, reload=True)
