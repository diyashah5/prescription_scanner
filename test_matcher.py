from med_matcher import MedicineMatcher
import time

def test_medicine_matcher():
    """Test the MedicineMatcher with sample prescription text."""
    print("🚀 Testing MedicineMatcher...")
    
    # Initialize the matcher
    start_time = time.time()
    matcher = MedicineMatcher('data/medicine_db_clean.csv')
    print(f"✅ Initialized matcher in {time.time() - start_time:.2f} seconds")
    
    # Test cases with various prescription formats
    test_cases = [
        """
        Rx
        
        Patient: John Doe
        
        Telma 40mg 1-0-1 after meals
        Losar 25mg 0-0-1 at bedtime
        
        Dr. Smith
        """,
        
        """
        PRESCRIPTION
        
        Name: Jane Smith
        
        Amlodipine 5mg 1-0-0
        Metformin 500mg 0-0-1
        
        Dr. Johnson
        """,
        
        """
        MEDICAL PRESCRIPTION
        
        Patient ID: 12345
        
        Paracetamol 500mg SOS for fever
        Azithromycin 250mg 1-0-0 for 3 days
        
        Dr. Williams
        """
    ]
    
    # Process each test case
    for i, prescription in enumerate(test_cases, 1):
        print(f"\n📋 Test Case {i}:")
        print("-" * 50)
        
        # Extract medicine candidates
        start_time = time.time()
        matches = matcher.extract_medicine_candidates(prescription, min_confidence=80)
        processing_time = time.time() - start_time
        
        # Print results
        print(f"Found {len(matches)} potential medicines (in {processing_time:.2f}s):")
        for j, match in enumerate(matches, 1):
            print(f"  {j}. {match['medicine_name'].title()} "
                  f"(Confidence: {match['confidence']:.1f}%)")
            print(f"     Matched from: '{match['matched_term']}'")
            
            # Print some details if available
            details = match.get('details', {})
            if details:
                print(f"     Type: {details.get('type', 'N/A')}")
                print(f"     Manufacturer: {details.get('manufacturer', 'N/A')}")
                print(f"     Dosage: {details.get('dosage', 'N/A')}")
                print(f"     Price: {details.get('price', 'N/A')}")
            print()

if __name__ == "__main__":
    test_medicine_matcher()
