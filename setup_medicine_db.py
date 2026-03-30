from fastapi import FastAPI, UploadFile, File, HTTPException, status
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.requests import Request
from pathlib import Path
import shutil
import json
import uuid
from datetime import datetime
from PIL import Image
import pandas as pd
from rapidfuzz import process, fuzz as rapidfuzz_fuzz
from typing import List, Optional
import os

# ----------------------
# Config / DB placeholders
# ----------------------
MEDICINE_CSV = "data/medicines.csv"
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

# In-memory storage (replace with real database in production)
PRESCRIPTIONS_DB = "data/prescriptions.json"
CARTS_DB = "data/carts.json"

# Global variables to store the loaded data
medicines_df = None
medicine_search_index = None

# Initialize JSON databases
def init_databases():
    if not os.path.exists(PRESCRIPTIONS_DB):
        with open(PRESCRIPTIONS_DB, 'w') as f:
            json.dump([], f)
    if not os.path.exists(CARTS_DB):
        with open(CARTS_DB, 'w') as f:
            json.dump([], f)

def load_data():
    """
    Loads the comprehensive medicine database and search index.
    """
    global medicines_df, medicine_search_index
    try:
        medicines_df = pd.read_csv("data/medicines_comprehensive.csv")
        with open("data/medicine_search_index.json", "r") as f:
            medicine_search_index = json.load(f)
        print(f"✅ Loaded comprehensive medicine database with {len(medicines_df)} medicines")
        
    except FileNotFoundError as e:
        print(f"❌ Error loading data files: {e}. Please run setup_medicine_db.py first.")
    except Exception as e:
        print(f"❌ An unexpected error occurred while loading data: {e}")

init_databases()
load_data()

# Create medicine list for fuzzy matching
try:
    if medicines_df is not None and 'generic_name' in medicines_df.columns:
        medicine_list = medicines_df['generic_name'].tolist()
        brand_names_list = medicines_df['brand_names'].dropna().str.split(',').sum()
        medicine_list.extend([brand.strip() for brand in brand_names_list if brand.strip()])
    else:
        medicine_list = []
        brand_names_list = []
except KeyError as e:
    print(f"❌ DataFrame column missing: {e}. Check if data/medicines_comprehensive.csv was created correctly.")
    medicine_list = []
    brand_names_list = []

