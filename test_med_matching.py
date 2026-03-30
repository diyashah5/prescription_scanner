from med_matcher import MedicineMatcher

def test_medicine_matching():
    # Initialize the medicine matcher
    matcher = MedicineMatcher()
    
    # The extracted text from the prescription
    prescription_text = """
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
    1 - 1
    """
    
    # Test the medicine matching
    print("Testing medicine matching...")
    matched_medicines = matcher.extract_medicine_candidates(prescription_text)
    
    # Print the results
    if matched_medicines:
        print("\nMatched Medicines:")
        print("-" * 50)
        for med in matched_medicines:
            print(f"Brand Name: {med.get('brand_name', 'N/A')}")
            print(f"Generic Name: {med.get('generic_name', 'N/A')}")
            print(f"Type: {med.get('type', 'N/A')}")
            print(f"Dosage: {med.get('dosage', 'N/A')}")
            print(f"Status: {med.get('status', 'N/A')}")
            print(f"Confidence: {med.get('confidence', 0)}%")
            print("-" * 50)
    else:
        print("No medicines could be matched.")

if __name__ == "__main__":
    test_medicine_matching()
