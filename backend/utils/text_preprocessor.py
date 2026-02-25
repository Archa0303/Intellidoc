"""
Text Preprocessing Utilities
Handles text cleaning, normalization, and OCR error correction
"""
import re


def clean_text(text):
    """Basic text cleaning"""
    if not text:
        return ""
    
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text)
    
    # Remove leading/trailing whitespace
    text = text.strip()
    
    return text


def normalize_text(text):
    """Normalize text for better matching"""
    if not text:
        return ""
    
    # Convert to lowercase for comparison
    text = text.lower()
    
    # Remove special characters except spaces and basic punctuation
    text = re.sub(r'[^\w\s.,/-]', '', text)
    
    return text


def correct_ocr_errors(text):
    """
    Correct common OCR errors
    These are typical character substitutions that OCR makes
    """
    if not text:
        return ""
    
    # Common OCR substitutions in numbers
    number_corrections = {
        'O': '0',  # Letter O to zero
        'o': '0',
        'I': '1',  # Letter I to one
        'l': '1',  # Lowercase L to one
        'S': '5',  # S to five (in numeric context)
        'B': '8',  # B to eight (in numeric context)
        'Z': '2',  # Z to two
    }
    
    # Apply corrections in numeric contexts (surrounded by digits)
    def replace_in_numbers(match):
        char = match.group(0)
        return number_corrections.get(char, char)
    
    # Pattern to find letters surrounded by digits
    text = re.sub(r'(?<=\d)[OoIlSBZ](?=\d)', replace_in_numbers, text)
    
    return text


def extract_lines(text):
    """Extract non-empty lines from text"""
    if not text:
        return []
    
    lines = text.split('\n')
    return [line.strip() for line in lines if line.strip()]


def remove_noise_characters(text):
    """Remove noise characters that OCR might introduce"""
    if not text:
        return ""
    
    # Remove isolated special characters
    text = re.sub(r'(?<!\w)[^\w\s](?!\w)', '', text)
    
    # Remove multiple consecutive special characters
    text = re.sub(r'[^\w\s]{3,}', ' ', text)
    
    return text


def standardize_date_format(date_str):
    """Standardize date to DD/MM/YYYY format"""
    if not date_str:
        return None
    
    # Try different formats
    import re
    from datetime import datetime
    
    formats = [
        (r'(\d{2})[/-](\d{2})[/-](\d{4})', '%d/%m/%Y'),  # DD/MM/YYYY
        (r'(\d{4})[/-](\d{2})[/-](\d{2})', '%Y/%m/%d'),  # YYYY-MM-DD
    ]
    
    for pattern, fmt in formats:
        match = re.match(pattern, date_str)
        if match:
            try:
                # Reconstruct date string
                if fmt == '%d/%m/%Y':
                    return f"{match.group(1)}/{match.group(2)}/{match.group(3)}"
                elif fmt == '%Y/%m/%d':
                    return f"{match.group(3)}/{match.group(2)}/{match.group(1)}"
            except:
                continue
    
    return date_str


def format_aadhaar_number(number):
    """Format Aadhaar number with spaces"""
    # Remove all non-digits
    digits = re.sub(r'\D', '', number)
    
    if len(digits) == 12:
        return f"{digits[:4]} {digits[4:8]} {digits[8:]}"
    
    return number


def format_pan_number(number):
    """Format PAN number to uppercase"""
    return number.upper().strip()


def extract_keywords(text, min_length=3):
    """Extract keywords from text"""
    if not text:
        return []
    
    # Tokenize
    words = re.findall(r'\b[a-zA-Z]+\b', text.lower())
    
    # Filter by length
    keywords = [w for w in words if len(w) >= min_length]
    
    # Remove common stop words
    stop_words = {'the', 'and', 'for', 'are', 'but', 'not', 'you', 'all', 'can', 
                  'had', 'her', 'was', 'one', 'our', 'out', 'has', 'have', 'been'}
    
    keywords = [w for w in keywords if w not in stop_words]
    
    return list(set(keywords))
