"""
Field Extraction Service
Combines regex patterns and NER for comprehensive field extraction
"""
from utils.regex_patterns import (
    extract_aadhaar_fields,
    extract_pan_fields,
    extract_certificate_fields,
    extract_resume_fields,
    extract_passport_fields,
    extract_driving_license_fields,
    extract_voter_id_fields,
    extract_admit_card_fields,
    extract_experience_letter_fields,
    extract_marksheet_fields
)
from services.ner_service import enhance_extraction_with_ner
from utils.validators import validate_extracted_fields
import config


def extract_fields(text, document_type):
    """
    Main extraction function
    Combines regex and NER extraction methods
    Returns: dict of extracted fields with confidence scores
    """
    # Get regex-based extraction based on document type
    extraction_functions = {
        'aadhaar': extract_aadhaar_fields,
        'pan': extract_pan_fields,
        'passport': extract_passport_fields,
        'driving_license': extract_driving_license_fields,
        'voter_id': extract_voter_id_fields,
        'certificate': extract_certificate_fields,
        'resume': extract_resume_fields,
        'admit_card': extract_admit_card_fields,
        'experience_letter': extract_experience_letter_fields,
        'marksheet': extract_marksheet_fields
    }
    
    extractor = extraction_functions.get(document_type, extract_generic_fields)
    regex_fields = extractor(text)
    
    # Enhance with NER
    enhanced_fields = enhance_extraction_with_ner(text, regex_fields, document_type)
    
    # Merge results (prefer higher confidence)
    merged_fields = merge_extraction_results(regex_fields, enhanced_fields)
    
    # Validate and adjust confidence
    validated_fields = validate_extracted_fields(merged_fields, document_type)
    
    return validated_fields


def extract_generic_fields(text):
    """
    Generic field extraction for unknown document types
    """
    fields = {}
    
    # Try to extract common fields
    from utils.regex_patterns import (
        extract_name, extract_dob, extract_phone,
        extract_dates, extract_amounts
    )
    
    name, conf = extract_name(text)
    if name:
        fields['name'] = {'value': name, 'confidence': conf, 'method': 'regex'}
    
    dob, conf = extract_dob(text)
    if dob:
        fields['date'] = {'value': dob, 'confidence': conf, 'method': 'regex'}
    
    phone, conf = extract_phone(text)
    if phone:
        fields['phone'] = {'value': phone, 'confidence': conf, 'method': 'regex'}
    
    amounts = extract_amounts(text)
    if amounts:
        fields['amount'] = {'value': str(max(amounts)), 'confidence': 0.70, 'method': 'regex'}
    
    return fields


def merge_extraction_results(regex_results, ner_results):
    """
    Merge regex and NER extraction results
    Prefers higher confidence values
    """
    merged = {}
    
    # Get all field names
    all_fields = set(regex_results.keys()) | set(ner_results.keys())
    
    for field in all_fields:
        regex_data = regex_results.get(field, {})
        ner_data = ner_results.get(field, {})
        
        regex_conf = regex_data.get('confidence', 0)
        ner_conf = ner_data.get('confidence', 0)
        
        # Choose higher confidence result
        if regex_conf >= ner_conf and regex_data.get('value'):
            merged[field] = {
                'value': regex_data['value'],
                'confidence': regex_conf,
                'method': 'regex'
            }
        elif ner_data.get('value'):
            merged[field] = {
                'value': ner_data['value'],
                'confidence': ner_conf,
                'method': 'ner'
            }
        elif regex_data.get('value'):
            merged[field] = regex_data
    
    return merged


def calculate_overall_confidence(fields):
    """
    Calculate overall extraction confidence
    """
    if not fields:
        return 0.0
    
    confidences = [f.get('confidence', 0) for f in fields.values()]
    
    if not confidences:
        return 0.0
    
    # Weighted average (give more weight to key fields)
    key_fields = ['name', 'aadhaar_number', 'pan_number', 'total_amount']
    total_weight = 0
    weighted_sum = 0
    
    for field_name, field_data in fields.items():
        weight = 2 if field_name in key_fields else 1
        confidence = field_data.get('confidence', 0)
        weighted_sum += confidence * weight
        total_weight += weight
    
    return weighted_sum / total_weight if total_weight > 0 else 0.0


def get_extraction_summary(fields):
    """
    Get summary of extraction results
    """
    total_fields = len(fields)
    high_confidence = sum(1 for f in fields.values() if f.get('confidence', 0) >= config.CONFIDENCE_HIGH)
    medium_confidence = sum(1 for f in fields.values() if config.CONFIDENCE_MEDIUM <= f.get('confidence', 0) < config.CONFIDENCE_HIGH)
    low_confidence = sum(1 for f in fields.values() if f.get('confidence', 0) < config.CONFIDENCE_MEDIUM)
    needs_review = sum(1 for f in fields.values() if f.get('needs_review', False))
    
    return {
        'total_fields': total_fields,
        'high_confidence': high_confidence,
        'medium_confidence': medium_confidence,
        'low_confidence': low_confidence,
        'needs_review': needs_review,
        'overall_confidence': calculate_overall_confidence(fields)
    }


def format_fields_for_response(fields, document_type):
    """
    Format extracted fields for API response
    """
    formatted = []
    
    # Define field display names
    display_names = {
        'name': 'Name',
        'aadhaar_number': 'Aadhaar Number',
        'pan_number': 'PAN Number',
        'dob': 'Date of Birth',
        'gender': 'Gender',
        'address': 'Address',
        'father_name': "Father's Name",
        'phone': 'Phone Number',
        'email': 'Email',
        'patient_name': 'Patient Name',
        'hospital_name': 'Hospital Name',
        'bill_number': 'Bill Number',
        'bill_date': 'Bill Date',
        'total_amount': 'Total Amount',
        'recipient_name': 'Recipient Name',
        'certificate_type': 'Certificate Type',
        'issue_date': 'Issue Date',
        'issuing_authority': 'Issuing Authority',
        'education': 'Education',
        'experience': 'Experience',
        'skills': 'Skills'
    }
    
    for field_name, field_data in fields.items():
        formatted.append({
            'field_name': field_name,
            'display_name': display_names.get(field_name, field_name.replace('_', ' ').title()),
            'value': field_data.get('value'),
            'confidence': field_data.get('confidence', 0),
            'method': field_data.get('method', 'unknown'),
            'needs_review': field_data.get('needs_review', False)
        })
    
    # Sort by importance
    importance_order = ['name', 'aadhaar_number', 'pan_number', 'patient_name', 
                        'recipient_name', 'dob', 'father_name', 'gender',
                        'total_amount', 'bill_number', 'address']
    
    def sort_key(item):
        try:
            return importance_order.index(item['field_name'])
        except ValueError:
            return len(importance_order)
    
    formatted.sort(key=sort_key)
    
    return formatted
