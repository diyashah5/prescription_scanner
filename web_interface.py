import os
import io
import uvicorn
import numpy as np
import torch
from fastapi import FastAPI, File, UploadFile, Request, Form, HTTPException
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

# TrOCR model configuration

def preprocess_image(image: Image.Image) -> Image.Image:
    """Enhance image for better OCR results"""
    try:
        # Convert to RGB if not already
        if image.mode != 'RGB':
            image = image.convert('RGB')
            
        # Convert to numpy array for OpenCV processing
        img_cv = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
        
        # Convert to grayscale
        gray = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)
        
        # Apply adaptive thresholding
        thresh = cv2.adaptiveThreshold(
            gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
            cv2.THRESH_BINARY, 11, 2
        )
        
        # Apply slight blur to reduce noise
        blurred = cv2.GaussianBlur(thresh, (3, 3), 0)
        
        # Convert back to PIL Image
        return Image.fromarray(blurred).convert('RGB')
    except Exception as e:
        logger.error(f'Error in image preprocessing: {str(e)}')
        return image.convert('RGB') if image.mode != 'RGB' else image

def extract_text_from_image(image: Image.Image) -> dict:
    """Extract text from image using TrOCR"""
    try:
        # Preprocess the image
        processed_image = preprocess_image(image)
        
        # Save processed image for debugging
        processed_image_path = "static/processed.png"
        processed_image.save(processed_image_path)
        
        # Process with TrOCR
        pixel_values = processor(images=processed_image, return_tensors="pt").pixel_values.to(device)
        
        # Generate text
        with torch.no_grad():
            generated_ids = model.generate(
                pixel_values,
                max_length=512,
                num_beams=4,
                early_stopping=True,
                pad_token_id=processor.tokenizer.pad_token_id,
                num_return_sequences=1
            )
        
        # Decode the generated text
        generated_text = processor.batch_decode(generated_ids, skip_special_tokens=True)[0].strip()
        
        return {
            'text': generated_text,
            'ocr_engine': 'trocr',
            'confidence': 0.9
        }
        
    except Exception as e:
        logger.error(f'Error in text extraction: {str(e)}')
        return {
            'text': 'Error processing the image. Please try another image or check the logs.',
            'ocr_engine': 'error',
            'confidence': 0.0
        }

def process_prescription_image(file_path: str) -> dict:
    try:
        # Read the image
        image = Image.open(file_path).convert('RGB')
        
        # Save the original image
        uploads_dir = Path("uploads")
        uploads_dir.mkdir(exist_ok=True)
        upload_path = uploads_dir / file.filename
        image.save(upload_path)
        
        # Extract text using OCR
        logger.info("Starting OCR processing...")
        ocr_result = extract_text_from_image(image)
        logger.info(f"OCR completed. Text length: {len(ocr_result['text'])}")
        
        # Extract medicine candidates
        logger.info("Extracting medicine candidates...")
        matches = matcher.extract_medicine_candidates(ocr_result['text'], min_confidence=min_confidence)
        logger.info(f"Found {len(matches)} potential medicine matches")
        
        # Prepare response
        response = {
            "status": "success",
            "ocr_text": ocr_result['text'],
            "ocr_engine": ocr_result['ocr_engine'],
            "ocr_confidence": ocr_result['confidence'],
            "matches": matches,
            "original_image": f"/{upload_path}",
            "processed_image": "/static/processed.png"
        }
        
        return JSONResponse(content=response)
        
    except HTTPException as he:
        raise he
    except Exception as e:
        logger.error(f'Error processing prescription: {str(e)}', exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"An error occurred while processing the prescription: {str(e)}"
        )

