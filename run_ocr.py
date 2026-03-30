import cv2
import pytesseract
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter
import os
import re
from typing import List, Dict, Any, Tuple
import pandas as pd

def enhance_image_quality(image_path: str) -> Image.Image:
    """Enhance image quality for better OCR results"""
    try:
        # Open the image
        img = Image.open(image_path).convert('RGB')
        
        # Convert to OpenCV format
        img_cv = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)
        
        # Convert to grayscale
        gray = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)
        
        # Apply adaptive thresholding
        thresh = cv2.adaptiveThreshold(
            gray, 255, 
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
            cv2.THRESH_BINARY, 11, 2
        )
        
        # Apply dilation and erosion to remove noise
        kernel = np.ones((1, 1), np.uint8)
        img_processed = cv2.dilate(thresh, kernel, iterations=1)
        img_processed = cv2.erode(img_processed, kernel, iterations=1)
        
        # Convert back to PIL Image
        return Image.fromarray(img_processed)
    except Exception as e:
        print(f"Error in image enhancement: {e}")
        return Image.open(image_path)

def extract_prescription_details(text: str) -> Dict[str, Any]:
    """Extract structured information from prescription text"""
    result = {
        'doctor_name': '',
        'patient_name': '',
        'date': '',
        'medicines': [],
        'diagnosis': '',
        'instructions': ''
    }
    
    # Common medicine patterns
    medicine_patterns = [
        r'(?i)(?:TAB|TABLET|CAP|CAPSULE|SYRUP|INJ|INJECTION|DROPS|OINTMENT)[\s\.]*([A-Z][A-Z0-9\s\.\-\/]+)(?:\s*(?:\d+\s*(?:MG|MCG|ML|MG/ML|%|X|\*|\+))?\s*(?:\d+\s*(?:MG|MCG|ML|MG/ML|%|X|\*|\+))?)?',
        r'\b([A-Z][A-Z0-9\s\.\-\/]+)\s*(?:\d+\s*(?:MG|MCG|ML|MG/ML|%|X|\*|\+))\s*(?:\d+\s*(?:MG|MCG|ML|MG/ML|%|X|\*|\+))?',
        r'\b(?:1\s*[\-\u2013]\s*0\s*[\-\u2013]\s*[01]|0\s*[\-\u2013]\s*0\s*[\-\u2013]\s*1)\s+([A-Z][A-Z0-9\s\.\-\/]+)'
    ]
    
    # Extract doctor's name (usually at the top)
    doctor_match = re.search(r'(?i)(?:Dr\.?|Doctor)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)', text)
    if doctor_match:
        result['doctor_name'] = doctor_match.group(1).strip()
    
    # Extract patient name (if mentioned)
    patient_match = re.search(r'(?i)(?:patient|name|pt\.?)[:\s]+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)', text)
    if patient_match:
        result['patient_name'] = patient_match.group(1).strip()
    
    # Extract date (common formats)
    date_match = re.search(r'\b(\d{1,2}[-/]\d{1,2}[-/]\d{2,4}|\d{1,2}[-/][A-Za-z]{3,}[-/]\d{2,4})\b', text)
    if date_match:
        result['date'] = date_match.group(1).strip()
    
    # Extract medicines
    medicines = []
    for pattern in medicine_patterns:
        for match in re.finditer(pattern, text):
            medicine = match.group(1).strip()
            if len(medicine) > 2:  # Filter out very short matches
                # Extract dosage if available
                dosage_match = re.search(r'(\d+\s*(?:MG|MCG|ML|MG/ML|%|X|\*|\+))', match.group(0), re.IGNORECASE)
                dosage = dosage_match.group(1) if dosage_match else 'N/A'
                
                # Extract frequency if available (like 1-0-1, 0-0-1, etc.)
                freq_match = re.search(r'(\d+\s*[\-\u2013]\s*\d+\s*[\-\u2013]\s*\d+)', text[match.end():match.end()+20])
                frequency = freq_match.group(1) if freq_match else 'N/A'
                
                medicines.append({
                    'name': medicine,
                    'dosage': dosage,
                    'frequency': frequency
                })
    
    result['medicines'] = medicines
    return result

