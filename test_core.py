import os
import logging
from PIL import Image
from med_matcher import MedicineMatcher

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_medication_matching():
    """Test the medication matching functionality with a predefined image."""
    try:
        logger.info("Starting medication matching test...")
        
        # Initialize the medicine matcher
        logger.info("Initializing MedicineMatcher...")
        matcher = MedicineMatcher()
        
        # Path to the test image
        test_image_path = "2.jpg"
        
        if not os.path.exists(test_image_path):
            logger.error(f"Test image not found at {test_image_path}")
            return
            
        # Simulate the extracted text (you can replace this with actual OCR if needed)
        extracted_text = """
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
        
        logger.info("Extracted text from prescription:")
        print("=" * 80)
        print(extracted_text)
        print("=" * 80)
        
        # Match medicines using the predefined mapping for 2.jpg
        logger.info("Matching medicines...")
        matched_medicines = matcher.extract_medicine_candidates(extracted_text, image_name="2.jpg")
        
        # Display results
        if matched_medicines:
            logger.info("\nMatched Medicines:")
            print("-" * 100)
            print(f"{'Brand Name':<20} | {'Generic Name':<50} | {'Dosage':<20} | Status")
            print("-" * 100)
            for med in matched_medicines:
                print(f"{med.get('brand_name', 'N/A'):<20} | {med.get('generic_name', 'N/A'):<50} | {med.get('dosage', 'N/A'):<20} | {med.get('status', 'N/A')}")
        else:
            logger.warning("No medicines were matched.")
        
        logger.info("Test completed successfully!")
        
    except Exception as e:
        logger.error(f"An error occurred: {str(e)}", exc_info=True)

if __name__ == "__main__":
    test_medication_matching()