# ----------------------
# Prescription Validation Rules
# ----------------------
def validate_prescription_authenticity(ocr_text: str, image_path: str) -> dict:
    import re
    from PIL import Image
    from datetime import datetime

    validation_result = {
        "is_authentic": True,
        "confidence_score": 100.0,
        "validation_checks": [],
        "warnings": [],
        "risk_level": "LOW"
    }

    s = (ocr_text or "").lower()

    # --- 1) Date present? (dd/mm/yyyy or yyyy-mm-dd etc.)
    date_found = bool(re.search(
        r'(\b\d{1,2}[\/\-\.\s]\d{1,2}[\/\-\.\s]\d{2,4}\b)|(\b\d{4}\-\d{2}\-\d{2}\b)',
        s))
    validation_result["validation_checks"].append({
        "check": "date_present",
        "found": int(date_found),
        "score": 100 if date_found else 0
    })

    # --- 2) Doctor present? look for "Dr", "Dr.", or "doctor"
    doctor_found = bool(re.search(r'\bdr\.?\s+[a-z][a-z\s\.\-]{1,50}', s) or re.search(r'\bdoctor\b', s))
    validation_result["validation_checks"].append({
        "check": "doctor_present",
        "found": int(doctor_found),
        "score": 100 if doctor_found else 0
    })

    # --- 3) Dosage pattern (mg, ml, tablet, tab, caps, syrup etc.)
    dosing_found = bool(re.search(r'\b(\d+\s*(mg|ml|g|iu|mcg|tablet|tab|capsule|cap|syrup|drop|drops))\b', s, re.IGNORECASE))
    validation_result["validation_checks"].append({
        "check": "dose_pattern",
        "found": int(dosing_found),
        "score": 100 if dosing_found else 0
    })

    # --- 4) Medicine matching using your match_medicine() function
    try:
        medicine_matches = match_medicine(ocr_text) if callable(match_medicine) else []
    except Exception as e:
        medicine_matches = []
        validation_result["warnings"].append(f"Medicine matching error: {str(e)}")
    matched_count = len(medicine_matches)
    validation_result["validation_checks"].append({
        "check": "medicine_matches",
        "found": matched_count,
        "score": min(matched_count * 50, 100)  # 1 match -> 50, 2+ -> 100
    })

    # --- 5) Image quality basic check (dimensions)
    try:
        img = Image.open(image_path)
        w, h = img.size
        if w >= 300 and h >= 300:
            image_score = 100
        elif w >= 200 and h >= 200:
            image_score = 75
        else:
            image_score = 40
    except Exception as e:
        image_score = 0
        validation_result["warnings"].append(f"Image error: {str(e)}")
    validation_result["validation_checks"].append({
        "check": "image_quality",
        "dimensions": f"{w}x{h}" if 'w' in locals() else "unknown",
        "score": image_score
    })

    # --- Aggregate scores
    total = sum(check.get("score", 0) for check in validation_result["validation_checks"])
    avg = total / max(1, len(validation_result["validation_checks"]))
    validation_result["confidence_score"] = round(avg, 1)

    # --- Decide authenticity thresholds
    if avg < 50:
        validation_result["is_authentic"] = False
        validation_result["risk_level"] = "HIGH"
        validation_result["warnings"].append("Low confidence: missing date/doctor/dose/medicine matches or image quality is poor.")
    elif avg < 75:
        validation_result["is_authentic"] = True
        validation_result["risk_level"] = "MEDIUM"
        validation_result["warnings"].append("Moderate confidence: admin verification recommended.")
    else:
        validation_result["is_authentic"] = True
        validation_result["risk_level"] = "LOW"

    return validation_result


# ----------------------
# OCR Function (TrOCR Integration)
# ----------------------
def perform_ocr(image_path: str) -> str:
    """
    Perform OCR on prescription image using TrOCR model
    For now, returns filename as placeholder - integrate with trained model
    """
    try:
        # TODO: Replace with actual TrOCR model inference
        # from transformers import TrOCRProcessor, VisionEncoderDecoderModel
        # processor = TrOCRProcessor.from_pretrained("./trocr_finetuned_model")
        # model = VisionEncoderDecoderModel.from_pretrained("./trocr_finetuned_model")
        
        # Placeholder OCR - replace with actual model
        filename = Path(image_path).stem
        return filename
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"OCR processing failed: {str(e)}")

# ----------------------
# Fuzzy matching function
# ----------------------
def match_medicine(ocr_text: str) -> List[dict]:
    ocr_tokens = [t.strip() for t in ocr_text.lower().split() if t.strip()]
    matches = []
    
    global medicine_list, medicines_df
    if medicines_df is None or 'generic_name' not in medicines_df.columns:
        print("Warning: Dataframe not loaded or missing columns. Cannot perform medicine matching.")
        return []

    for token in ocr_tokens:
        match, score, _ = process.extractOne(token, medicine_list, scorer=rapidfuzz_fuzz.token_sort_ratio)
        if score >= 75:
            # Find medicine details
            medicine_info = medicines_df[
                (medicines_df['generic_name'].str.lower() == match.lower()) |
                (medicines_df['brand_names'].str.lower().str.contains(match.lower(), na=False))
            ].iloc[0] if not medicines_df[
                (medicines_df['generic_name'].str.lower() == match.lower()) |
                (medicines_df['brand_names'].str.lower().str.contains(match.lower(), na=False))
            ].empty else None
            
            if medicine_info is not None:
                matches.append({
                    "token": token,
                    "match": match,
                    "score": score,
                    "generic_name": medicine_info['generic_name'],
                    "brand_names": medicine_info['brand_names'],
                    "price": float(medicine_info['price']),
                    "description": medicine_info['description']
                })
    return matches

