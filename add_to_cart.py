import pandas as pd
from rapidfuzz import fuzz as rapidfuzz_fuzz

class MedicineCart:
    def __init__(self, db_path='data/medicine_db_clean.csv'):
        """Initialize with path to medicine database."""
        self.db_path = db_path
        self.cart = []
        self.medicines_df = self._load_medicines()
    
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
    
    def find_best_match(self, medicine_name, threshold=80):
        """Find the best matching medicine in the database."""
        if self.medicines_df.empty:
            return None
            
        best_match = None
        best_score = 0
        
        # Search in Brand Name and Generic Name columns
        for _, row in self.medicines_df.iterrows():
            # Check Brand Name
            if pd.notna(row.get('Brand Name')):
                score = rapidfuzz_fuzz.token_sort_ratio(medicine_name.lower(), str(row['Brand Name']).lower())
                if score > best_score and score >= threshold:
                    best_score = score
                    best_match = row.to_dict()
                    best_match['match_score'] = score
                    best_match['matched_field'] = 'Brand Name'
            
            # Check Generic Name
            if pd.notna(row.get('Generic Name')):
                score = rapidfuzz_fuzz.token_sort_ratio(medicine_name.lower(), str(row['Generic Name']).lower())
                if score > best_score and score >= threshold:
                    best_score = score
                    best_match = row.to_dict()
                    best_match['match_score'] = score
                    best_match['matched_field'] = 'Generic Name'
        
        return best_match
    
    def add_to_cart(self, medicine_name, quantity=1, threshold=80):
        """Add a medicine to the cart based on fuzzy matching."""
        match = self.find_best_match(medicine_name, threshold)
        
        if match:
            cart_item = {
                'name': match.get('Brand Name', match.get('Generic Name', medicine_name)),
                'generic_name': match.get('Generic Name', ''),
                'manufacturer': match.get('Manufacturer', ''),
                'dosage': match.get('Dosage', ''),
                'mrp': match.get('MRP', ''),
                'quantity': quantity,
                'match_score': match.get('match_score', 0),
                'status': 'pending_approval'
            }
            self.cart.append(cart_item)
            return True, f"Added '{cart_item['name']}' to cart (Match: {cart_item['match_score']}%)"
        else:
            return False, f"No good match found for '{medicine_name}' (threshold: {threshold}%)"
    
    def view_cart(self):
        """Display the current cart contents."""
        if not self.cart:
            print("Your cart is empty.")
            return
        
        print("\n" + "="*80)
        print("SHOPPING CART")
        print("="*80)
        print(f"{'No.':<4} {'Medicine Name':<30} {'Generic Name':<30} {'Qty':<5} {'Status':<15} {'MRP'}")
        print("-"*80)
        
        total = 0
        for i, item in enumerate(self.cart, 1):
            mrp = float(item['mrp'].replace('₹', '').strip()) if isinstance(item['mrp'], str) and '₹' in item['mrp'] else 0
            total += mrp * item['quantity']
            print(f"{i:<4} {item['name'][:28]:<30} {item['generic_name'][:28]:<30} {item['quantity']:<5} {item['status']:<15} ₹{mrp * item['quantity']:.2f}")
        
        print("-"*80)
        print(f"{'TOTAL':<69} ₹{total:.2f}")
        print("="*80 + "\n")

def main():
    # Example usage
    cart = MedicineCart()
    
    # Example medicines to add to cart
    medicines_to_add = [
        "Oflazest OZ",
        "Azenac MR",
        "Andial",
        "Zofer 4mg"
    ]
    
    # Add medicines to cart
    for med in medicines_to_add:
        success, message = cart.add_to_cart(med)
        print(message)
    
    # View the cart
    cart.view_cart()

if __name__ == "__main__":
    main()
