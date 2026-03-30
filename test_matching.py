import logging
from med_matcher import MedicineMatcher

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_matching():
    try:
        # Initialize the medicine matcher
        logger.info("Initializing MedicineMatcher...")
        matcher = MedicineMatcher()
        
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
        
        print("\n" + "="*80)
        print("TESTING MEDICINE MATCHING")
        print("="*80)
        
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
        
        print("\n" + "="*80)
        print("TEST COMPLETED")
        print("="*80)
        
    except Exception as e:
        logger.error(f"An error occurred: {str(e)}", exc_info=True)

if __name__ == "__main__":
    test_matching()
