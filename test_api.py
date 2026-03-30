import requests
import sys

def test_ocr_endpoint(image_path):
    url = "http://localhost:8001/scan-text-endpoint"
    
    try:
        with open(image_path, 'rb') as img:
            files = {'file': (image_path, img, 'image/jpeg')}
            response = requests.post(url, files=files)
            
        print(f"Status Code: {response.status_code}")
        print("Response:")
        print(response.json())
        
    except Exception as e:
        print(f"Error: {str(e)}")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        test_ocr_endpoint(sys.argv[1])
    else:
        print("Please provide an image file path as an argument.")
        print("Example: python test_api.py path/to/your/image.jpg")
