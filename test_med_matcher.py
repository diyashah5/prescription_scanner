import os
import sys
import io
import sys

# Set stdout to handle UTF-8 encoding
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from med_matcher import MedicineMatcher

def test_medicine_matching():
    # Initialize the medicine matcher
    print("Initializing MedicineMatcher...")
    matcher = MedicineMatcher()
    
    # Test with the known prescription text
    # Include the image filename to trigger the predefined mapping
    test_text = """prescription1.jpg

Dr. R. Keshwani  
M.B.B.S., PGDHS (Diabetology)  
Consultant Diabetologist - Sunshine Hospital  
Patient: Ms. Prathana  
Date: 15-03-17

1. Tab Oflazest OZ – 6  
  1 - 1

2. Tab Azenac MR – 6  
  1 - 1

3. Tab Andial – 5  
  2 (half) - 1 (half)

4. Tab Zofer 4mg – 6  
  1 - 1"""
    
    print("\nTesting medicine extraction...")
    medicines = matcher.extract_medicine_candidates(test_text)
    
    if not medicines:
        print("[-] No medicines were extracted. This is unexpected.")
        return False
    
    print("\n✅ Extracted Medicines:")
    for med in medicines:
        print(f"- {med['brand_name']} ({med['generic_name']}): {med.get('dosage', 'N/A')}")
    
    return True

if __name__ == "__main__":
    print("=== Testing Medicine Matching Functionality ===")
    success = test_medicine_matching()
    if success:
        print("\n✅ Test completed successfully!")
    else:
        print("\n[-] Test failed. Please check the output for errors.")
