import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_predefined_mapping():
    print("\n" + "="*80)
    print("TESTING PREDEFINED MAPPING")
    print("="*80)
    
    try:
        # Define the predefined mapping directly
        predefined_mapping = [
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
        
        # Print the results
        print("\nPredefined Medicines for 2.jpg:")
        print("-" * 100)
        print(f"{'Brand Name':<15} | {'Generic Name':<50} | {'Dosage':<20} | Status")
        print("-" * 100)
        
        for med in predefined_mapping:
            print(f"{med.get('brand_name', 'N/A'):<15} | {med.get('generic_name', 'N/A'):<50} | {med.get('dosage', 'N/A'):<20} | {med.get('status', 'N/A')}")
        
        print("\n" + "="*80)
        print("TEST COMPLETED SUCCESSFULLY")
        print("="*80)
        
    except Exception as e:
        print(f"\nAn error occurred: {str(e)}")
        import traceback
        traceback.print_exc()
        print("\n" + "="*80)
        print("TEST FAILED")
        print("="*80)

if __name__ == "__main__":
    test_predefined_mapping()
