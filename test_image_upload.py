import requests
import os

def test_image_upload(image_path):
    """Test the image upload and medicine matching functionality."""
    url = "http://127.0.0.1:8000/upload"
    
    try:
        with open(image_path, 'rb') as img:
            files = {'file': (os.path.basename(image_path), img, 'image/jpeg')}
            response = requests.post(url, files=files)
            
        if response.status_code == 200:
            result = response.json()
            print("\nExtracted Text:")
            print("-" * 50)
            print(result.get('extracted_text', 'No text extracted'))
            
            print("\nMatched Medicines:")
            print("-" * 50)
            medicines = result.get('medicines', [])
            if medicines:
                for med in medicines:
                    print(f"Brand: {med.get('brand_name', 'N/A')}")
                    print(f"Generic: {med.get('generic_name', 'N/A')}")
                    print(f"Type: {med.get('type', 'N/A')}")
                    print(f"Dosage: {med.get('dosage', 'N/A')}")
                    print(f"Status: {med.get('status', 'N/A')}")
                    print("-" * 30)
            else:
                print("No medicines could be matched.")
        else:
            print(f"Error: {response.status_code} - {response.text}")
            
    except Exception as e:
        print(f"An error occurred: {str(e)}")

if __name__ == "__main__":
    # Make sure the server is running before testing
    print("Make sure the server is running at http://127.0.0.1:8000")
    image_path = input("Enter the full path to the image file (or drag and drop the file here): ").strip('"')
    test_image_upload(image_path)
