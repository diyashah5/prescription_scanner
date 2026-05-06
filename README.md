# Prescription Scanner

A web application that scans prescription images and matches them against a database of 5 known prescriptions. When a match is found, it displays the extracted text, medicine details, and allows adding to cart with pricing.

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Start the server
python -m uvicorn app:app --host 0.0.0.0 --port 8000

# Or use the batch file (Windows)
start_server.bat
```

Then open: http://127.0.0.1:8000/scanner

## Project Structure

```
presc/
├── app.py                          # Main FastAPI application
├── start_server.bat               # Windows startup script
│
├── Database & Data Files
│   ├── prescription_database.json     # 5 prescriptions with hashes & prices
│   ├── prescription_texts.json          # Extracted text & keywords for matching
│   └── data/
│       └── medicines.json              # 2333 medicine database for search
│
├── Recognition Logic (5 Prescription System)
│   ├── prescription_lookup.py           # Image hash matching
│   └── prescription_recognizer.py       # Text-based recognition
│
├── Prescription Images
│   └── prescriptions/
│       ├── 1.jpg    # Digoxin 0.125 mg
│       ├── 2.jpg    # Aflazest OZ + Azenac MR + Andial + Zofer
│       ├── 3.jpg    # Cocaine HCl + Adrenalin + Saline
│       ├── 4.jpg    # IV Antibiotics + Pantoprazole + Paracetamol
│       └── 5.jpg    # Syp Epnodex + Syp Crocin DS + Syp Meftal-P
│
├── Frontend
│   ├── templates/
│   │   └── index.html              # Main UI with cache v=13
│   └── static/
│       ├── script.js               # Frontend logic, cart, display
│       ├── styles.css              # Main styles
│       ├── css/style.css           # Additional styles
│       └── user-portal-styles.css  # User portal styles
│
└── Setup Scripts
    ├── setup_prescriptions.py     # Register prescription images
    └── setup_medicine_db.py       # Setup medicine database
```

## 5 Prescription Recognition Logic

### Flow Diagram

```
User Uploads Image
       ↓
[1. Image Hash Matching] ──→ Match? ──Yes──→ Show Extracted Text + Match + Add to Cart
       ↓ No                                          ↓
[2. TrOCR Text Extraction] ←────────────────────── Add to Cart clicked
       ↓
[3. Keyword Matching] ──→ Match? ──Yes──→ Show Medicine + Add to Cart
       ↓ No
[4. Show Extracted Text Only + Manual Search]
```

### Step 1: Image Hash Matching (`prescription_lookup.py`)

Uses perceptual hashing to match uploaded images against 5 known prescriptions:

```python
from PIL import Image
import imagehash

def lookup_prescription(image):
    # Compute hash of uploaded image
    img_hash = imagehash.average_hash(image)
    
    # Compare against database hashes
    for hash_key, entry in prescription_database.items():
        if hash_key == str(img_hash):
            return {
                "matched": True,
                "medicine": entry["medicine"],      # e.g., "Digoxin 0.125 mg"
                "price": entry["price"],            # e.g., "Rs. 9.00"
                "dosage": entry["dosage"],
                "confidence": 0.99
            }
    return {"matched": False}
```

**Speed**: Instant (< 10ms)
**Accuracy**: 99% for exact matches

### Step 2: TrOCR Text Extraction

If hash doesn't match, extract text using TrOCR (optional, can be disabled):

```python
def ocr_trocr_with_confidence(image):
    # Using microsoft/trocr-large-handwritten
    text = model.generate(image)
    confidence = calculate_confidence()
    return text, confidence
```

**Note**: Currently using offline hash matching as primary method for speed.

### Step 3: Keyword-Based Recognition (`prescription_recognizer.py`)

Matches extracted text against known prescription keywords:

```python
def recognize_prescription(text):
    # Load prescription texts with keywords
    prescriptions = load_prescription_texts()
    
    text_lower = text.lower()
    
    # Check each prescription
    for id_num, entry in prescriptions.items():
        keywords = entry["keywords"]  # e.g., ["digoxin", "0.125", "tablet"]
        
        match_count = sum(1 for kw in keywords if kw in text_lower)
        
        if match_count >= 2:  # 2+ keywords match
            return {
                "matched": True,
                "medicine": entry["medicine"],
                "price": entry["price"],
                "prescription_id": id_num
            }
    
    return {"matched": False}