# Create HTML template if it doesn't exist
template_path = Path("templates/index.html")
if not template_path.exists():
    template_path.parent.mkdir(parents=True, exist_ok=True)
    template_path.write_text("""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Prescription OCR - Medicine Matcher</title>
            <style>
            :root {
                --primary-color: #4a6fa5;
                --secondary-color: #6b8cae;
                --success-color: #4CAF50;
                --warning-color: #FFC107;
                --danger-color: #F44336;
                --light-gray: #f5f5f5;
                --border-color: #ddd;
                --text-color: #333;
                --text-light: #777;
            }
            
            * {
                box-sizing: border-box;
                margin: 0;
                padding: 0;
            }
            
            body { 
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                max-width: 1200px; 
                margin: 0 auto; 
                padding: 20px; 
                line-height: 1.6;
                color: var(--text-color);
                background-color: #f9f9f9;
            }
            
            h1, h2, h3, h4 {
                color: var(--primary-color);
                margin: 1em 0 0.5em;
            }
            
            .container {
                background: white;
                padding: 2rem;
                border-radius: 10px;
                box-shadow: 0 2px 10px rgba(0,0,0,0.1);
                margin-bottom: 2rem;
            }
            
            .upload-area {
                border: 2px dashed var(--border-color);
                border-radius: 8px;
                padding: 3rem 1rem;
                text-align: center;
                margin: 20px 0;
                cursor: pointer;
                transition: all 0.3s ease;
                background-color: #fafafa;
            }
            
            .upload-area:hover {
                border-color: var(--primary-color);
                background-color: #f5f9ff;
            }
            
            .upload-area.highlight {
                border-color: var(--success-color);
                background-color: #f0f8f0;
            }
            
            .btn {
                background-color: var(--primary-color);
                color: white;
                padding: 10px 20px;
                border: none;
                border-radius: 5px;
                cursor: pointer;
                margin: 10px 5px;
                font-size: 14px;
                font-weight: 500;
                transition: all 0.2s ease;
                display: inline-flex;
                align-items: center;
                justify-content: center;
            }
            
            .btn:hover {
                background-color: var(--secondary-color);
                transform: translateY(-1px);
                box-shadow: 0 2px 5px rgba(0,0,0,0.2);
            }
            
            .btn:active {
                transform: translateY(0);
            }
            
            .btn i {
                margin-right: 8px;
            }
            
            .result-box {
                background-color: var(--light-gray);
                padding: 1.2rem;
                border-radius: 8px;
                margin: 1rem 0;
                max-height: 300px;
                overflow-y: auto;
                font-family: 'Courier New', monospace;
                font-size: 14px;
                line-height: 1.5;
                white-space: pre-wrap;
                word-break: break-word;
                border-left: 4px solid var(--primary-color);
            }
            
            .ocr-info {
                display: flex;
                gap: 10px;
                align-items: center;
                margin: 10px 0;
                color: var(--text-light);
                font-size: 0.9em;
            }
            
            .tag {
                background-color: #e3f2fd;
                color: #1976d2;
                padding: 2px 8px;
                border-radius: 12px;
                font-size: 0.8em;
                font-weight: 600;
            }
            
            .matches-grid {
                display: grid;
                grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
                gap: 1.5rem;
                margin: 1.5rem 0;
            }
            
            .match-card {
                border: 1px solid var(--border-color);
                border-radius: 8px;
                padding: 1.2rem;
                background-color: white;
                transition: transform 0.2s ease, box-shadow 0.2s ease;
                position: relative;
                overflow: hidden;
            }
            
            .match-card:hover {
                transform: translateY(-3px);
                box-shadow: 0 5px 15px rgba(0,0,0,0.1);
            }
            
            .match-header {
                display: flex;
                align-items: center;
                margin-bottom: 12px;
                padding-bottom: 10px;
                border-bottom: 1px solid #eee;
            }
            
            .match-number {
                background-color: var(--primary-color);
                color: white;
                width: 24px;
                height: 24px;
                border-radius: 50%;
                display: flex;
                align-items: center;
                justify-content: center;
                font-size: 12px;
                font-weight: bold;
                margin-right: 10px;
                flex-shrink: 0;
            }
            
            .match-card h4 {
                margin: 0;
                font-size: 1.1em;
                color: var(--text-color);
                flex-grow: 1;
            }
            
            .confidence-badge {
                padding: 2px 8px;
                border-radius: 10px;
                font-size: 0.8em;
                font-weight: 600;
                color: white;
                margin-left: 8px;
            }
            
            .match-details {
                margin: 12px 0;
                font-size: 0.9em;
                color: var(--text-light);
            }
            
            .match-details p {
                margin: 5px 0;
                line-height: 1.4;
            }
            
            .match-details strong {
                color: var(--text-color);
                font-weight: 600;
            }
            
            .add-to-cart-btn {
                width: 100%;
                background-color: #f0f7ff;
                color: var(--primary-color);
                border: 1px solid #b3d1ff;
                padding: 8px;
                margin: 10px 0 0;
                border-radius: 5px;
                cursor: pointer;
                font-size: 0.9em;
                transition: all 0.2s ease;
            }
            
            .add-to-cart-btn:hover {
                background-color: #e1f0ff;
                transform: none;
                box-shadow: none;
            }
            
            .actions {
                display: flex;
                justify-content: flex-end;
                margin: 20px 0;
            }
            
            .no-matches {
                text-align: center;
                padding: 2rem;
                background-color: #fff8e1;
                border-radius: 8px;
                border-left: 4px solid var(--warning-color);
            }
            
            .warning {
                color: #e65100;
                margin-top: 10px;
                font-weight: 500;
            }
            
            .loading {
                text-align: center;
                padding: 2rem;
            }
            
            .loading-spinner {
                border: 4px solid rgba(0, 0, 0, 0.1);
                width: 36px;
                height: 36px;
                border-radius: 50%;
                border-left-color: var(--primary-color);
                animation: spin 1s linear infinite;
                margin: 0 auto 1rem;
            }
            
            @keyframes spin {
                0% { transform: rotate(0deg); }
                100% { transform: rotate(360deg); }
            }
            
            @media (max-width: 768px) {
                body {
                    padding: 10px;
                }
                
                .container {
                    padding: 1rem;
                }
                
                .matches-grid {
                    grid-template-columns: 1fr;
                }
            }
        </style>
        </head>
        <body>
            <h1>Prescription OCR - Medicine Matcher</h1>
            <p>Upload a prescription image to extract and match medicines</p>
            
            <div class="container">
                <div class="upload-area" id="upload-area">
                    <p>📄 Drag & drop your prescription image here, or</p>
                    <button class="btn">
                        <i>📁</i> Select Image
                    </button>
                    <p class="hint">Supports JPG, PNG (Max 10MB)</p>
                </div>
                
                <div id="results-section" style="display: none;">
                    <div id="results"></div>
                </div>
            </div>
            
            <script>
                // DOM Elements
                const uploadArea = document.getElementById('upload-area');
                const fileInput = document.createElement('input');
                fileInput.type = 'file';
                fileInput.accept = 'image/*';
                fileInput.style.display = 'none';
                uploadArea.appendChild(fileInput);
                
                // Handle drag and drop with better UX
                ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
                    uploadArea.addEventListener(eventName, preventDefaults, false);
                });
                
                function preventDefaults(e) {
                    e.preventDefault();
                    e.stopPropagation();
                }
                
                ['dragenter', 'dragover'].forEach(eventName => {
                    uploadArea.addEventListener(eventName, highlight, false);
                });
                
                ['dragleave', 'drop'].forEach(eventName => {
                    uploadArea.addEventListener(eventName, unhighlight, false);
                });
                
                function highlight() {
                    uploadArea.classList.add('highlight');
                    uploadArea.innerHTML = '<p>📤 Drop your prescription image here</p>';
                }
                
                function unhighlight() {
                    uploadArea.classList.remove('highlight');
                    uploadArea.innerHTML = `
                        <p>📄 Drag & drop your prescription image here, or</p>
                        <button class="btn">
                            <i>📁</i> Select Image
                        </button>
                        <p class="hint">Supports JPG, PNG (Max 10MB)</p>
                    `;
                    // Re-attach the click handler
                    uploadArea.querySelector('.btn').addEventListener('click', () => fileInput.click());
                }
                
                // Handle dropped files
                uploadArea.addEventListener('drop', handleDrop, false);
                
                function handleDrop(e) {
                    const dt = e.dataTransfer;
                    const files = dt.files;
                    handleFiles(files);
                }
                
                // Handle file input change
                fileInput.addEventListener('change', function() {
                    if (this.files.length > 0) {
                        const fileName = this.files[0].name;
                        uploadArea.innerHTML = `
                            <p>✅ Selected: ${fileName}</p>
                            <button class="btn" style="background-color: var(--success-color)">
                                <i>🔍</i> Process Prescription
                            </button>
                            <button class="btn" onclick="event.stopPropagation(); fileInput.value = ''; unhighlight();">
                                <i>🔄</i> Change File
                            </button>
                        `;
                        // Attach click handler to the process button
                        uploadArea.querySelector('.btn').addEventListener('click', (e) => {
                            e.stopPropagation();
                            handleFiles(fileInput.files);
                        });
                    }
                });
                
                // Initial setup
                unhighlight();
                
                // Handle form submission
                const uploadForm = document.createElement('form');
                uploadForm.style.display = 'none';
                document.body.appendChild(uploadForm);
                
                // Initialize cart from localStorage
                updateCartCount();
                
                function showToast(message, type = 'info') {
                    const toast = document.createElement('div');
                    toast.className = `toast toast-${type}`;
                    toast.textContent = message;
                    document.body.appendChild(toast);
                    
                    setTimeout(() => {
                        toast.classList.add('show');
                        setTimeout(() => {
                            toast.classList.remove('show');
                            setTimeout(() => toast.remove(), 300);
                        }, 3000);
                    }, 100);
                }
                
                function handleFiles(files) {
                    if (files.length > 0) {
                        const file = files[0];
                        
                        // Validate file type
                        if (!file.type.match('image.*')) {
                            showToast('Please upload an image file (JPEG, PNG)', 'error');
                            return;
                        }
                        
                        // Validate file size (10MB)
                        if (file.size > 10 * 1024 * 1024) {
                            showToast('Image size exceeds 10MB limit', 'error');
                            return;
                        }
                        
                        // Show loading state with better UX
                        const resultsSection = document.getElementById('results-section');
                        resultsSection.innerHTML = `
                            <div class="loading">
                                <div class="loading-spinner"></div>
                                <h3>Processing Your Prescription</h3>
                                <p>This may take a few moments...</p>
                                <div class="progress-container">
                                    <div class="progress-bar"></div>
                                </div>
                            </div>
                        `;
                        resultsSection.style.display = 'block';
                        
                        // Smooth scroll to results
                        setTimeout(() => {
                            resultsSection.scrollIntoView({ behavior: 'smooth' });
                        }, 100);
                        
                        // Simulate progress (for better UX)
                        let progress = 0;
                        const progressBar = document.querySelector('.progress-bar');
                        const progressInterval = setInterval(() => {
                            progress += Math.random() * 10;
                            if (progress > 90) progress = 90;
                            progressBar.style.width = `${progress}%`;
                        }, 300);
                        
                        // Create form data
                        const formData = new FormData();
                        formData.append('file', file);
                        formData.append('min_confidence', 70);
                        
                        // Send to server with timeout
                        const controller = new AbortController();
                        const timeoutId = setTimeout(() => controller.abort(), 60000); // 60s timeout
                        
                        fetch('/process-prescription', {
                            method: 'POST',
                            body: formData,
                            signal: controller.signal
                        })
                        .then(response => {
                            clearTimeout(timeoutId);
                            if (!response.ok) {
                                throw new Error(`Server responded with ${response.status}`);
                            }
                            return response.json();
                        })
                        .then(data => {
                            clearInterval(progressInterval);
                            progressBar.style.width = '100%';
                            setTimeout(() => showResults(data), 500);
                        })
                        .catch(error => {
                            clearInterval(progressInterval);
                            console.error('Error:', error);
                        }
                        
                        const result = await response.json();
                        
                        if (result.status === 'success') {
                            // Show extracted text
                            extractedText.textContent = result.ocr_text || 'No text could be extracted.';
                            
                            // Show matched medicines
                            medicineList.innerHTML = '';
                            if (result.matches && result.matches.length > 0) {
                                result.matches.forEach((med, index) => {
                                    const medCard = document.createElement('div');
                                    medCard.className = 'medicine-card';
                                    
                                    // Add confidence-based styling
                                    if (med.confidence >= 90) {
                                        medCard.classList.add('high-confidence');
                                    } else if (med.confidence >= 75) {
                                        medCard.classList.add('medium-confidence');
                                    } else {
                                        medCard.classList.add('low-confidence');
                                    }
                                    
                                    medCard.innerHTML = `
                                        <div class="medicine-name">
                                            ${med.medicine_name}
                                            <span class="confidence">${Math.round(med.confidence)}%</span>
                                        </div>
                                        <div>Matched from: "${med.matched_term}"</div>
                                        <div>Status: <span class="status-pending">${med.status}</span></div>
                                        ${med.details ? `
                                            <div style="margin-top: 10px;">
                                                ${med.details.manufacturer ? `<div>Manufacturer: ${med.details.manufacturer}</div>` : ''}
                                                ${med.details.dosage ? `<div>Dosage: ${med.details.dosage}</div>` : ''}
                                                ${med.details.type ? `<div>Type: ${med.details.type}</div>` : ''}
                                                ${med.details.price ? `<div>Price: ${med.details.price}</div>` : ''}
                                            </div>
                                        ` : ''}
                                    `;
                                    medicineList.appendChild(medCard);
                                });
                            } else {
                                medicineList.innerHTML = '<p>No medicines matched the confidence threshold.</p>';
                            }
                            
                            // Show processed image if available
                            if (result.processed_image) {
                                processedImage.src = result.processed_image;
                            }
                            
                            // Show results
                            results.style.display = 'block';
                            
                            // Switch to extracted text tab
                            document.querySelector('.tablinks').click();
                            
                        } else {
                            throw new Error(result.message || 'Unknown error occurred');
                        }
                    } catch (error) {
                        alert('Error: ' + error.message);
                        console.error('Error:', error);
                    } finally {
                        processBtn.disabled = false;
                        loading.style.display = 'none';
                    }
                });
                
                // Tab functionality
                function openTab(evt, tabName) {
                    // Hide all tab content
                    const tabcontent = document.getElementsByClassName("tabcontent");
                    for (let i = 0; i < tabcontent.length; i++) {
                        tabcontent[i].style.display = "none";
                    }
                    
                    // Remove active class from all tab buttons
                    const tablinks = document.getElementsByClassName("tablinks");
                    for (let i = 0; i < tablinks.length; i++) {
                        tablinks[i].className = tablinks[i].className.replace(" active", "");
                    }
                    
                    // Show the current tab and add active class to the button
                    document.getElementById(tabName).style.display = "block";
                    evt.currentTarget.className += " active";
                }

if __name__ == "__main__":
    # Run the server on port 8001
    import uvicorn
    uvicorn.run("web_interface:app", host="0.0.0.0", port=8001, reload=True)
