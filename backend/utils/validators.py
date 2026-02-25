"""
Data Validation Utilities
Validates extracted fields and calculates confidence adjustments
"""
import re
from datetime import datetime


def validate_aadhaar(number):
    """
    Validate Aadhaar number
    - Must be 12 digits
    - Cannot start with 0 or 1
    """
    # Remove spaces and hyphens
    cleaned = re.sub(r'[\s-]', '', str(number))
    
    if len(cleaned) != 12:
        return False, "Aadhaar must be 12 digits"
    
    if not cleaned.isdigit():
        return False, "Aadhaar must contain only digits"
    
    if cleaned[0] in ['0', '1']:
        return False, "Aadhaar cannot start with 0 or 1"
    
    return True, None


def validate_pan(number):
    """
    Validate PAN number
    - Format: AAAAA9999A
    - 5 letters + 4 digits + 1 letter
    - 4th character indicates holder type
    """
    pan = str(number).upper().strip()
    
    if len(pan) != 10:
        return False, "PAN must be 10 characters"
    
    # Check format
    if not re.match(r'^[A-Z]{5}\d{4}[A-Z]$', pan):
        return False, "Invalid PAN format"
    
    # Check 4th character (holder type)
    valid_types = ['P', 'C', 'H', 'F', 'A', 'T', 'B', 'L', 'J', 'G']
    if pan[3] not in valid_types:
        return False, f"Invalid PAN holder type: {pan[3]}"
    
    return True, None


def validate_date(date_str):
    """
    Validate date string
    Accepts formats: DD/MM/YYYY, DD-MM-YYYY, YYYY-MM-DD
    """
    if not date_str:
        return False, "Date is empty"
    
    formats = [
        '%d/%m/%Y',
        '%d-%m-%Y',
        '%Y-%m-%d',
        '%d %b %Y',
        '%d %B %Y',
    ]
    
    for fmt in formats:
        try:
            parsed_date = datetime.strptime(date_str, fmt)
            
            # Check if date is reasonable (not in future, not too old)
            today = datetime.now()
            min_date = datetime(1900, 1, 1)
            
            if parsed_date > today:
                return False, "Date cannot be in the future"
            
            if parsed_date < min_date:
                return False, "Date is too old"
            
            return True, None
        except ValueError:
            continue
    
    return False, "Invalid date format"


def validate_phone(phone):
    """Validate Indian phone number"""
    # Remove non-digits
    cleaned = re.sub(r'\D', '', str(phone))
    
    # Remove country code if present
    if cleaned.startswith('91') and len(cleaned) == 12:
        cleaned = cleaned[2:]
    
    if len(cleaned) != 10:
        return False, "Phone number must be 10 digits"
    
    # Must start with 6, 7, 8, or 9
    if cleaned[0] not in ['6', '7', '8', '9']:
        return False, "Invalid phone number format"
    
    return True, None


def validate_amount(amount):
    """Validate currency amount"""
    try:
        if isinstance(amount, str):
            # Remove currency symbols and commas
            amount = re.sub(r'[₹,Rs.\s]', '', amount)
        
        value = float(amount)
        
        if value < 0:
            return False, "Amount cannot be negative"
        
        return True, None
    except (ValueError, TypeError):
        return False, "Invalid amount format"


def validate_name(name):
    """Validate name field"""
    if not name or len(str(name).strip()) < 2:
        return False, "Name is too short"
    
    # Check for invalid characters
    if re.search(r'\d', name):
        return False, "Name should not contain numbers"
    
    return True, None


def validate_email(email):
    """Validate email address"""
    if not email:
        return False, "Email is empty"
    
    # Basic email validation
    email_pattern = re.compile(r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}$')
    if not email_pattern.match(email):
        return False, "Invalid email format"
    
    return True, None


def calculate_field_confidence(field_value, field_type, base_confidence):
    """
    Calculate adjusted confidence based on validation
    """
    validation_functions = {
        'aadhaar_number': validate_aadhaar,
        'pan_number': validate_pan,
        'dob': validate_date,
        'date': validate_date,
        'bill_date': validate_date,
        'issue_date': validate_date,
        'phone': validate_phone,
        'email': validate_email,
        'total_amount': validate_amount,
        'name': validate_name,
        'patient_name': validate_name,
        'recipient_name': validate_name,
        'father_name': validate_name,
    }
    
    # Get validation function
    validator = validation_functions.get(field_type)
    
    if validator:
        is_valid, error = validator(field_value)
        if is_valid:
            # Boost confidence for valid data
            return min(base_confidence + 0.05, 1.0)
        else:
            # Reduce confidence for invalid data
            return max(base_confidence - 0.2, 0.0)
    
    return base_confidence


def needs_human_review(confidence, threshold=0.70):
    """Determine if a field needs human review"""
    return confidence < threshold


def validate_extracted_fields(fields, document_type):
    """
    Validate all extracted fields for a document type
    Returns validated fields with adjusted confidence scores
    """
    validated = {}
    
    for field_name, field_data in fields.items():
        value = field_data.get('value')
        confidence = field_data.get('confidence', 0.5)
        method = field_data.get('method', 'unknown')
        
        # Calculate adjusted confidence
        adjusted_confidence = calculate_field_confidence(value, field_name, confidence)
        
        validated[field_name] = {
            'value': value,
            'confidence': adjusted_confidence,
            'method': method,
            'needs_review': needs_human_review(adjusted_confidence)
        }
    
    return validated