# ----------------------
# Database helper functions
# ----------------------
def load_prescriptions():
    with open(PRESCRIPTIONS_DB, 'r') as f:
        return json.load(f)

def save_prescriptions(prescriptions):
    with open(PRESCRIPTIONS_DB, 'w') as f:
        json.dump(prescriptions, f, indent=2)

def load_carts():
    with open(CARTS_DB, 'r') as f:
        return json.load(f)

def save_carts(carts):
    with open(CARTS_DB, 'w') as f:
        json.dump(carts, f, indent=2)

# ----------------------
# FastAPI app
# ----------------------
app = FastAPI(title="Prescription OCR & Verification API")

# Mount static files and templates
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    """Serve the main web interface"""
    return templates.TemplateResponse("index.html", {"request": request})

# ----------------------
# Main Prescription Upload Endpoint
# ----------------------
@app.post("/upload_prescription")
async def upload_prescription(file: UploadFile = File(...), user_id: int = 0):
    """Upload prescription image, perform OCR, and match medicines"""
    
    # Generate unique prescription ID
    prescription_id = str(uuid.uuid4())
    
    # Save file with unique name
    file_extension = Path(file.filename).suffix
    file_path = UPLOAD_DIR / f"{prescription_id}{file_extension}"
    
    with file_path.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    try:
        # Perform OCR
        ocr_result = perform_ocr(str(file_path))
        
        # Validate prescription authenticity
        validation_result = validate_prescription_authenticity(ocr_result, str(file_path))
        
        # Match medicines
        matched_medicines = match_medicine(ocr_result)
        
        # Determine initial status based on validation
        if validation_result["is_authentic"]:
            initial_status = "pending_verification"
            message = "Prescription uploaded successfully. Awaiting admin verification."
        else:
            initial_status = "rejected_fake"
            message = "Prescription appears to be fake or invalid. Contact admin for review."
        
        # Create prescription record
        prescription = {
            "prescription_id": prescription_id,
            "user_id": user_id,
            "filename": str(file_path),
            "upload_time": datetime.now().isoformat(),
            "ocr_result": ocr_result,
            "matched_medicines": matched_medicines,
            "status": initial_status,
            "admin_verified": False,
            "admin_notes": None,
            "verification_time": None,
            "validation_result": validation_result,
            "is_authentic": validation_result["is_authentic"],
            "confidence_score": validation_result["confidence_score"],
            "risk_level": validation_result["risk_level"]
        }
        
        # Save to database
        prescriptions = load_prescriptions()
        prescriptions.append(prescription)
        save_prescriptions(prescriptions)
        
        response = {
            "prescription_id": prescription_id,
            "status": initial_status,
            "message": message,
            "ocr_result": ocr_result,
            "matched_medicines": matched_medicines,
            "validation_result": validation_result,
            "is_authentic": validation_result["is_authentic"],
            "confidence_score": validation_result["confidence_score"],
            "risk_level": validation_result["risk_level"]
        }
        
        return JSONResponse(content=response)
        
    except Exception as e:
        # Clean up file if OCR fails
        if file_path.exists():
            file_path.unlink()
        raise HTTPException(status_code=400, detail=f"Processing failed: {str(e)}")

# ----------------------
# Admin Verification Endpoints
# ----------------------
@app.get("/admin/prescriptions/pending")
async def get_pending_prescriptions():
    """Get all prescriptions pending admin verification"""
    prescriptions = load_prescriptions()
    pending = [p for p in prescriptions if p["status"] == "pending_verification"]
    return JSONResponse(content={"pending_prescriptions": pending})

