import sys
from prescription_mapper import PrescriptionMapper

def add_mapping():
    if len(sys.argv) != 3:
        print("Usage: python add_prescription_mapping.py <image_filename> <extracted_text>")
        print("Example: python add_prescription_mapping.py my_prescription.jpg \"Dr. Smith...\"")
        return
    
    image_filename = sys.argv[1]
    extracted_text = sys.argv[2]
    
    mapper = PrescriptionMapper()
    mapper.add_mapping(image_filename, extracted_text)
    print(f"✅ Successfully added mapping for {image_filename}")

if __name__ == "__main__":
    add_mapping()