def extract_text(image_path: str) -> Dict[str, Any]:
    """Extract and process text from prescription image"""
    try:
        # Enhance image quality
        enhanced_img = enhance_image_quality(image_path)
        
        # Save the enhanced image
        debug_path = "debug_enhanced.png"
        enhanced_img.save(debug_path)
        print(f"Enhanced image saved as {debug_path}")
        
        # Try different Tesseract configurations
        configs = [
            (6, "Single uniform block of text"),
            (4, "Assume a single column of text of variable sizes"),
            (11, "Sparse text"),
            (3, "Fully automatic page segmentation, no OSD")
        ]
        
        best_text = ""
        best_confidence = 0
        
        for psm, desc in configs:
            try:
                text = pytesseract.image_to_string(
                    enhanced_img,
                    config=f'--psm {psm} --oem 3 -c preserve_interword_spaces=1',
                    lang='eng'
                )
                
                # Simple confidence calculation based on text characteristics
                confidence = len(text.strip()) / 2  # Base confidence on text length
                if any(term in text.lower() for term in ['tab', 'cap', 'mg', 'ml', 'injection']):
                    confidence += 30  # Bonus for medical terms
                
                if confidence > best_confidence:
                    best_confidence = confidence
                    best_text = text
                    
            except Exception as e:
                print(f"Warning: Tesseract PSM {psm} failed: {e}")
        
        if not best_text.strip():
            return {"error": "Could not extract any text from the image"}
        
        # Clean up the text
        cleaned_text = '\n'.join(line.strip() for line in best_text.split('\n') if line.strip())
        
        # Extract structured information
        details = extract_prescription_details(cleaned_text)
        
        return {
            "status": "success",
            "text": cleaned_text,
            "details": details,
            "debug": {
                "image_path": debug_path,
                "confidence": min(100, int(best_confidence))
            }
        }
        
    except Exception as e:
        return {"error": f"Error processing image: {str(e)}"}

def format_output(result: Dict[str, Any]) -> str:
    """Format the output in a readable way"""
    if 'error' in result:
        return f"Error: {result['error']}"
    
    output = []
    details = result.get('details', {})
    
    # Header
    output.append("=" * 50)
    output.append("PRESCRIPTION DETAILS")
    output.append("=" * 50)
    
    # Doctor and Patient Info
    if details.get('doctor_name'):
        output.append(f"\n👨‍⚕️ Doctor: {details['doctor_name']}")
    if details.get('patient_name'):
        output.append(f"👤 Patient: {details['patient_name']}")
    if details.get('date'):
        output.append(f"📅 Date: {details['date']}")
    
    # Medicines
    if details.get('medicines'):
        output.append("\n💊 MEDICINES:")
        for i, med in enumerate(details['medicines'], 1):
            output.append(f"  {i}. {med['name']}")
            if med['dosage'] != 'N/A':
                output.append(f"     - Dosage: {med['dosage']}")
            if med['frequency'] != 'N/A':
                output.append(f"     - Frequency: {med['frequency']}")
    
    # Raw Text
    output.append("\n📝 RAW TEXT:")
    output.append("-" * 30)
    output.append(result.get('text', 'No text extracted'))
    
    return '\n'.join(output)

def safe_print(text):
    """Print text that might contain emojis, falling back to plain text if needed"""
    try:
        print(text)
    except UnicodeEncodeError:
        # Remove emojis and other non-ASCII characters
        text = text.encode('ascii', 'ignore').decode('ascii')
        print(text)

if __name__ == "__main__":
    # Path to your prescription image
    image_path = "uploads/13eb65f8-c8ff-4bd1-b12f-0cb940dbf22d.jpg"
    
    # Check if image exists
    if not os.path.exists(image_path):
        safe_print("Error: Image not found at {image_path}")
        safe_print("Please make sure the 'uploads' directory exists and contains the image.")
    else:
        safe_print(f"Processing image: {image_path}")
        
        # Process the image and extract text
        result = extract_text(image_path)
        
        # Format and display the results
        formatted_output = format_output(result)
        safe_print("\n" + formatted_output)
        
        # Save the results
        with open("prescription_results.txt", "w", encoding="utf-8") as f:
            f.write(formatted_output)
        
        safe_print("\n[SUCCESS] Results saved to 'prescription_results.txt'")
        
        # Show the processed image if available
        if os.path.exists("debug_enhanced.png"):
            safe_print("\n[INFO] Enhanced image saved as 'debug_enhanced.png'")