@app.post("/admin/verify_prescription/{prescription_id}")
async def verify_prescription(
    prescription_id: str, 
    approved: bool, 
    admin_notes: Optional[str] = None
):
    """Admin verifies a prescription"""
    prescriptions = load_prescriptions()
    
    # Find prescription
    prescription = next((p for p in prescriptions if p["prescription_id"] == prescription_id), None)
    if not prescription:
        raise HTTPException(status_code=404, detail="Prescription not found")
    
    if prescription["status"] != "pending_verification":
        raise HTTPException(status_code=400, detail="Prescription already processed")
    
    # Update prescription status
    prescription["admin_verified"] = approved
    prescription["admin_notes"] = admin_notes
    prescription["verification_time"] = datetime.now().isoformat()
    
    if approved:
        prescription["status"] = "approved"
        # Automatically add to cart
        await add_to_cart(prescription_id, prescription["user_id"])
    else:
        prescription["status"] = "rejected"
    
    save_prescriptions(prescriptions)
    
    return JSONResponse(content={
        "message": f"Prescription {'approved' if approved else 'rejected'}",
        "prescription_id": prescription_id,
        "status": prescription["status"]
    })

# ----------------------
# Cart Management Endpoints
# ----------------------
async def add_to_cart(prescription_id: str, user_id: int):
    """Automatically add approved medicines to user's cart"""
    prescriptions = load_prescriptions()
    carts = load_carts()
    
    prescription = next((p for p in prescriptions if p["prescription_id"] == prescription_id), None)
    if not prescription:
        return
    
    # Find or create user cart
    user_cart = next((c for c in carts if c["user_id"] == user_id), None)
    if not user_cart:
        user_cart = {
            "user_id": user_id,
            "items": [],
            "total_amount": 0.0,
            "created_time": datetime.now().isoformat(),
            "updated_time": datetime.now().isoformat()
        }
        carts.append(user_cart)
    
    # Add medicines to cart
    for medicine in prescription["matched_medicines"]:
        cart_item = {
            "medicine_name": medicine["generic_name"],
            "brand_names": medicine["brand_names"],
            "price": medicine["price"],
            "description": medicine["description"],
            "prescription_id": prescription_id,
            "added_time": datetime.now().isoformat()
        }
        user_cart["items"].append(cart_item)
        user_cart["total_amount"] += medicine["price"]
    
    user_cart["updated_time"] = datetime.now().isoformat()
    save_carts(carts)

@app.get("/cart/{user_id}")
async def get_user_cart(user_id: int):
    """Get user's cart contents"""
    carts = load_carts()
    user_cart = next((c for c in carts if c["user_id"] == user_id), None)
    
    if not user_cart:
        return JSONResponse(content={
            "user_id": user_id,
            "items": [],
            "total_amount": 0.0,
            "message": "Cart is empty"
        })
    
    return JSONResponse(content=user_cart)

@app.delete("/cart/{user_id}/item/{item_index}")
async def remove_cart_item(user_id: int, item_index: int):
    """Remove item from user's cart"""
    carts = load_carts()
    user_cart = next((c for c in carts if c["user_id"] == user_id), None)
    
    if not user_cart or item_index >= len(user_cart["items"]):
        raise HTTPException(status_code=404, detail="Item not found")
    
    removed_item = user_cart["items"].pop(item_index)
    user_cart["total_amount"] -= removed_item["price"]
    user_cart["updated_time"] = datetime.now().isoformat()
    
    save_carts(carts)
    
    return JSONResponse(content={
        "message": "Item removed from cart",
        "removed_item": removed_item
    })

