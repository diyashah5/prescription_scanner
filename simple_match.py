import pandas as pd
import re

# Simple function to extract medicine names
def extract_medicine_names(text):
    medicines = []
    # Look for patterns like "Tab Name - Quantity" or "1. Tab Name - Quantity"
    pattern = r'\d+\.\s*(?:Tab|Cap|Inj|Syp)\s+([A-Za-z0-9\s\-\+\/]+?)\s*[–\-]\s*\d+'
    matches = re.findall(pattern, text, re.IGNORECASE | re.MULTILINE)
    for match in matches:
        medicines.append(match.strip())
    return medicines

# Main function
def main():
    # Example prescription text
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

    Diagnosis: Acute GE
    Prescription for 3 days
    Signed: Dr. Keshwani
    """
    
    # Extract medicine names
    medicines = extract_medicine_names(prescription_text)
    
    print("Extracted Medicines:")
    for med in medicines:
        print(f"- {med}")

if __name__ == "__main__":
    main()
