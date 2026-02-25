"""
Named Entity Recognition Service
Uses spaCy for intelligent entity extraction
"""
import re

# Try to import spaCy
try:
    import spacy
    SPACY_AVAILABLE = True
except ImportError:
    SPACY_AVAILABLE = False

# Global NLP model
_nlp = None


def get_nlp():
    """Load or get spaCy model"""
    global _nlp
    
    if not SPACY_AVAILABLE:
        return None
    
    if _nlp is None:
        try:
            _nlp = spacy.load('en_core_web_sm')
        except OSError:
            # Model not installed
            print("Warning: spaCy model 'en_core_web_sm' not found. NER features will be limited.")
            return None
    
    return _nlp


def extract_entities(text):
    """
    Extract named entities from text using spaCy
    Returns: dict of entity_type -> list of entities
    """
    nlp = get_nlp()
    
    if nlp is None:
        return {}
    
    doc = nlp(text)
    
    entities = {
        'PERSON': [],
        'DATE': [],
        'ORG': [],
        'MONEY': [],
        'GPE': [],  # Geopolitical entities (locations)
        'CARDINAL': [],  # Numbers
    }
    
    for ent in doc.ents:
        if ent.label_ in entities:
            entities[ent.label_].append({
                'text': ent.text,
                'start': ent.start_char,
                'end': ent.end_char
            })
    
    return entities


def extract_names(text):
    """Extract person names from text"""
    entities = extract_entities(text)
    
    names = []
    for person in entities.get('PERSON', []):
        name = person['text'].strip()
        # Filter out single characters or numbers
        if len(name) > 2 and not any(c.isdigit() for c in name):
            names.append(name)
    
    return names


def extract_dates_ner(text):
    """Extract dates using NER"""
    entities = extract_entities(text)
    
    dates = []
    for date_ent in entities.get('DATE', []):
        dates.append(date_ent['text'])
    
    return dates


def extract_organizations(text):
    """Extract organization names"""
    entities = extract_entities(text)
    
    orgs = []
    for org in entities.get('ORG', []):
        orgs.append(org['text'])
    
    return orgs


def extract_locations(text):
    """Extract location/address components"""
    entities = extract_entities(text)
    
    locations = []
    for loc in entities.get('GPE', []):
        locations.append(loc['text'])
    
    return locations


def extract_money(text):
    """Extract money/currency values"""
    entities = extract_entities(text)
    
    amounts = []
    for money in entities.get('MONEY', []):
        amounts.append(money['text'])
    
    return amounts


def enhance_extraction_with_ner(text, regex_fields, document_type):
    """
    Enhance regex extraction with NER results
    Combines both methods for better accuracy
    """
    if not SPACY_AVAILABLE:
        return regex_fields
    
    entities = extract_entities(text)
    enhanced_fields = dict(regex_fields)
    
    # Enhance name extraction
    if 'name' not in enhanced_fields or not enhanced_fields.get('name', {}).get('value'):
        names = extract_names(text)
        if names:
            # Use the first significant name found
            for name in names:
                if len(name.split()) >= 2:  # At least first and last name
                    enhanced_fields['name'] = {
                        'value': name.title(),
                        'confidence': 0.75,
                        'method': 'ner'
                    }
                    break
    
    # Enhance date extraction
    date_fields = ['dob', 'date', 'bill_date', 'issue_date']
    for field in date_fields:
        if field not in enhanced_fields or not enhanced_fields.get(field, {}).get('value'):
            ner_dates = extract_dates_ner(text)
            if ner_dates:
                enhanced_fields[field] = {
                    'value': ner_dates[0],
                    'confidence': 0.70,
                    'method': 'ner'
                }
                break
    
    # Enhance organization extraction for medical bills and certificates
    if document_type in ['medical_bill', 'certificate']:
        org_field = 'hospital_name' if document_type == 'medical_bill' else 'issuing_authority'
        if org_field not in enhanced_fields or not enhanced_fields.get(org_field, {}).get('value'):
            orgs = extract_organizations(text)
            if orgs:
                enhanced_fields[org_field] = {
                    'value': orgs[0],
                    'confidence': 0.70,
                    'method': 'ner'
                }
    
    # Enhance location/address
    if 'address' not in enhanced_fields or not enhanced_fields.get('address', {}).get('value'):
        locations = extract_locations(text)
        if locations:
            # Combine multiple location entities
            address = ', '.join(locations[:3])
            if len(address) > 10:
                enhanced_fields['address'] = {
                    'value': address,
                    'confidence': 0.65,
                    'method': 'ner'
                }
    
    # Enhance amount extraction for medical bills
    if document_type == 'medical_bill':
        if 'total_amount' not in enhanced_fields or not enhanced_fields.get('total_amount', {}).get('value'):
            amounts = extract_money(text)
            if amounts:
                enhanced_fields['total_amount'] = {
                    'value': amounts[-1],  # Usually total is at the end
                    'confidence': 0.70,
                    'method': 'ner'
                }
    
    return enhanced_fields


def get_ner_status():
    """Check NER availability"""
    if not SPACY_AVAILABLE:
        return {
            'available': False,
            'reason': 'spaCy not installed'
        }
    
    nlp = get_nlp()
    if nlp is None:
        return {
            'available': False,
            'reason': 'spaCy model not loaded'
        }
    
    return {
        'available': True,
        'model': 'en_core_web_sm'
    }
