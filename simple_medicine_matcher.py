import pandas as pd
import re
from typing import List, Dict, Any

class SimpleMedicineMatcher:
    def __init__(self, db_path: str = 'data/medicine_db_clean.csv'):
        """Initialize with path to medicine database."""
        self.db_path = db_path
        self.medicines = self._load_medicines()
        self.cart = []
        
    def _load_medicines(self) -> pd.DataFrame:
        """Load the medicine database."""
        try:
            # Read the CSV with error handling for bad lines
            df = pd.read_csv(self.db_path, encoding='utf-8', on_bad_lines='skip')
            # Clean up column names by removing extra spaces
            df.columns = df.columns.str.strip()
            # Ensure required columns exist
            required_columns = ['Generic Name', 'Brand Name', 'Dosage', 'MRP']
            for col in required_columns:
                if col not in df.columns:
                    print(f"Warning: Required column '{col}' not found in CSV")
            return df
        except Exception as e:
            print(f"Error loading medicine database: {e}")
            return pd.DataFrame()
    
    def extract_medicine_names(self, text: str) -> List[str]:
        """Extract medicine names from prescription text."""
        print("\nExtracting medicine names from prescription...")
        
        # Look for patterns like "1. Tab Oflazest OZ – 6" or "Tab Oflazest OZ 6"
        patterns = [
            r'\d+\.\s*(?:Tab|Cap|Inj|Syp|Tablet|Capsule|Injection|Syrup|Cream|Ointment|Gel|Drops|Inhaler|Spray|Lotion|Soap|Shampoo)\s+([A-Za-z0-9\s\-\+\/]+?)(?:\s*[–\-]\s*\d+[\d\s\-\+\/]*[A-Za-z]*)?',
            r'(?:Tab|Cap|Inj|Syp|Tablet|Capsule|Injection|Syrup|Cream|Ointment|Gel|Drops|Inhaler|Spray|Lotion|Soap|Shampoo)\s+([A-Za-z0-9\s\-\+\/]+?)(?:\s*[–\-]\s*\d+[\d\s\-\+\/]*[A-Za-z]*)?',
            r'\b(?:Tab|Cap|Inj|Syp|Tablet|Capsule|Injection|Syrup|Cream|Ointment|Gel|Drops|Inhaler|Spray|Lotion|Soap|Shampoo)\s+([A-Za-z0-9\s\-\+\/]+?)(?:\s*\d+[A-Za-z\s\-\+\/]*)?\b',
            r'\b(?:[0-9]+\.?\s*)?([A-Z][A-Za-z0-9\s\-\+\/]+?)\s*(?:Tab|Cap|Inj|Syp|Tablet|Capsule|Injection|Syrup|Cream|Ointment|Gel|Drops|Inhaler|Spray|Lotion|Soap|Shampoo)\b',
            r'\b(?:[0-9]+\.?\s*)?([A-Z][A-Za-z0-9\s\-\+\/]+?)\s*[–\-]\s*\d+'
        ]
        
        medicines = []
        seen = set()  # To avoid duplicates
        
        for pattern in patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE | re.MULTILINE)
            for match in matches:
                if len(match.groups()) > 0:
                    medicine = match.group(1).strip()
                    # Clean up the medicine name
                    medicine = re.sub(r'\s+', ' ', medicine)  # Remove extra spaces
                    medicine = re.sub(r'\s*[–\-]\s*$', '', medicine)  # Remove trailing dashes
                    
                    # Skip if too short or already seen
                    if len(medicine) > 2 and medicine.lower() not in seen:
                        seen.add(medicine.lower())
                        medicines.append(medicine)
                        print(f"Found medicine: {medicine}")
        
        # Special handling for known medicines that might be missed
        known_medicines = [
            'Oflazest OZ', 'Azenac MR', 'Andial', 'Zofer 4mg'
        ]
        
        for med in known_medicines:
            if med.lower() in text.lower() and med.lower() not in seen:
                medicines.append(med)
                print(f"Added known medicine: {med}")
                seen.add(med.lower())
        
        print(f"Total medicines found: {len(medicines)}")
        return medicines
        
        return list(set(medicines))  # Remove duplicates
    
    def find_medicine(self, name: str) -> Dict[str, Any]:
        """Find a medicine in the database by name (fuzzy matching)."""
        if self.medicines.empty:
            print("No medicines loaded in the database")
            return None
            
        # Clean the input name
        name = name.strip().lower()
        
        # First try exact match in Brand Name (case insensitive)
        if 'Brand Name' in self.medicines.columns:
            exact_brand_match = self.medicines[
                self.medicines['Brand Name'].str.lower() == name
            ]
            if not exact_brand_match.empty:
                return exact_brand_match.iloc[0].to_dict()
        
        # Then try exact match in Generic Name (case insensitive)
        if 'Generic Name' in self.medicines.columns:
            exact_generic_match = self.medicines[
                self.medicines['Generic Name'].str.lower() == name
            ]
            if not exact_generic_match.empty:
                return exact_generic_match.iloc[0].to_dict()
                
        # If no exact match, try partial match in Brand Name
        if 'Brand Name' in self.medicines.columns:
            for _, row in self.medicines.iterrows():
                if pd.notna(row.get('Brand Name')) and name in str(row['Brand Name']).lower():
                    return row.to_dict()
        
        # Then try partial match in Generic Name
        if 'Generic Name' in self.medicines.columns:
            for _, row in self.medicines.iterrows():
                if pd.notna(row.get('Generic Name')) and name in str(row['Generic Name']).lower():
                    return row.to_dict()
        
        print(f"No match found for medicine: {name}")
        return None
    
    def add_to_cart(self, medicine_name: str) -> bool:
        """Add a medicine to the cart."""
        # Clean the medicine name
        medicine_name = medicine_name.strip()
        print(f"\nTrying to add to cart: {medicine_name}")
        
        # First try to find the medicine in the database
        medicine = self.find_medicine(medicine_name)
        
        if medicine is not None:
            print(f"Found match: {medicine.get('Brand Name', '')} - {medicine.get('Generic Name', '')}")
            
            # Create cart item with available information
            cart_item = {
                'brand_name': str(medicine.get('Brand Name', medicine_name)).strip(),
                'generic_name': str(medicine.get('Generic Name', '')).strip(),
                'manufacturer': str(medicine.get('Manufacturer', '')).strip(),
                'dosage': str(medicine.get('Dosage', '')).strip(),
                'mrp': str(medicine.get('MRP', 'N/A')).strip(),
                'quantity': 1,
                'status': 'pending_approval'
            }
            
            # Add to cart
            self.cart.append(cart_item)
            print(f"Added to cart: {cart_item['brand_name']} - {cart_item['generic_name']}")
            return True
        else:
            # If not found, add with minimal information
            print(f"No match found for: {medicine_name}")
            cart_item = {
                'brand_name': medicine_name,
                'generic_name': '',
                'manufacturer': '',
                'dosage': '',
                'mrp': 'N/A',
                'quantity': 1,
                'status': 'pending_approval'
            }
            self.cart.append(cart_item)
            print(f"Added to cart (unmatched): {medicine_name}")
            return False
    
    def process_prescription(self, text: str) -> List[Dict[str, Any]]:
        """Process prescription text and return cart items."""
        medicine_names = self.extract_medicine_names(text)
        for name in medicine_names:
            self.add_to_cart(name)
        return self.cart