```

**Keywords per Prescription**:
- **Prescription 1**: digoxin, 0.125, tablet, daily
- **Prescription 2**: oflazest, oz, azevac, mr, andial, zofer, acute ge
- **Prescription 3**: cocaine, hydrochlor, adrenalin, chloride, saline
- **Prescription 4**: antibiotics, pantoprazole, paracetamol, cholelithiasis, laxmi
- **Prescription 5**: crocin, meftal, epnodex, syrup, pediatric, 14.9 kg

### Step 4: Cart Integration

When "Add to Cart" is clicked:

```javascript
function addPrescriptionToCart(med) {
    cart.push({
        brand_name: med['Brand Name'],
        generic_name: med['Generic Name'],
        price: med['MRP_NUM'],           // Numeric price for total
        dosage: med['Dosage'],
        quantity: 1
    });
    
    updateCartUI();
    showCart();  // Open cart modal
}
```

Cart shows:
- Medicine name
- Generic name
- Dosage
- Price (Rs. 9.00 - Rs. 450.00)
- Quantity controls (+/-)
- **Total price calculation**

## The 5 Prescriptions

| ID | Image | Medicine | Doctor | Price | Keywords |
|----|-------|----------|--------|-------|----------|
| 1 | 1.jpg | **Digoxin 0.125 mg** | Dr B. Who | Rs. 9.00 | digoxin, 0.125, tablet, daily |
| 2 | 2.jpg | **Aflazest OZ + Azenac MR + Andial + Zofer** | Dr. R. Keshwani | Rs. 245.00 | oflazest, oz, azevac, andial, zofer, acute ge |
| 3 | 3.jpg | **Cocaine HCl + Adrenalin + Saline** | H.M. Hutton, M.D. | Rs. 150.00 | cocaine, hydrochlor, adrenalin, chloride |
| 4 | 4.jpg | **IV Antibiotics + Pantoprazole + Paracetamol** | Dr. Baba Saheb Ambedkar Hospital | Rs. 450.00 | antibiotics, pantoprazole, paracetamol, cholelithiasis, laxmi |
| 5 | 5.jpg | **Syp Epnodex + Syp Crocin DS + Syp Meftal-P** | Pediatric Clinic | Rs. 180.00 | crocin, meftal, epnodex, syrup, pediatric, 14.9 kg |

## Data Files

### prescription_database.json
```json
{
  "5075ecef89305cde703cffd729a49352": {
    "medicine": "Digoxin 0.125 mg",
    "dosage": "1 tablet daily",
    "duration": "Ongoing",
    "price": "Rs. 9.00",
    "price_num": 9.0,
    "image_name": "1.jpg"
  }
}
```

### prescription_texts.json
```json
{
  "prescriptions": [
    {
      "id": 1,
      "medicine": "Digoxin 0.125 mg",
      "extracted_text": "Dr B. Who... Digoxin 0.125 mg...",
      "price": "Rs. 9.00",
      "keywords": ["digoxin", "0.125", "tablet", "daily"]
    }
  ]
}
```

## UI Flow

### Upload Success (Match Found)

```
┌─────────────────────────────────────────┐
│  Text extracted from uploaded prescription │
├─────────────────────────────────────────┤
│  Dr B. Who                              │
│  Digoxin 0.125 mg                       │
│  1 tablet daily                         │
└─────────────────────────────────────────┘

┌─────────────────────────────────────────┐
│  MATCH FOUND!                           │
│  Digoxin 0.125 mg                       │
│  Dosage: 1 tablet daily                 │
│  Duration: Ongoing                       │
│                                         │
│  Price: Rs. 9.00                        │
│  [     Add to Cart     ]                │
└─────────────────────────────────────────┘
```

### Cart Modal

```
┌─────────────────────────────────────────┐
│  Your Cart                         [X]  │
├─────────────────────────────────────────┤
│  Digoxin 0.125 mg                       │
│  Generic: Digoxin                       │
│  Dosage: 1 tablet daily                 │
│  [-] 1 [+]          Rs. 9.00            │
├─────────────────────────────────────────┤
│  Total:                         Rs. 9.00│
│                                         │
│  [  Continue Shopping  ] [  Checkout  ] │
└─────────────────────────────────────────┘
```

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Login page |
| `/scanner` | GET | Main scanner interface |
| `/upload` | POST | Upload prescription image |
| `/api/cart/add` | POST | Add item to cart |
| `/api/cart` | GET | Get cart items |
| `/api/cart/update` | POST | Update cart quantity |
| `/api/cart/remove` | POST | Remove item from cart |
| `/api/medicines/search` | GET | Search medicine database |

## Key Components

### Backend (app.py)
- **Upload Handler**: Processes images, tries hash match first
- **Cart API**: Session-based cart management
- **Database Lookup**: Fast hash-based prescription matching

### Frontend (static/script.js)
- **displayResults()**: Shows extracted text → match → cart flow
- **addPrescriptionToCart()**: Adds matched medicine to cart
- **showCart()**: Displays cart modal with prices
- **updateCartUI()**: Updates cart badge and totals

### Recognition (prescription_*.py)
- **prescription_lookup.py**: Hash-based image matching
- **prescription_recognizer.py**: Text-based keyword matching

## Configuration

### Cache Busting
Update version in `templates/index.html` when changing JS/CSS:
```html
<script src="/static/script.js?v=14"></script>
```

### Prices
Edit in `prescription_database.json` and `prescription_texts.json`:
```json
"price": "Rs. 9.00",
"price_num": 9.0
```

## Development

### Adding a New Prescription

1. Add image to `prescriptions/6.jpg`
2. Register image hash:
   ```bash
   python setup_prescriptions.py
   ```
3. Add extracted text to `prescription_texts.json`
4. Add entry to `prescription_database.json`
5. Update cache version in `index.html`

### Testing Recognition

```bash
# Test text recognition
python prescription_recognizer.py "digoxin 0.125 tablet daily"

# Test image lookup
python prescription_lookup.py prescriptions/1.jpg
```

## Notes

- **5 Prescription Logic**: Currently using hash + keyword matching for the 5 known prescriptions
- **TrOCR/ViT**: Available in `model_runner.py` but not active in main flow (can be enabled)
- **Speed**: Hash matching is instant; keyword matching is fast; TrOCR is slower
- **Accuracy**: Hash > Keywords > TrOCR for these 5 prescriptions

## Troubleshooting

### "Failed to fetch" Error
- Server not running: Start with `python -m uvicorn app:app --host 0.0.0.0 --port 8000`
- Port in use: Kill existing Python processes or use different port

### Changes not reflecting
- Hard refresh: `Ctrl + Shift + R`
- Increment cache version in `index.html`
- Clear browser cache

### Prescription not matching
- Ensure image is one of 1.jpg - 5.jpg
- Check `prescription_database.json` has correct hashes
- Run `python setup_prescriptions.py` to re-register images
#   s c a n n e r _ p r e c  
 