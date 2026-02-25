"""
Validation Service
Handles confidence scoring and field validation
"""
import config
from utils.validators import (
    validate_aadhaar, validate_pan, validate_date,
    validate_phone, validate_amount, validate_name, validate_email,
    calculate_field_confidence, needs_human_review
)


def validate_document_fields(fields, document_type):
    """
    Validate all extracted fields for a document
    Returns: validated fields with adjusted scores and flags
    """
    validated = {}
    
    for field_name, field_data in fields.items():
        value = field_data.get('value')
        base_confidence = field_data.get('confidence', 0.5)
        method = field_data.get('method', 'unknown')
        
        # Validate based on field type
        is_valid, error = validate_field(field_name, value)
        
        # Adjust confidence based on validation
        if is_valid:
            adjusted_confidence = min(base_confidence + 0.05, 1.0)
        else:
            adjusted_confidence = max(base_confidence - 0.15, 0.0)
        
        # Determine if review is needed
        review_needed = (
            adjusted_confidence < config.CONFIDENCE_MEDIUM or
            not is_valid
        )
        
        validated[field_name] = {
            'value': value,
            'confidence': round(adjusted_confidence, 2),
            'method': method,
            'is_valid': is_valid,
            'validation_error': error,
            'needs_review': review_needed
        }
    
    return validated


def validate_field(field_name, value):
    """
    Validate a specific field based on its type
    Returns: (is_valid, error_message)
    """
    if not value:
        return False, "Value is empty"
    
    validators = {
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
    
    validator = validators.get(field_name)
    
    if validator:
        return validator(value)
    
    # Default validation - just check if non-empty
    return True, None


def calculate_document_confidence(fields):
    """
    Calculate overall document extraction confidence
    """
    if not fields:
        return 0.0
    
    # Get confidences
    confidences = [f.get('confidence', 0) for f in fields.values()]
    
    if not confidences:
        return 0.0
    
    # Calculate weighted average
    # Key fields get higher weight
    key_fields = {
        'aadhaar_number': 3,
        'pan_number': 3,
        'name': 2,
        'patient_name': 2,
        'total_amount': 2,
        'dob': 1.5
    }
    
    total_weight = 0
    weighted_sum = 0
    
    for field_name, field_data in fields.items():
        weight = key_fields.get(field_name, 1)
        confidence = field_data.get('confidence', 0)
        weighted_sum += confidence * weight
        total_weight += weight
    
    overall = weighted_sum / total_weight if total_weight > 0 else 0.0
    
    return round(overall, 2)


def get_confidence_level(confidence):
    """
    Get confidence level label
    """
    if confidence >= config.CONFIDENCE_HIGH:
        return 'high'
    elif confidence >= config.CONFIDENCE_MEDIUM:
        return 'medium'
    else:
        return 'low'


def get_confidence_color(confidence):
    """
    Get color for confidence visualization
    """
    if confidence >= config.CONFIDENCE_HIGH:
        return '#38ef7d'  # Green
    elif confidence >= config.CONFIDENCE_MEDIUM:
        return '#ffc107'  # Yellow/Amber
    else:
        return '#f5576c'  # Red


def get_validation_summary(fields):
    """
    Get summary of validation results
    """
    total = len(fields)
    valid_count = sum(1 for f in fields.values() if f.get('is_valid', True))
    review_count = sum(1 for f in fields.values() if f.get('needs_review', False))
    
    high_conf = sum(1 for f in fields.values() 
                    if f.get('confidence', 0) >= config.CONFIDENCE_HIGH)
    med_conf = sum(1 for f in fields.values() 
                   if config.CONFIDENCE_MEDIUM <= f.get('confidence', 0) < config.CONFIDENCE_HIGH)
    low_conf = sum(1 for f in fields.values() 
                   if f.get('confidence', 0) < config.CONFIDENCE_MEDIUM)
    
    overall_confidence = calculate_document_confidence(fields)
    
    return {
        'total_fields': total,
        'valid_fields': valid_count,
        'invalid_fields': total - valid_count,
        'needs_review': review_count,
        'high_confidence_count': high_conf,
        'medium_confidence_count': med_conf,
        'low_confidence_count': low_conf,
        'overall_confidence': overall_confidence,
        'confidence_level': get_confidence_level(overall_confidence),
        'confidence_color': get_confidence_color(overall_confidence)
    }


def cross_validate_fields(ocr_fields, qr_fields):
    """
    Cross-validate OCR extracted fields with QR code data
    Returns: match results and adjusted fields
    """
    if not qr_fields:
        return ocr_fields, {'match': None, 'details': 'No QR data available'}
    
    matches = {}
    mismatches = {}
    
    # Fields to compare
    comparable_fields = ['name', 'dob', 'gender']
    
    for field in comparable_fields:
        ocr_value = ocr_fields.get(field, {}).get('value', '').lower().strip()
        qr_value = qr_fields.get(field, '').lower().strip() if qr_fields.get(field) else ''
        
        if ocr_value and qr_value:
            if ocr_value == qr_value:
                matches[field] = True
                # Boost confidence for matching fields
                if field in ocr_fields:
                    ocr_fields[field]['confidence'] = min(
                        ocr_fields[field].get('confidence', 0) + 0.1, 1.0
                    )
            else:
                mismatches[field] = {
                    'ocr': ocr_value,
                    'qr': qr_value
                }
                # Reduce confidence for mismatching fields
                if field in ocr_fields:
                    ocr_fields[field]['confidence'] = max(
                        ocr_fields[field].get('confidence', 0) - 0.2, 0.0
                    )
                    ocr_fields[field]['needs_review'] = True
    
    total_compared = len(matches) + len(mismatches)
    match_percentage = len(matches) / total_compared if total_compared > 0 else 1.0
    
    return ocr_fields, {
        'match': match_percentage >= 0.8,
        'match_percentage': round(match_percentage * 100, 1),
        'matches': list(matches.keys()),
        'mismatches': mismatches,
        'details': f"{len(matches)}/{total_compared} fields match QR data"
    }
