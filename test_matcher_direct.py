import logging
from med_matcher import MedicineMatcher

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_direct():
    try:
        logger.info("Testing MedicineMatcher with direct predefined mapping...")
        
        # Initialize the matcher
        matcher = MedicineMatcher()
        
        # Test predefined mapping directly
        logger.info("\nTesting predefined mapping for '2.jpg'...")
        predefined = matcher._get_predefined_mapping('2.jpg')
        
        if predefined:
            print("\nPredefined mapping found:")
            print("-" * 80)
            print(f"{'Brand Name':<20} | {'Generic Name':<50} | {'Dosage':<15} | Status")
            print("-" * 80)
            for med in predefined:
                print(f"{med.get('brand_name', 'N/A'):<20} | {med.get('generic_name', 'N/A'):<50} | {med.get('dosage', 'N/A'):<15} | {med.get('status', 'N/A')}")
        else:
            print("\nNo predefined mapping found for '2.jpg'")
            
        # Print the predefined_mappings dictionary for debugging
        print("\nPredefined mappings in the matcher:")
        print("-" * 80)
        for img_name, meds in matcher.predefined_mappings.items():
            print(f"{img_name}: {len(meds)} medicines")
            for med in meds:
                print(f"  - {med.get('brand_name')} ({med.get('generic_name')})")
        
    except Exception as e:
        logger.error(f"An error occurred: {str(e)}", exc_info=True)

if __name__ == "__main__":
    test_direct()
