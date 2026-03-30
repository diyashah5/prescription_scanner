import re
import pandas as pd
from rapidfuzz import process, fuzz as rapidfuzz_fuzz
from typing import List, Dict, Tuple, Set
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MedicineMatcher:
    def __init__(self, medicine_db_path: str = 'data/medicine_db_clean.csv'):
        """Initialize the medicine matcher with the medicine database."""
        self.medicine_db = self._load_medicine_db(medicine_db_path)
        self.medicine_names = self._extract_medicine_names()
        self.stopwords = self._load_stopwords()
        
    def _load_medicine_db(self, db_path: str) -> pd.DataFrame:
        """Load the medicine database from CSV."""
        try:
            df = pd.read_csv(db_path)
            logger.info(f"✅ Loaded medicine database with {len(df)} entries")
            return df
        except Exception as e:
            logger.error(f"❌ Failed to load medicine database: {e}")
            return pd.DataFrame()
    
    def _extract_medicine_names(self) -> List[str]:
        """Extract unique medicine names from the database."""
        names = set()
        if not self.medicine_db.empty:
            # Add both generic and brand names
            if 'Generic Name' in self.medicine_db.columns:
                names.update(self.medicine_db['Generic Name'].dropna().str.lower().tolist())
            if 'Brand Name' in self.medicine_db.columns:
                names.update(self.medicine_db['Brand Name'].dropna().str.lower().tolist())
        return list(names)
    
    def _load_stopwords(self) -> Set[str]:
        """Load common stopwords to ignore during matching."""
        medical_stopwords = {
            'tablet', 'tab', 'capsule', 'cap', 'mg', 'ml', 'mcg', 'iu', 'hr', 'sr', 'er', 'xr',
            'oral', 'topical', 'injection', 'injectable', 'solution', 'suspension', 'syrup',
            'drops', 'cream', 'ointment', 'gel', 'lotion', 'powder', 'spray', 'inhaler',
            'once', 'twice', 'thrice', 'daily', 'day', 'night', 'morning', 'evening',
            'before', 'after', 'meal', 'meals', 'food', 'empty', 'stomach', 'bedtime',
            'hourly', 'weekly', 'monthly', 'as', 'needed', 'prn', 'sos', 'if', 'needed',
            'apply', 'take', 'use', 'dose', 'dosage', 'prescribed', 'doctor', 'dr', 'md',
            'prescription', 'rx', 'refill', 'quantity', 'qty', 'dispense', 'sig', 'ud'
        }
        return medical_stopwords
    
    def clean_text(self, text: str) -> str:
        """Clean and normalize text for matching."""
        if not isinstance(text, str):
            return ""
        
        # Convert to lowercase and remove special characters
        text = text.lower()
        text = re.sub(r'[^a-z0-9\s]', ' ', text)
        
        # Remove numbers that aren't part of a word (like dosages)
        text = re.sub(r'\b\d+\b', '', text)
        
        # Remove extra whitespace
        text = ' '.join(text.split())
        return text.strip()
    
    def extract_medicine_candidates(self, ocr_text: str, min_confidence: int = 70) -> List[Dict]:
        """Extract potential medicine names from OCR text."""
        if not ocr_text or not self.medicine_names:
            return []
        
        # Clean the OCR text
        cleaned_text = self.clean_text(ocr_text)
        original_text = ocr_text.lower()
        
        # Generate n-grams (1-3 words)
        words = [w for w in cleaned_text.split() if w and w not in self.stopwords]
        ngrams = []
        
        # Add unigrams, bigrams, and trigrams
        for n in range(1, 4):
            ngrams.extend([' '.join(words[i:i+n]) for i in range(len(words)-n+1)])
        
        # Remove duplicates while preserving order
        ngrams = list(dict.fromkeys(ngrams))
        
        # Also check for exact medicine names in the original text
        for medicine_name in self.medicine_names:
            if medicine_name in original_text and medicine_name not in ngrams:
                ngrams.append(medicine_name)
        
        # Find matches using fuzzy matching
        matched_medicines = []
        matched_terms = set()
        
        for term in ngrams:
            if not term or len(term) < 3:  # Skip very short terms
                continue
                
            # Find best match in medicine names
            match, score, _ = process.extractOne(term, self.medicine_names, scorer=rapidfuzz_fuzz.WRatio)
            
            if score >= min_confidence and match not in matched_terms:
                matched_terms.add(match)
                
                # Get medicine details from database
                medicine_data = self._get_medicine_details(match)
                
                matched_medicines.append({
                    'matched_term': term,
                    'medicine_name': match,
                    'confidence': score,
                    'details': medicine_data,
                    'status': 'pending_approval'
                })
        
        # Sort by confidence score (highest first)
        matched_medicines.sort(key=lambda x: x['confidence'], reverse=True)
        
        return matched_medicines
    
    def _get_medicine_details(self, medicine_name: str) -> Dict:
        """Get additional details for a matched medicine."""
        if self.medicine_db.empty:
            return {}
            
        # Try to find in brand names first, then generic names
        for col in ['Brand Name', 'Generic Name']:
            if col in self.medicine_db.columns:
                # Try exact match (case insensitive)
                matches = self.medicine_db[
                    self.medicine_db[col].str.lower() == medicine_name.lower()
                ]
                if not matches.empty:
                    return matches.iloc[0].to_dict()
                
                # Try partial match (contains)
                partial_matches = self.medicine_db[
                    self.medicine_db[col].str.lower().str.contains(medicine_name.lower(), na=False)
                ]
                if not partial_matches.empty:
                    return partial_matches.iloc[0].to_dict()
        
        return {}

# Example usage
if __name__ == "__main__":
    matcher = MedicineMatcher()
    
    test_text = """
    Rx
    
    Patient: John Doe
    
    Telma 40mg 1-0-1 after meals
    Losar 25mg 0-0-1 at bedtime
    
    Dr. Smith
    """
    
    matches = matcher.extract_medicine_candidates(test_text)
    print("\nMatched Medicines:")
    for i, match in enumerate(matches, 1):
        print(f"{i}. {match['medicine_name']} (Confidence: {match['confidence']:.1f}%)")
        print(f"   Matched from: '{match['matched_term']}'")
        if match['details']:
            print(f"   Details: {match['details'].get('Generic Name', 'N/A')} | {match['details'].get('Manufacturer', 'N/A')}")
