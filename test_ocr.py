import sys
import os
from PIL import Image
from io import BytesIO
import pytesseract
import cv2
import numpy as np

def test_ocr(image_path):
    try:
        # Read the image
        image = Image.open(image_path)
        print(f"Testing OCR on image: {image_path}")
        
        # Convert to OpenCV format for preprocessing
        img_cv = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
        
        # Simple preprocessing
        gray = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)
        thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
        
        # Perform OCR
        text = pytesseract.image_to_string(thresh)
        
        print("\nExtracted Text:")
        print("-" * 50)
        print(text)
        print("-" * 50)
        
        return text
        
    except Exception as e:
        print(f"Error processing image: {str(e)}")
        return None

if __name__ == "__main__":
    if len(sys.argv) > 1:
        image_path = sys.argv[1]
        if os.path.exists(image_path):
            test_ocr(image_path)
        else:
            print(f"File not found: {image_path}")
    else:
        print("Please provide an image file path as an argument.")
        print("Example: python test_ocr.py path/to/your/image.jpg")
