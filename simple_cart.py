print("Simple Medicine Cart System")
print("=========================")

# Simple in-memory cart
cart = []

# Example medicine database (in a real app, this would be loaded from a file)
medicines = [
    {"name": "Oflazest OZ", "generic": "Ofloxacin + Ornidazole", "mrp": 120.50},
    {"name": "Azenac MR", "generic": "Aceclofenac + Paracetamol", "mrp": 85.75},
    {"name": "Andial", "generic": "Teneligliptin", "mrp": 150.00},
    {"name": "Zofer", "generic": "Ondansetron", "mrp": 45.25}
]

# Function to add medicine to cart
def add_to_cart(medicine_name, quantity=1):
    """Add a medicine to the cart by exact name match."""
    for med in medicines:
        if med["name"].lower() == medicine_name.lower():
            item = med.copy()
            item["quantity"] = quantity
            item["status"] = "pending_approval"
            cart.append(item)
            return f"✅ Added {quantity}x {med['name']} to cart"
    return f"❌ Medicine '{medicine_name}' not found"

# Function to view cart
def view_cart():
    """Display the current cart contents."""
    if not cart:
        print("Your cart is empty.")
        return
    
    print("\n" + "="*80)
    print("YOUR CART")
    print("="*80)
    print(f"{'No.':<4} {'Medicine':<20} {'Generic Name':<30} {'Qty':<5} {'MRP':<10} {'Status'}")
    print("-"*80)
    
    total = 0
    for i, item in enumerate(cart, 1):
        item_total = item["mrp"] * item["quantity"]
        total += item_total
        print(f"{i:<4} {item['name']:<20} {item['generic']:<30} {item['quantity']:<5} ₹{item['mrp']:<8.2f} {item['status']}")
    
    print("-"*80)
    print(f"{'TOTAL':<61} ₹{total:.2f}")
    print("="*80 + "\n")

# Example usage
if __name__ == "__main__":
    # Add some medicines to cart
    print(add_to_cart("Oflazest OZ", 1))
    print(add_to_cart("Azenac MR", 2))
    print(add_to_cart("Nonexistent Medicine"))  # This will show not found
    
    # View the cart
    view_cart()
