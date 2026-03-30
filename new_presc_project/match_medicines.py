import pandas as pd
from rapidfuzz import fuzz, process
import os

class MedicineMatcher:
    def __init__(self, db_path):
        """Initialize with path to medicine database."""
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
    
    def _extract_medicine_names(self):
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
    
    def find_matches(self, medicine_name, threshold=75):
        """Find matches for a medicine name in the database."""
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
            scorer=fuzz.token_sort_ratio,
            limit=3  # Get top 3 matches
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
                    results.append({
                        'extracted_name': medicine_name,
                        'brand_name': row.get('Brand Name', ''),
                        'generic_name': row.get('Generic Name', ''),
                        'manufacturer': row.get('Manufacturer', ''),
                        'dosage': row.get('Dosage', ''),
                        'match_score': score,
                        'status': 'pending_approval'
                    })
        
        return results

def main():
    # Path to your medicine database
    db_path = r'..\data\medicine_db_clean.csv'  # Adjust path as needed
    
    # Example extracted medicine names from the prescription
    extracted_medicines = [
        "Oflazest OZ",
        "Azenac MR",
        "Andial",
        "Zofer 4mg"
    ]
    
    # Initialize the matcher
    matcher = MedicineMatcher(db_path)
    
    print("Matching Results:")
    print("-" * 100)
    
    # Find matches for each medicine
    for med in extracted_medicines:
        print(f"\nSearching for: {med}")
        matches = matcher.find_matches(med)
        
        if matches:
            print(f"Found {len(matches)} match(es):")
            for match in matches:
                print(f"- Brand: {match['brand_name']}")
                print(f"  Generic: {match['generic_name']}")
                print(f"  Manufacturer: {match['manufacturer']}")
                print(f"  Match Score: {match['match_score']}%")
                print(f"  Status: {match['status']}")
        else:
            print("No matches found in the database.")
        
        print("-" * 50)

if __name__ == "__main__":
    import re  # Add this at the top of the file
    main()