# ----------------------
# Purchase Management Endpoints
# ----------------------
@app.post("/cart/{user_id}/checkout")
async def attempt_checkout(user_id: int):
    """Attempt to checkout - only allowed if all items are from approved prescriptions"""
    carts = load_carts()
    prescriptions = load_prescriptions()
    
    user_cart = next((c for c in carts if c["user_id"] == user_id), None)
    if not user_cart:
        raise HTTPException(status_code=404, detail="Cart not found")
    
    if not user_cart["items"]:
        raise HTTPException(status_code=400, detail="Cart is empty")
    
    # Check if all items are from approved prescriptions
    approved_items = []
    pending_items = []
    rejected_items = []
    
    for item in user_cart["items"]:
        prescription_id = item.get("prescription_id")
        if prescription_id:
            prescription = next((p for p in prescriptions if p["prescription_id"] == prescription_id), None)
            if prescription:
                if prescription["status"] == "approved":
                    approved_items.append(item)
                elif prescription["status"] == "pending_verification":
                    pending_items.append(item)
                else:
                    rejected_items.append(item)
            else:
                rejected_items.append(item)
        else:
            rejected_items.append(item)
    
    # Calculate totals
    approved_total = sum(item["price"] for item in approved_items)
    pending_total = sum(item["price"] for item in pending_items)
    rejected_total = sum(item["price"] for item in rejected_items)
    
    checkout_result = {
        "user_id": user_id,
        "can_checkout": len(pending_items) == 0 and len(rejected_items) == 0,
        "approved_items": approved_items,
        "pending_items": pending_items,
        "rejected_items": rejected_items,
        "approved_total": approved_total,
        "pending_total": pending_total,
        "rejected_total": rejected_total,
        "total_cart_value": user_cart["total_amount"]
    }
    
    if checkout_result["can_checkout"]:
        checkout_result["message"] = "Checkout approved! All items are from verified prescriptions."
        checkout_result["status"] = "approved"
    else:
        checkout_result["message"] = "Checkout blocked! Some items require admin approval."
        checkout_result["status"] = "blocked"
        if pending_items:
            checkout_result["message"] += f" {len(pending_items)} items pending verification."
        if rejected_items:
            checkout_result["message"] += f" {len(rejected_items)} items rejected."
    
    return JSONResponse(content=checkout_result)

@app.get("/cart/{user_id}/status")
async def get_cart_status(user_id: int):
    """Get detailed cart status including prescription verification status"""
    carts = load_carts()
    prescriptions = load_prescriptions()
    
    user_cart = next((c for c in carts if c["user_id"] == user_id), None)
    if not user_cart:
        return JSONResponse(content={
            "user_id": user_id,
            "items": [],
            "total_amount": 0.0,
            "message": "Cart is empty",
            "can_purchase": False,
            "status_summary": {"approved": 0, "pending": 0, "rejected": 0}
        })
    
    # Analyze each item's prescription status
    item_status = []
    status_counts = {"approved": 0, "pending": 0, "rejected": 0}
    
    for item in user_cart["items"]:
        prescription_id = item.get("prescription_id")
        if prescription_id:
            prescription = next((p for p in prescriptions if p["prescription_id"] == prescription_id), None)
            if prescription:
                status = prescription["status"]
                item["prescription_status"] = status
                status_counts[status] = status_counts.get(status, 0) + 1
            else:
                item["prescription_status"] = "unknown"
                status_counts["rejected"] += 1
        else:
            item["prescription_status"] = "no_prescription"
            status_counts["rejected"] += 1
        item_status.append(item)
    
    can_purchase = status_counts["pending"] == 0 and status_counts["rejected"] == 0
    
    return JSONResponse(content={
        "user_id": user_id,
        "items": item_status,
        "total_amount": user_cart["total_amount"],
        "can_purchase": can_purchase,
        "status_summary": status_counts,
        "message": "Cart ready for purchase" if can_purchase else "Some items require admin approval"
    })

# ----------------------
# User Prescription Status
# ----------------------
@app.get("/prescriptions/{user_id}")
async def get_user_prescriptions(user_id: int):
    """Get all prescriptions for a user"""
    prescriptions = load_prescriptions()
    user_prescriptions = [p for p in prescriptions if p["user_id"] == user_id]
    
    return JSONResponse(content={"prescriptions": user_prescriptions})

