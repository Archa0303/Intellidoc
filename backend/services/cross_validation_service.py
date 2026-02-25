"""
Cross-Validation Service
Performs N-way comparison between multiple documents and QR vs OCR validation.
"""
import re
import json
from datetime import datetime
from difflib import SequenceMatcher
from itertools import combinations

class MultiDocValidator:
    def __init__(self, name_threshold=0.80):
        self.name_threshold = name_threshold  # 80% similarity required

    def normalize_text(self, text):
        """Cleans names: lowercase, removes titles and non-alphabetic noise."""
        if not text:
            return ""
        text = str(text).lower().strip()
        text = re.sub(r'[^a-z\s]', '', text)
        titles = ['mr', 'mrs', 'ms', 'shri', 'smt', 'dr', 'kumar', 'kumari', 'devi']
        words = [w for w in text.split() if w not in titles]
        return " ".join(words)

    def calculate_name_similarity(self, name1, name2):
        """Computes similarity using Sequence and Token Sort Matching."""
        n1 = self.normalize_text(name1)
        n2 = self.normalize_text(name2)
        if not n1 or not n2: return 0.0

        standard_ratio = SequenceMatcher(None, n1, n2).ratio()
        s1, s2 = " ".join(sorted(n1.split())), " ".join(sorted(n2.split()))
        token_ratio = SequenceMatcher(None, s1, s2).ratio()
        return max(standard_ratio, token_ratio)

    def parse_date(self, date_val):
        """Normalizes and parses dates from various formats."""
        if not date_val: return None
        date_str = str(date_val).replace('.', '-').replace('/', '-').replace(' ', '-')
        
        for fmt in ['%d-%m-%Y', '%Y-%m-%d', '%d-%m-%y']:
            try:
                return datetime.strptime(date_str, fmt).date()
            except ValueError: continue
        
        year_match = re.search(r'\b(19|20)\d{2}\b', date_str)
        if year_match:
            try: return int(year_match.group())
            except: pass
        return None

    def validate_all(self, doc_list):
        """Performs N-way cross-validation."""
        num_docs = len(doc_list)
        if num_docs < 2:
            return {"status": "insufficient_data", "message": f"Min 2 docs required."}

        comparison_matrix, scores = [], []
        for doc_a, doc_b in combinations(doc_list, 2):
            f1, f2 = doc_a.get('extracted_fields', {}), doc_b.get('extracted_fields', {})
            type1, type2 = doc_a.get('document_type', 'Doc A'), doc_b.get('document_type', 'Doc B')

            name_sim = self.calculate_name_similarity(
                f1.get('name') or f1.get('full_name'), 
                f2.get('name') or f2.get('full_name')
            )

            dob1, dob2 = self.parse_date(f1.get('dob')), self.parse_date(f2.get('dob'))
            dob_match = False
            if dob1 and dob2:
                if isinstance(dob1, int) or isinstance(dob2, int):
                    y1 = dob1 if isinstance(dob1, int) else dob1.year
                    y2 = dob2 if isinstance(dob2, int) else dob2.year
                    dob_match = (y1 == y2)
                else: dob_match = (dob1 == dob2)
            elif not dob1 or not dob2: dob_match = "N/A"

            pair_is_valid = name_sim >= self.name_threshold and (dob_match is not False)
            scores.append(name_sim)
            comparison_matrix.append({
                "pair": f"{type1} vs {type2}",
                "name_similarity": f"{round(name_sim * 100, 1)}%",
                "dob_match": dob_match,
                "status": "PASS" if pair_is_valid else "FAIL"
            })

        avg_score = sum(scores) / len(scores) if scores else 0
        all_passed = all(p['status'] == "PASS" for p in comparison_matrix)
        status = "VERIFIED" if all_passed else ("REJECTED" if any(p['status'] == "FAIL" for p in comparison_matrix) else "MANUAL_REVIEW")

        return {
            "overall_status": status,
            "overall_trust_score": f"{round(avg_score * 100, 1)}%",
            "message": "All consistent" if all_passed else "Discrepancies found",
            "results": comparison_matrix
        }

# ==========================================================
# WRAPPER FUNCTION (Used by verification_routes.py)
# ==========================================================
def cross_validate_documents(doc_id, ocr_data, qr_data):
    """
    Standardizes the data and uses MultiDocValidator to check 
    OCR vs QR consistency for a single document.
    """
    validator = MultiDocValidator()
    
    # Create two 'virtual' documents to compare them
    doc_list = [
        {'document_type': 'OCR_Data', 'extracted_fields': ocr_data},
        {'document_type': 'QR_Data', 'extracted_fields': qr_data}
    ]
    
    validation_result = validator.validate_all(doc_list)
    
    # Format return for the route
    return {
        'is_match': validation_result['overall_status'] == "VERIFIED",
        'confidence_score': float(validation_result['overall_trust_score'].strip('%')),
        'discrepancies': [r for r in validation_result['results'] if r['status'] == "FAIL"],
        'message': validation_result['message']
    }

def get_service_status():
    return {"status": "active", "engine": "MultiDocValidator V2"}