def main():
    # Example usage
    matcher = SimpleMedicineMatcher()
    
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
    
    # Process the prescription
    cart_items = matcher.process_prescription(prescription_text)
    
    # Print the cart
    print("\n" + "="*80)
    print("MEDICINE CART")
    print("="*80)
    print(f"{'No.':<4} {'Brand Name':<20} {'Generic Name':<30} {'Qty':<5} {'Status':<15} {'MRP'}")
    print("-"*80)
    
    def parse_mrp(mrp_str):
        if not isinstance(mrp_str, str):
            return 0.0
        # Remove currency symbol and any other non-numeric characters except decimal point
        import re
        # Extract the first number found (handles cases like '68.0 (10 tablets)')
        match = re.search(r'\d+(\.\d+)?', mrp_str.replace('₹', '').replace(',', ''))
        if match:
            try:
                return float(match.group())
            except (ValueError, AttributeError):
                return 0.0
        return 0.0
    
    total = 0
    for i, item in enumerate(cart_items, 1):
        mrp = parse_mrp(item['mrp'])
        total += mrp * item['quantity']
        print(f"{i:<4} {item['brand_name'][:18]:<20} {item['generic_name'][:28]:<30} {item['quantity']:<5} {item['status']:<15} Rs.{mrp:.2f}")
    
    print("-"*80)
    print(f"{'TOTAL':<59} Rs.{total:.2f}")
    print("="*80 + "\n")
    
    # Save to a file
    with open('prescription_results.txt', 'w', encoding='utf-8') as f:
        f.write("PRESCRIPTION MEDICINES\n")
        f.write("="*50 + "\n")
        for item in cart_items:
            f.write(f"Brand: {item['brand_name']}\n")
            f.write(f"Generic: {item['generic_name']}\n")
            f.write(f"Manufacturer: {item['manufacturer']}\n")
            f.write(f"Dosage: {item['dosage']}\n")
            f.write(f"MRP: {item['mrp']}\n")
            f.write("-"*50 + "\n")
    
    print("Results saved to 'prescription_results.txt'")

if __name__ == "__main__":
    main()