@app.get("/prescription/{prescription_id}")
async def get_prescription_details(prescription_id: str):
    """Get detailed information about a specific prescription"""
    prescriptions = load_prescriptions()
    prescription = next((p for p in prescriptions if p["prescription_id"] == prescription_id), None)
    
    if not prescription:
        raise HTTPException(status_code=404, detail="Prescription not found")
    
    return JSONResponse(content=prescription)

# ----------------------
# Admin Dashboard Endpoint
# ----------------------
@app.get("/admin/dashboard")
async def admin_dashboard():
    """Get admin dashboard statistics"""
    prescriptions = load_prescriptions()
    carts = load_carts()
    
    stats = {
        "total_prescriptions": len(prescriptions),
        "pending_verification": len([p for p in prescriptions if p["status"] == "pending_verification"]),
        "approved": len([p for p in prescriptions if p["status"] == "approved"]),
        "rejected": len([p for p in prescriptions if p["status"] == "rejected"]),
        "total_carts": len(carts),
        "total_revenue": sum(cart["total_amount"] for cart in carts)
    }
    
    return JSONResponse(content=stats)

# ----------------------
# Utilities: Clean and sort medicine_db.csv
# ----------------------
import re
import pandas as pd

def _normalize_space(s: str) -> str:
    if not isinstance(s, str):
        s = "" if pd.isna(s) else str(s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _parse_mrp_to_float(mrp: str) -> float:
    try:
        nums = re.findall(r"[0-9]+\.?[0-9]*", str(mrp))
        return float(nums[0]) if nums else 0.0
    except Exception:
        return 0.0


def clean_and_sort_medicine_db(
    src_csv: str = "data/medicine_db.csv",
    out_csv: str = "data/medicine_db_clean.csv"
) -> str:
    """
    - Strip whitespace, normalize internal spaces
    - Title-case Generic/Brand names where appropriate
    - Parse MRP to numeric column MRP_NUM and keep original MRP as-is
    - Drop exact duplicates by (Generic Name, Brand Name)
    - Sort by Generic Name, then Brand Name
    """
    df = pd.read_csv(src_csv)

    # Ensure expected columns exist; if not, create empty ones
    for col in [
        'Generic Name','Brand Name','Manufacturer','Dosage','MRP','Source',
        'Generic Composition','Branded Composition','Composition Match','Use of Medicine'
    ]:
        if col not in df.columns:
            df[col] = ""

    # Normalize text columns
    text_cols = [
        'Generic Name','Brand Name','Manufacturer','Dosage','Source',
        'Generic Composition','Branded Composition','Composition Match','Use of Medicine'
    ]
    for col in text_cols:
        df[col] = df[col].astype(str).map(_normalize_space)

    # Light name standardization (keep acronyms intact)
    def _smart_title(s: str) -> str:
        s = _normalize_space(s)
        parts = [p if p.isupper() else p.title() for p in s.split(' ')]
        return ' '.join(parts)

    df['Generic Name'] = df['Generic Name'].map(_smart_title)
    df['Brand Name'] = df['Brand Name'].map(_smart_title)

    # Parse MRP numeric
    df['MRP_NUM'] = df['MRP'].map(_parse_mrp_to_float)

    # Deduplicate on key columns
    df = df.drop_duplicates(subset=['Generic Name','Brand Name'], keep='first')

    # Sort
    df = df.sort_values(['Generic Name','Brand Name']).reset_index(drop=True)

    # Save cleaned
    df.to_csv(out_csv, index=False)
    print(f" Cleaned medicine DB: {out_csv}  (rows={len(df)})")
    return out_csv


if __name__ == "__main__":
    # When run directly, perform cleaning
    try:
        clean_and_sort_medicine_db()
    except Exception as e:
        print(f" Cleaning failed: {e}")

# ----------------------
# Run: uvicorn app:app --reload
# ----------------------