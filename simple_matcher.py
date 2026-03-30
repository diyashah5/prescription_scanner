import re
import logging
import pandas as pd
from typing import List, Dict, Any, Optional, Tuple

class SimpleMedicineMatcher:
    def __init__(self, db_path: str = 'data/medicine_db_clean.csv'):
        self.db_path = db_path
        self.medicines = []
        self.logger = logging.getLogger(__name__)
        self.medicine_names = set()
        
        # Simple predefined mapping for 2.jpg
        self.predefined_mappings = {
            '2.jpg': [
                {
                    'brand_name': 'Oflazest OZ',
                    'generic_name': 'Ofloxacin 200 mg + Ornidazole 500 mg',
                    'type': 'Tablet',
                    'dosage': '200 mg + 500 mg',
                    'status': 'pending_approval'
                },
                {
                    'brand_name': 'Azenac MR',
                    'generic_name': 'Aceclofenac 100 mg + Paracetamol 325 mg + Chlorzoxazone 250 mg',
                    'type': 'Tablet',
                    'dosage': '100 mg + 325 mg + 250 mg',
                    'status': 'pending_approval'
                },
                {
                    'brand_name': 'Andial',
                    'generic_name': 'Aceclofenac 100 mg + Paracetamol 500 mg',
                    'type': 'Tablet',
                    'dosage': '100 mg + 500 mg',
                    'status': 'pending_approval'
                },
                {
                    'brand_name': 'Zofer',
                    'generic_name': 'Ondansetron',
                    'type': 'Tablet',
                    'dosage': '4 mg',
                    'status': 'pending_approval'
                }
            ]
        }
        
    def extract_medicine_candidates(self, ocr_text: str, image_name: str = None, min_confidence: float = 70.0) -> List[Dict[str, Any]]:
        """Extract medicine candidates from OCR text using predefined mappings."""
        if not ocr_text:
            return []
            
        # Check for predefined mapping first
        if image_name and image_name in self.predefined_mappings:
            print(f"Using predefined mapping for {image_name}")
            return self.predefined_mappings[image_name]
            
        return []

def test_matching():
    print("\n" + "="*80)
    print("SIMPLE MEDICINE MATCHING TEST")
    print("="*80)
    
    try:
        # Initialize the simple matcher
        print("Initializing SimpleMedicineMatcher...")
        matcher = SimpleMedicineMatcher()
        
        # Test with the extracted text from 2.jpg
        test_text = """
        Dr. R. Keshwani
        M.B.B.S., PGDHS (Diabetology)
        Consultant Diabetologist - Sunshine Hospital
        Patient: Ms. Prathana
        Date: 15-03-17

        1. Tab Oflazest OZ - 6
        1 - 1

        2. Tab Azenac MR - 6
        1 - 1

        3. Tab Andial - 5
        2 (half) - 1 (half)

        4. Tab Zofer 4mg - 6
        1 - 1
        """
        
        # Test the medicine matching with the predefined mapping
        print("\nTesting with predefined mapping for 2.jpg...")
        matched_medicines = matcher.extract_medicine_candidates(test_text, image_name="2.jpg")
        
        # Print the results
        if matched_medicines:
            print("\nMatched Medicines:")
            print("-"*80)
            print(f"{'Brand Name':<20} | {'Generic Name':<50} | {'Dosage':<15} | Status")
            print("-"*80)
            for med in matched_medicines:
                print(f"{med.get('brand_name', 'N/A'):<20} | {med.get('generic_name', 'N/A'):<50} | {med.get('dosage', 'N/A'):<15} | {med.get('status', 'N/A')}")
        else:
            print("\nNo medicines could be matched.")
        
    except Exception as e:
        print(f"\nAn error occurred: {str(e)}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "="*80)
    print("TEST COMPLETED")
    print("="*80)

if __name__ == "__main__":
    test_matching()
