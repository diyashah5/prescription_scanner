import pandas as pd
import re
from rapidfuzz import process, fuzz as rapidfuzz_fuzz
from typing import List, Dict, Any

class MedicineMatcher:
    def __init__(self, db_path: str = 'data/medicine_db_clean.csv'):
        self.db_path = db_path
        self.medicines_df = self._load_medicines()
        self.medicine_names = self._extract_medicine_names()
        
    def _load_medicines(self):
        """Load the medicine database."""
        try:
            df = pd.read_csv(self.db_path, encoding='utf-8')
            # Clean up column names
            df.columns = df.columns.str.strip()
            return df
        except Exception as e:
            print(f"Error loading medicine database: {e}")
            return pd.DataFrame()
    
    def _extract_medicine_names(self) -> List[str]:
        """Extract unique medicine names from the database."""
        names = set()
        if not self.medicines_df.empty:
            # Get brand names (remove NaN values)
            brand_names = self.medicines_df['Brand Name'].dropna().unique()
            # Split brand names that might contain multiple names
            for name in brand_names:
                if isinstance(name, str):
                    # Split by comma, slash, or space and add all parts
                    parts = re.split(r'[,\/]', name)
                    for part in parts:
                        part = part.strip()
                        if part and len(part) > 2:  # Ignore very short names
                            names.add(part.lower())
        return list(names)
    
    def find_matching_medicine(self, medicine_name: str, threshold: int = 80) -> List[Dict[str, Any]]:
        """Find matching medicine in the database using fuzzy matching."""
        if not self.medicine_names:
            return []
            
        # Clean the input medicine name
        medicine_name = str(medicine_name).lower().strip()
        
        # Skip very short names
        if len(medicine_name) < 3:
            return []
        
        # Use fuzzy matching to find the best matches
        matches = process.extract(
            medicine_name,
            self.medicine_names,
            scorer=rapidfuzz_fuzz.token_sort_ratio,
            limit=5
        )
        
        # Filter matches above threshold
        results = []
        for match, score, _ in matches:
            if score >= threshold:
                # Find all rows in the database that contain this medicine name
                matching_rows = self.medicines_df[
                    self.medicines_df['Brand Name'].str.lower().str.contains(match, na=False) |
                    self.medicines_df['Generic Name'].str.lower().str.contains(match, na=False)
                ]
                
                for _, row in matching_rows.iterrows():
                    result = {
                        'extracted_name': medicine_name,
                        'brand_name': row.get('Brand Name', ''),
                        'generic_name': row.get('Generic Name', ''),
                        'manufacturer': row.get('Manufacturer', ''),
                        'dosage': row.get('Dosage', ''),
                        'mrp': row.get('MRP', ''),
                        'match_score': score,
                        'status': 'pending_approval'
                    }
                    results.append(result)
        
        # If no matches found with fuzzy matching, try direct string matching
        if not results:
            matching_rows = self.medicines_df[
                self.medicines_df['Brand Name'].str.lower().str.contains(medicine_name, na=False) |
                self.medicines_df['Generic Name'].str.lower().str.contains(medicine_name, na=False)
            ]
            
            for _, row in matching_rows.iterrows():
                result = {
                    'extracted_name': medicine_name,
                    'brand_name': row.get('Brand Name', ''),
                    'generic_name': row.get('Generic Name', ''),
                    'manufacturer': row.get('Manufacturer', ''),
                    'dosage': row.get('Dosage', ''),
                    'mrp': row.get('MRP', ''),
                    'match_score': 100,  # Direct match
                    'status': 'pending_approval'
                }
                results.append(result)
        
        return results

def extract_medicine_names(text: str) -> List[str]:
    """Extract medicine names from the prescription text."""
    # List to store extracted medicine names
    medicines = []
    
    # Common patterns for medicine names in prescriptions
    patterns = [
        # Matches patterns like "1. Tab Oflazest OZ – 6"
        r'(?:\d+\.\s*)?(?:Tab|Cap|Inj|Syp|Oint|Cream|Gel|Drops|Inhaler|Spray|Lotion|Soap|Shampoo)\s+([A-Za-z0-9\s\-\+\/]+?)(?:\s+\d+[A-Za-z\s]*)?(?:\s*[–\-]\s*\d+)?',
        # Matches patterns like "Oflazest OZ Tab"
        r'(?:\d+\.\s*)?([A-Z][A-Za-z0-9\s\-\+\/]+?)\s+(?:Tab|Cap|Inj|Syp|Oint|Cream|Gel|Drops|Inhaler|Spray|Lotion|Soap|Shampoo)(?:\s+\d+[A-Za-z\s]*)?(?:\s*[–\-]\s*\d+)?',
        # Matches patterns like "Oflazest OZ 200mg"
        r'(?:\d+\.\s*)?([A-Z][A-Za-z0-9\s\-\+\/]+?)(?:\s+\d+[A-Za-z\s]*)?(?:\s*[–\-]\s*\d+)',
        # Matches medicine names at the start of a line
        r'^\s*(?:\d+\.\s*)?([A-Z][A-Za-z0-9\s\-\+\/]+?)(?:\s*[–\-]\s*\d+)?\s*$',
        # Matches medicine names followed by a number (quantity)
        r'([A-Z][A-Za-z0-9\s\-\+\/]+?)\s*[–\-]\s*\d+'
    ]
    
    for pattern in patterns:
        for match in re.finditer(pattern, text, re.IGNORECASE | re.MULTILINE):
            medicine_name = match.group(1).strip()
            if len(medicine_name) >= 3:  # Skip very short matches
                # Clean up the medicine name
                medicine_name = re.sub(r'\s+', ' ', medicine_name).strip()
                medicines.append(medicine_name)
    
    # Remove duplicates while preserving order
    seen = set()
    return [x for x in medicines if not (x in seen or seen.add(x))]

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
    
    # Initialize the medicine matcher
    matcher = MedicineMatcher()
    
    # Extract medicine names from the prescription
    medicine_names = extract_medicine_names(prescription_text)
    
    print("Extracted Medicine Names:")
    for name in medicine_names:
        print(f"- {name}")
    
    # Find matches in the database
    print("\nMatching Medicines:")
    print("-" * 100)
    print(f"{'Extracted Name':<20} | {'Brand Name':<30} | {'Generic Name':<50} | {'Dosage':<15} | Score")
    print("-" * 100)
    
    for name in medicine_names:
        matches = matcher.find_matching_medicine(name)
        if matches:
            # Get the best match (highest score)
            best_match = max(matches, key=lambda x: x['match_score'])
            print(f"{name:<20} | {best_match['brand_name']:<30} | {best_match['generic_name']:<50} | {best_match['dosage']:<15} | {best_match['match_score']}%")
        else:
            print(f"{name:<20} | {'No match found':<30} | {'':<50} | {'':<15} | 0%")

if __name__ == "__main__":
    main()
