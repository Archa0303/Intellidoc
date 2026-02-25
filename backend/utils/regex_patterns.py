"""
Regex Patterns for Document Field Extraction
Contains patterns for Aadhaar, PAN, dates, amounts, and other common fields
"""
import re

# =============================================================================
# AADHAAR CARD PATTERNS
# =============================================================================

# Aadhaar Number: 12 digits, can have spaces or hyphens
AADHAAR_PATTERNS = [
    r'\b\d{4}\s\d{4}\s\d{4}\b',          # 1234 5678 9012
    r'\b\d{4}-\d{4}-\d{4}\b',             # 1234-5678-9012
    r'\b\d{12}\b',                         # 123456789012
    r'(?:Aadhaar|UID|UIDAI)[:\s]*(\d{4}\s?\d{4}\s?\d{4})',  # With label
]

AADHAAR_COMPILED = [re.compile(p, re.IGNORECASE) for p in AADHAAR_PATTERNS]


def extract_aadhaar(text):
    """Extract Aadhaar number from text"""
    for pattern in AADHAAR_COMPILED:
        matches = pattern.findall(text)
        for match in matches:
            # Clean and validate
            number = re.sub(r'[\s-]', '', match if isinstance(match, str) else match)
            if len(number) == 12 and number.isdigit():
                # Aadhaar doesn't start with 0 or 1
                if number[0] not in ['0', '1']:
                    # Format with spaces
                    formatted = f"{number[:4]} {number[4:8]} {number[8:]}"
                    return formatted, 0.95
    return None, 0.0


# =============================================================================
# PAN CARD PATTERNS
# =============================================================================

# PAN Format: AAAAA9999A (5 letters + 4 digits + 1 letter)
# 4th character indicates holder type: P=Individual, C=Company, etc.
PAN_PATTERNS = [
    r'\b[A-Z]{5}\d{4}[A-Z]\b',                                    # Basic pattern
    r'(?:PAN|Permanent Account Number)[:\s]*([A-Z]{5}\d{4}[A-Z])', # With label
]

PAN_COMPILED = [re.compile(p, re.IGNORECASE) for p in PAN_PATTERNS]

# Valid PAN holder types
VALID_PAN_TYPES = ['P', 'C', 'H', 'F', 'A', 'T', 'B', 'L', 'J', 'G']


def extract_pan(text):
    """Extract PAN number from text"""
    # Convert to uppercase for matching
    text_upper = text.upper()
    
    for pattern in PAN_COMPILED:
        matches = pattern.findall(text_upper)
        for match in matches:
            pan = match.upper() if isinstance(match, str) else match
            if len(pan) == 10:
                # Validate 4th character
                if pan[3] in VALID_PAN_TYPES:
                    return pan, 0.95
    return None, 0.0


# =============================================================================
# DATE PATTERNS
# =============================================================================

DATE_PATTERNS = [
    r'\b(\d{2})[/-](\d{2})[/-](\d{4})\b',                    # DD/MM/YYYY or DD-MM-YYYY
    r'\b(\d{4})[/-](\d{2})[/-](\d{2})\b',                    # YYYY-MM-DD
    r'\b(\d{2})\s+(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+(\d{4})\b',  # DD Mon YYYY
    r'\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+(\d{2}),?\s+(\d{4})\b', # Mon DD, YYYY
    r'(?:DOB|Date of Birth|D\.O\.B)[:\s]*(\d{2}[/-]\d{2}[/-]\d{4})',  # With label
]

DATE_COMPILED = [re.compile(p, re.IGNORECASE) for p in DATE_PATTERNS]


def extract_dates(text):
    """Extract all dates from text"""
    dates = []
    for pattern in DATE_COMPILED:
        matches = pattern.findall(text)
        for match in matches:
            if isinstance(match, tuple):
                date_str = '/'.join(match) if len(match) > 1 else match[0]
            else:
                date_str = match
            dates.append(date_str)
    return dates


def extract_dob(text):
    """Extract Date of Birth specifically"""
    # Look for DOB label first
    dob_pattern = re.compile(r'(?:DOB|Date of Birth|D\.O\.B|Birth)[:\s]*(\d{2}[/-]\d{2}[/-]\d{4})', re.IGNORECASE)
    match = dob_pattern.search(text)
    if match:
        return match.group(1), 0.90
    
    # Fallback to first date found
    dates = extract_dates(text)
    if dates:
        return dates[0], 0.70
    return None, 0.0


# =============================================================================
# AMOUNT/CURRENCY PATTERNS (Indian Format)
# =============================================================================

AMOUNT_PATTERNS = [
    r'₹\s?([\d,]+\.?\d*)',                    # ₹1,234.56
    r'Rs\.?\s?([\d,]+\.?\d*)',                 # Rs. 1234.56 or Rs 1234
    r'INR\s?([\d,]+\.?\d*)',                   # INR 1234.56
    r'([\d,]+\.?\d*)\s?(?:INR|Rs\.?)',         # 1234.56 INR
    r'(?:Total|Amount|Grand Total)[:\s]*(?:₹|Rs\.?|INR)?\s?([\d,]+\.?\d*)',  # With label
]

AMOUNT_COMPILED = [re.compile(p, re.IGNORECASE) for p in AMOUNT_PATTERNS]


def extract_amounts(text):
    """Extract all currency amounts from text"""
    amounts = []
    for pattern in AMOUNT_COMPILED:
        matches = pattern.findall(text)
        for match in matches:
            # Clean and parse
            amount_str = match.replace(',', '')
            try:
                amount = float(amount_str)
                amounts.append(amount)
            except ValueError:
                continue
    return amounts


def extract_total_amount(text):
    """Extract total/grand total amount"""
    total_pattern = re.compile(r'(?:Total|Grand Total|Net Amount)[:\s]*(?:₹|Rs\.?|INR)?\s?([\d,]+\.?\d*)', re.IGNORECASE)
    match = total_pattern.search(text)
    if match:
        amount_str = match.group(1).replace(',', '')
        try:
            return float(amount_str), 0.85
        except ValueError:
            pass
    
    # Fallback to largest amount
    amounts = extract_amounts(text)
    if amounts:
        return max(amounts), 0.60
    return None, 0.0


# =============================================================================
# NAME PATTERNS
# =============================================================================

NAME_PATTERNS = [
    r'(?:Name|Patient Name|Holder Name)[:\s]*([A-Za-z]+(?:\s[A-Za-z]+){1,3})',
    r'(?:S/O|D/O|W/O|C/O)[:\s]*([A-Za-z]+(?:\s[A-Za-z]+){1,3})',  # Father/relation
]

NAME_COMPILED = [re.compile(p, re.IGNORECASE) for p in NAME_PATTERNS]


def extract_name(text):
    """Extract name from text"""
    for pattern in NAME_COMPILED:
        match = pattern.search(text)
        if match:
            name = match.group(1).strip()
            # Basic validation
            if len(name) > 2 and not name.isdigit():
                return name.title(), 0.80
    return None, 0.0


def extract_father_name(text):
    """Extract father's name from text"""
    father_pattern = re.compile(r"(?:Father'?s?\s*Name|S/O|Son of)[:\s]*([A-Za-z]+(?:\s[A-Za-z]+){1,3})", re.IGNORECASE)
    match = father_pattern.search(text)
    if match:
        return match.group(1).strip().title(), 0.80
    return None, 0.0


# =============================================================================
# GENDER PATTERNS
# =============================================================================

def extract_gender(text):
    """Extract gender from text"""
    text_lower = text.lower()
    
    # Check for explicit labels
    male_pattern = re.compile(r'\b(male|m)\b', re.IGNORECASE)
    female_pattern = re.compile(r'\b(female|f)\b', re.IGNORECASE)
    
    # Check for Female first (to avoid matching 'male' in 'female')
    if re.search(r'\bfemale\b', text_lower):
        return 'Female', 0.95
    elif re.search(r'\bmale\b', text_lower):
        return 'Male', 0.95
    elif re.search(r'\bgender[:\s]*f\b', text_lower):
        return 'Female', 0.90
    elif re.search(r'\bgender[:\s]*m\b', text_lower):
        return 'Male', 0.90
    
    return None, 0.0


# =============================================================================
# ADDRESS PATTERNS
# =============================================================================

def extract_address(text):
    """Extract address from text"""
    # Look for address label
    address_pattern = re.compile(r'(?:Address|Add|Addr)[:\s]*(.+?)(?=\n\n|\bDOB\b|\bDate\b|\bGender\b|$)', re.IGNORECASE | re.DOTALL)
    match = address_pattern.search(text)
    if match:
        address = match.group(1).strip()
        # Clean up
        address = re.sub(r'\s+', ' ', address)
        if len(address) > 10:
            return address, 0.75
    return None, 0.0


# =============================================================================
# PHONE NUMBER PATTERNS
# =============================================================================

PHONE_PATTERNS = [
    r'\b[6-9]\d{9}\b',                        # 10-digit starting with 6-9
    r'\+91[\s-]?[6-9]\d{9}\b',                # +91 prefix
    r'(?:Phone|Mobile|Contact)[:\s]*(\+?91[\s-]?)?([6-9]\d{9})',  # With label
]

PHONE_COMPILED = [re.compile(p) for p in PHONE_PATTERNS]


def extract_phone(text):
    """Extract phone number from text"""
    for pattern in PHONE_COMPILED:
        match = pattern.search(text)
        if match:
            # Get the full match or group
            if match.groups():
                phone = ''.join(g for g in match.groups() if g)
            else:
                phone = match.group()
            # Clean
            phone = re.sub(r'[\s-]', '', phone)
            return phone, 0.85
    return None, 0.0


# =============================================================================
# DOCUMENT-SPECIFIC EXTRACTION
# =============================================================================

def extract_aadhaar_fields(text):
    """Extract all fields from Aadhaar card"""
    fields = {}
    
    aadhaar, conf = extract_aadhaar(text)
    if aadhaar:
        fields['aadhaar_number'] = {'value': aadhaar, 'confidence': conf, 'method': 'regex'}
    
    name, conf = extract_name(text)
    if name:
        fields['name'] = {'value': name, 'confidence': conf, 'method': 'regex'}
    
    dob, conf = extract_dob(text)
    if dob:
        fields['dob'] = {'value': dob, 'confidence': conf, 'method': 'regex'}
    
    gender, conf = extract_gender(text)
    if gender:
        fields['gender'] = {'value': gender, 'confidence': conf, 'method': 'regex'}
    
    address, conf = extract_address(text)
    if address:
        fields['address'] = {'value': address, 'confidence': conf, 'method': 'regex'}
    
    return fields


def extract_pan_fields(text):
    """Extract all fields from PAN card"""
    fields = {}
    
    pan, conf = extract_pan(text)
    if pan:
        fields['pan_number'] = {'value': pan, 'confidence': conf, 'method': 'regex'}
    
    name, conf = extract_name(text)
    if name:
        fields['name'] = {'value': name, 'confidence': conf, 'method': 'regex'}
    
    father_name, conf = extract_father_name(text)
    if father_name:
        fields['father_name'] = {'value': father_name, 'confidence': conf, 'method': 'regex'}
    
    dob, conf = extract_dob(text)
    if dob:
        fields['dob'] = {'value': dob, 'confidence': conf, 'method': 'regex'}
    
    return fields


def extract_certificate_fields(text):
    """Extract fields from certificates (degree, diploma, marksheet, etc.)"""
    fields = {}
    
    name, conf = extract_name(text)
    if name:
        fields['recipient_name'] = {'value': name, 'confidence': conf, 'method': 'regex'}
    
    # Father's name
    father_name, conf = extract_father_name(text)
    if father_name:
        fields['father_name'] = {'value': father_name, 'confidence': conf, 'method': 'regex'}
    
    dates = extract_dates(text)
    if dates:
        fields['issue_date'] = {'value': dates[-1], 'confidence': 0.70, 'method': 'regex'}
    
    # Certificate type
    cert_types = ['degree', 'diploma', 'certificate', 'award', 'achievement', 'marksheet', 'transcript']
    text_lower = text.lower()
    for cert_type in cert_types:
        if cert_type in text_lower:
            fields['certificate_type'] = {'value': cert_type.title(), 'confidence': 0.75, 'method': 'regex'}
            break
    
    # Roll Number / Registration Number
    roll_patterns = [
        r'(?:Roll\s*No|Roll\s*Number|Reg\s*No|Registration\s*No|Student\s*ID|Enrollment\s*No)[.:\s]*([A-Z0-9/-]+)',
        r'(?:Roll|Reg)[.:\s]*#?\s*([A-Z0-9/-]+)',
    ]
    for pattern in roll_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            fields['roll_number'] = {'value': match.group(1).strip(), 'confidence': 0.90, 'method': 'regex'}
            break
    
    # Percentage - Multiple patterns
    percentage_patterns = [
        r'(?:Percentage|Percent|%age)[.:\s]*(\d+\.?\d*)\s*%?',
        r'(\d+\.?\d*)\s*%\s*(?:marks?|percentage)?',
        r'(?:secured|obtained|scored)[:\s]*(\d+\.?\d*)\s*%',
        r'(?:Total|Overall)\s*(?:Percentage|%)[.:\s]*(\d+\.?\d*)',
    ]
    for pattern in percentage_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            percent_val = match.group(1)
            fields['percentage'] = {'value': f"{percent_val}%", 'confidence': 0.88, 'method': 'regex'}
            break
    
    # CGPA / GPA / SGPA
    cgpa_patterns = [
        r'(?:CGPA|GPA|SGPA|CPI)[.:\s]*(\d+\.?\d*)\s*(?:/\s*(\d+\.?\d*))?',
        r'(?:Grade\s*Point\s*Average)[.:\s]*(\d+\.?\d*)',
    ]
    for pattern in cgpa_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            cgpa_val = match.group(1)
            max_val = match.group(2) if match.lastindex >= 2 and match.group(2) else "10"
            fields['cgpa'] = {'value': f"{cgpa_val}/{max_val}", 'confidence': 0.90, 'method': 'regex'}
            break
    
    # Marks Obtained / Total Marks
    marks_patterns = [
        r'(?:Marks\s*Obtained|Total\s*Marks|Marks)[.:\s]*(\d+)\s*(?:/|out\s*of)\s*(\d+)',
        r'(\d+)\s*(?:/|out\s*of)\s*(\d+)\s*(?:marks?)?',
        r'(?:secured|obtained|scored)[:\s]*(\d+)\s*(?:marks?|out)',
        r'(?:Total)[.:\s]*(\d+)\s*marks?',
    ]
    for pattern in marks_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            obtained = match.group(1)
            total = match.group(2) if match.lastindex >= 2 and match.group(2) else None
            if total:
                fields['marks_obtained'] = {'value': f"{obtained}/{total}", 'confidence': 0.88, 'method': 'regex'}
            else:
                fields['marks_obtained'] = {'value': obtained, 'confidence': 0.75, 'method': 'regex'}
            break
    
    # Grade (A+, A, B+, B, C, etc. or First Class, Distinction)
    grade_patterns = [
        r'(?:Grade|Division|Class)[.:\s]*([A-F][+-]?|First\s*Class|Second\s*Class|Third\s*Class|Distinction|Pass)',
        r'(?:awarded|obtained|secured)\s+(?:Grade|Division)[.:\s]*([A-F][+-]?)',
        r'\b(First\s*Class|Second\s*Class|Third\s*Class|Distinction|Pass\s*Class)\b',
    ]
    for pattern in grade_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            grade_val = match.group(1).strip().title()
            fields['grade'] = {'value': grade_val, 'confidence': 0.85, 'method': 'regex'}
            break
    
    # Result - Pass/Fail
    if re.search(r'\b(pass(ed)?|successful(ly)?|qualify|qualified)\b', text, re.IGNORECASE):
        fields['result'] = {'value': 'PASSED', 'confidence': 0.90, 'method': 'regex'}
    elif re.search(r'\b(fail(ed)?|unsuccessful|not\s*qualify)\b', text, re.IGNORECASE):
        fields['result'] = {'value': 'FAILED', 'confidence': 0.90, 'method': 'regex'}
    
    # Institution / University / College
    inst_patterns = [
        r'([\w\s]+(?:University|College|Institute|School|Board|Academy)[\w\s]*)',
        r'(?:awarded\s*by|issued\s*by|from)[.:\s]*([\w\s]+)',
    ]
    for pattern in inst_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            inst_name = match.group(1).strip()
            if len(inst_name) > 5 and len(inst_name) < 150:
                fields['institution'] = {'value': inst_name.title(), 'confidence': 0.78, 'method': 'regex'}
                break
    
    # Course / Degree Name
    course_patterns = [
        r'(?:Course|Program|Degree|Branch|Specialization)[.:\s]*([\w\s.-]+)',
        r'\b(B\.?Tech|M\.?Tech|B\.?E|M\.?E|B\.?Sc|M\.?Sc|B\.?A|M\.?A|B\.?Com|M\.?Com|MBA|MCA|BCA|PhD|Diploma)[\s.]*([\w\s]+)?',
    ]
    for pattern in course_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            course = ' '.join([g for g in match.groups() if g]).strip()
            if len(course) > 2:
                fields['course'] = {'value': course.title(), 'confidence': 0.80, 'method': 'regex'}
                break
    
    # Year of Passing
    year_patterns = [
        r'(?:Year\s*of\s*Passing|Passing\s*Year|Batch|Session)[.:\s]*(\d{4})',
        r'\b(20\d{2}|19\d{2})\s*(?:batch|session|passing)?\b',
    ]
    for pattern in year_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            fields['year_of_passing'] = {'value': match.group(1), 'confidence': 0.82, 'method': 'regex'}
            break
    
    # Extract individual subject marks if present
    subject_marks = extract_subject_marks(text)
    if subject_marks:
        fields['subject_marks'] = {'value': subject_marks, 'confidence': 0.75, 'method': 'regex'}
    
    return fields


def extract_subject_marks(text):
    """Extract subject-wise marks from certificates/marksheets"""
    subjects = []
    
    # Pattern for "Subject: Marks" or "Subject - Marks" or tabular format
    subject_patterns = [
        r'([A-Za-z\s&]+?)[\s.:]+(\d{1,3})\s*(?:/\s*(\d{1,3}))?(?:\s*marks?)?',
    ]
    
    # Common subject keywords
    subject_keywords = [
        'mathematics', 'math', 'physics', 'chemistry', 'biology', 'english', 'hindi',
        'science', 'social', 'computer', 'economics', 'accounts', 'business',
        'history', 'geography', 'civics', 'sanskrit', 'programming', 'engineering',
        'mechanical', 'electrical', 'electronics', 'civil', 'data', 'algorithm'
    ]
    
    lines = text.split('\n')
    for line in lines:
        line = line.strip()
        if not line:
            continue
            
        # Check if line contains a subject keyword
        line_lower = line.lower()
        has_subject = any(kw in line_lower for kw in subject_keywords)
        
        if has_subject:
            # Try to extract marks
            marks_match = re.search(r'(\d{1,3})\s*(?:/\s*(\d{1,3}))?', line)
            if marks_match:
                marks = marks_match.group(1)
                total = marks_match.group(2) if marks_match.group(2) else None
                
                # Get subject name (text before marks)
                subject_name = line[:marks_match.start()].strip()
                subject_name = re.sub(r'[:\-.\|]+$', '', subject_name).strip()
                
                if len(subject_name) > 2:
                    if total:
                        subjects.append(f"{subject_name}: {marks}/{total}")
                    else:
                        subjects.append(f"{subject_name}: {marks}")
    
    return '; '.join(subjects) if subjects else None


# =============================================================================
# PASSPORT PATTERNS
# =============================================================================

PASSPORT_PATTERNS = [
    r'\b[A-Z][0-9]{7}\b',                           # Indian passport: A1234567
    r'(?:Passport No|Passport Number)[:\s]*([A-Z][0-9]{7})',
]

PASSPORT_COMPILED = [re.compile(p, re.IGNORECASE) for p in PASSPORT_PATTERNS]


def extract_passport_number(text):
    """Extract passport number from text"""
    text_upper = text.upper()
    for pattern in PASSPORT_COMPILED:
        matches = pattern.findall(text_upper)
        for match in matches:
            passport = match.upper() if isinstance(match, str) else match
            if len(passport) == 8 and passport[0].isalpha() and passport[1:].isdigit():
                return passport, 0.90
    return None, 0.0


def extract_passport_fields(text):
    """Extract all fields from Passport"""
    fields = {}
    
    passport, conf = extract_passport_number(text)
    if passport:
        fields['passport_number'] = {'value': passport, 'confidence': conf, 'method': 'regex'}
    
    name, conf = extract_name(text)
    if name:
        fields['name'] = {'value': name, 'confidence': conf, 'method': 'regex'}
    
    dob, conf = extract_dob(text)
    if dob:
        fields['dob'] = {'value': dob, 'confidence': conf, 'method': 'regex'}
    
    gender, conf = extract_gender(text)
    if gender:
        fields['gender'] = {'value': gender, 'confidence': conf, 'method': 'regex'}
    
    # Place of birth
    pob_pattern = re.compile(r'(?:Place of Birth|POB|Birth Place)[:\s]*([A-Za-z\s]+)', re.IGNORECASE)
    match = pob_pattern.search(text)
    if match:
        fields['place_of_birth'] = {'value': match.group(1).strip().title(), 'confidence': 0.80, 'method': 'regex'}
    
    # Nationality
    if 'indian' in text.lower() or 'india' in text.lower():
        fields['nationality'] = {'value': 'Indian', 'confidence': 0.85, 'method': 'regex'}
    
    return fields


# =============================================================================
# DRIVING LICENSE PATTERNS
# =============================================================================

DL_PATTERNS = [
    r'\b[A-Z]{2}[0-9]{2}\s?[0-9]{11}\b',           # KA01 20190001234
    r'\b[A-Z]{2}-[0-9]{2}-[0-9]{4}-[0-9]{7}\b',    # KA-01-2019-0001234
    r'(?:DL No|License No|Licence No)[:\s]*([A-Z0-9\s-]+)',
]

DL_COMPILED = [re.compile(p, re.IGNORECASE) for p in DL_PATTERNS]


def extract_dl_number(text):
    """Extract driving license number from text"""
    text_upper = text.upper()
    for pattern in DL_COMPILED:
        matches = pattern.findall(text_upper)
        for match in matches:
            dl = re.sub(r'[\s-]', '', match.upper() if isinstance(match, str) else match)
            if len(dl) >= 13 and len(dl) <= 16:
                return match.strip(), 0.85
    return None, 0.0


def extract_driving_license_fields(text):
    """Extract all fields from Driving License"""
    fields = {}
    
    dl, conf = extract_dl_number(text)
    if dl:
        fields['dl_number'] = {'value': dl, 'confidence': conf, 'method': 'regex'}
    
    name, conf = extract_name(text)
    if name:
        fields['name'] = {'value': name, 'confidence': conf, 'method': 'regex'}
    
    dob, conf = extract_dob(text)
    if dob:
        fields['dob'] = {'value': dob, 'confidence': conf, 'method': 'regex'}
    
    father_name, conf = extract_father_name(text)
    if father_name:
        fields['father_name'] = {'value': father_name, 'confidence': conf, 'method': 'regex'}
    
    address, conf = extract_address(text)
    if address:
        fields['address'] = {'value': address, 'confidence': conf, 'method': 'regex'}
    
    # Vehicle class
    class_pattern = re.compile(r'(?:Class|COV|Category)[:\s]*([A-Z,\s]+)', re.IGNORECASE)
    match = class_pattern.search(text)
    if match:
        fields['vehicle_class'] = {'value': match.group(1).strip().upper(), 'confidence': 0.75, 'method': 'regex'}
    
    return fields


# =============================================================================
# VOTER ID PATTERNS
# =============================================================================

VOTER_PATTERNS = [
    r'\b[A-Z]{3}[0-9]{7}\b',                       # ABC1234567
    r'(?:EPIC No|Voter ID|Electoral)[:\s]*([A-Z]{3}[0-9]{7})',
]

VOTER_COMPILED = [re.compile(p, re.IGNORECASE) for p in VOTER_PATTERNS]


def extract_voter_id(text):
    """Extract voter ID from text"""
    text_upper = text.upper()
    for pattern in VOTER_COMPILED:
        matches = pattern.findall(text_upper)
        for match in matches:
            voter_id = match.upper() if isinstance(match, str) else match
            if len(voter_id) == 10 and voter_id[:3].isalpha() and voter_id[3:].isdigit():
                return voter_id, 0.90
    return None, 0.0


def extract_voter_id_fields(text):
    """Extract all fields from Voter ID"""
    fields = {}
    
    voter_id, conf = extract_voter_id(text)
    if voter_id:
        fields['voter_id'] = {'value': voter_id, 'confidence': conf, 'method': 'regex'}
    
    name, conf = extract_name(text)
    if name:
        fields['name'] = {'value': name, 'confidence': conf, 'method': 'regex'}
    
    dob, conf = extract_dob(text)
    if dob:
        fields['dob'] = {'value': dob, 'confidence': conf, 'method': 'regex'}
    
    father_name, conf = extract_father_name(text)
    if father_name:
        fields['father_name'] = {'value': father_name, 'confidence': conf, 'method': 'regex'}
    
    gender, conf = extract_gender(text)
    if gender:
        fields['gender'] = {'value': gender, 'confidence': conf, 'method': 'regex'}
    
    address, conf = extract_address(text)
    if address:
        fields['address'] = {'value': address, 'confidence': conf, 'method': 'regex'}
    
    return fields


# =============================================================================
# ADMIT CARD PATTERNS
# =============================================================================

def extract_admit_card_fields(text):
    """Extract fields from Admit Card / Hall Ticket"""
    fields = {}
    
    # Roll number
    roll_pattern = re.compile(r'(?:Roll No|Roll Number|Reg No|Registration)[:\s]*([A-Z0-9/-]+)', re.IGNORECASE)
    match = roll_pattern.search(text)
    if match:
        fields['roll_number'] = {'value': match.group(1).strip(), 'confidence': 0.90, 'method': 'regex'}
    
    name, conf = extract_name(text)
    if name:
        fields['name'] = {'value': name, 'confidence': conf, 'method': 'regex'}
    
    father_name, conf = extract_father_name(text)
    if father_name:
        fields['father_name'] = {'value': father_name, 'confidence': conf, 'method': 'regex'}
    
    dob, conf = extract_dob(text)
    if dob:
        fields['dob'] = {'value': dob, 'confidence': conf, 'method': 'regex'}
    
    # Exam name
    exam_pattern = re.compile(r'(?:Examination|Exam)[:\s]*([A-Za-z\s0-9-]+)', re.IGNORECASE)
    match = exam_pattern.search(text)
    if match:
        fields['exam_name'] = {'value': match.group(1).strip().title(), 'confidence': 0.75, 'method': 'regex'}
    
    # Exam center
    center_pattern = re.compile(r'(?:Centre|Center|Venue)[:\s]*([A-Za-z\s,]+)', re.IGNORECASE)
    match = center_pattern.search(text)
    if match:
        fields['exam_center'] = {'value': match.group(1).strip().title(), 'confidence': 0.75, 'method': 'regex'}
    
    # Exam date
    dates = extract_dates(text)
    if dates:
        fields['exam_date'] = {'value': dates[0], 'confidence': 0.80, 'method': 'regex'}
    
    return fields


# =============================================================================
# EXPERIENCE LETTER PATTERNS
# =============================================================================

def extract_experience_letter_fields(text):
    """Extract fields from Experience Letter / Certificate"""
    fields = {}
    
    name, conf = extract_name(text)
    if name:
        fields['employee_name'] = {'value': name, 'confidence': conf, 'method': 'regex'}
    
    # Designation
    desig_pattern = re.compile(r'(?:Designation|Position|Role|worked as)[:\s]*([A-Za-z\s]+)', re.IGNORECASE)
    match = desig_pattern.search(text)
    if match:
        fields['designation'] = {'value': match.group(1).strip().title(), 'confidence': 0.80, 'method': 'regex'}
    
    # Company name (usually in letterhead)
    lines = text.split('\n')
    for line in lines[:5]:
        line = line.strip()
        if len(line) > 5 and ('pvt' in line.lower() or 'ltd' in line.lower() or 
                              'inc' in line.lower() or 'corp' in line.lower() or
                              'company' in line.lower() or 'technologies' in line.lower()):
            fields['company_name'] = {'value': line.title(), 'confidence': 0.75, 'method': 'regex'}
            break
    
    # Employment dates
    date_range_pattern = re.compile(r'from\s+(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})\s+to\s+(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})', re.IGNORECASE)
    match = date_range_pattern.search(text)
    if match:
        fields['start_date'] = {'value': match.group(1), 'confidence': 0.85, 'method': 'regex'}
        fields['end_date'] = {'value': match.group(2), 'confidence': 0.85, 'method': 'regex'}
    
    # Issue date
    dates = extract_dates(text)
    if dates:
        fields['issue_date'] = {'value': dates[-1], 'confidence': 0.70, 'method': 'regex'}
    
    return fields


# =============================================================================
# MARKSHEET PATTERNS
# =============================================================================

def extract_marksheet_fields(text):
    """Extract fields from Marksheet / Grade Card"""
    fields = {}
    
    # Roll number / Registration
    roll_patterns = [
        r'(?:Roll\s*No|Roll\s*Number|Reg\s*No|Registration|Student\s*ID|Enrollment)[.:\s]*([A-Z0-9/-]+)',
    ]
    for pattern in roll_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            fields['roll_number'] = {'value': match.group(1).strip(), 'confidence': 0.90, 'method': 'regex'}
            break
    
    name, conf = extract_name(text)
    if name:
        fields['name'] = {'value': name, 'confidence': conf, 'method': 'regex'}
    
    father_name, conf = extract_father_name(text)
    if father_name:
        fields['father_name'] = {'value': father_name, 'confidence': conf, 'method': 'regex'}
    
    dob, conf = extract_dob(text)
    if dob:
        fields['dob'] = {'value': dob, 'confidence': conf, 'method': 'regex'}
    
    # Percentage
    percentage_patterns = [
        r'(?:Percentage|Percent|%age)[.:\s]*(\d+\.?\d*)\s*%?',
        r'(\d+\.?\d*)\s*%',
        r'(?:secured|obtained|scored)[:\s]*(\d+\.?\d*)\s*%',
    ]
    for pattern in percentage_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            fields['percentage'] = {'value': f"{match.group(1)}%", 'confidence': 0.88, 'method': 'regex'}
            break
    
    # CGPA/GPA
    cgpa_patterns = [
        r'(?:CGPA|GPA|SGPA|CPI)[.:\s]*(\d+\.?\d*)\s*(?:/\s*(\d+))?',
    ]
    for pattern in cgpa_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            cgpa = match.group(1)
            max_val = match.group(2) if match.lastindex >= 2 and match.group(2) else "10"
            fields['cgpa'] = {'value': f"{cgpa}/{max_val}", 'confidence': 0.90, 'method': 'regex'}
            break
    
    # Marks Obtained / Total
    marks_patterns = [
        r'(?:Total\s*Marks|Marks\s*Obtained|Aggregate)[.:\s]*(\d+)\s*(?:/|out\s*of)\s*(\d+)',
        r'(\d+)\s*/\s*(\d+)\s*(?:marks?)?',
    ]
    for pattern in marks_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            fields['marks_obtained'] = {'value': f"{match.group(1)}/{match.group(2)}", 'confidence': 0.88, 'method': 'regex'}
            break
    
    # Grade
    grade_patterns = [
        r'(?:Grade|Division)[.:\s]*([A-F][+-]?|First|Second|Third|Distinction)',
    ]
    for pattern in grade_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            fields['grade'] = {'value': match.group(1).strip().title(), 'confidence': 0.85, 'method': 'regex'}
            break
    
    # Result
    if re.search(r'\bpass(ed)?\b', text, re.IGNORECASE):
        fields['result'] = {'value': 'PASSED', 'confidence': 0.90, 'method': 'regex'}
    elif re.search(r'\bfail(ed)?\b', text, re.IGNORECASE):
        fields['result'] = {'value': 'FAILED', 'confidence': 0.90, 'method': 'regex'}
    
    # Institution
    inst_keywords = ['university', 'college', 'institute', 'school', 'board']
    for line in text.split('\n')[:15]:
        if any(kw in line.lower() for kw in inst_keywords):
            inst_name = line.strip()
            if len(inst_name) > 5 and len(inst_name) < 150:
                fields['institution'] = {'value': inst_name.title(), 'confidence': 0.75, 'method': 'regex'}
                break
    
    # Subject-wise marks
    subject_marks = extract_subject_marks(text)
    if subject_marks:
        fields['subject_marks'] = {'value': subject_marks, 'confidence': 0.75, 'method': 'regex'}
    
    # Year
    year_patterns = [
        r'(?:Year|Session|Batch)[.:\s]*(20\d{2}|19\d{2})',
    ]
    for pattern in year_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            fields['year'] = {'value': match.group(1), 'confidence': 0.80, 'method': 'regex'}
            break
    
    return fields


# =============================================================================
# EMAIL PATTERNS
# =============================================================================

EMAIL_PATTERN = re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b')


def extract_email(text):
    """Extract email address from text"""
    match = EMAIL_PATTERN.search(text)
    if match:
        return match.group(), 0.95
    return None, 0.0


# =============================================================================
# RESUME EXTRACTION
# =============================================================================

def extract_resume_fields(text):
    """Extract fields from resume/CV"""
    fields = {}
    
    # Name (usually first capitalized line)
    name, conf = extract_name(text)
    if name:
        fields['name'] = {'value': name, 'confidence': conf, 'method': 'regex'}
    
    # Email
    email, conf = extract_email(text)
    if email:
        fields['email'] = {'value': email, 'confidence': conf, 'method': 'regex'}
    
    # Phone
    phone, conf = extract_phone(text)
    if phone:
        fields['phone'] = {'value': phone, 'confidence': conf, 'method': 'regex'}
    
    # Education - look for degree keywords
    education_pattern = re.compile(r'(?:Bachelor|Master|B\.Tech|M\.Tech|MBA|B\.Sc|M\.Sc|PhD|Diploma)[^\.]*', re.IGNORECASE)
    education_matches = education_pattern.findall(text)
    if education_matches:
        fields['education'] = {'value': ', '.join(education_matches[:3]), 'confidence': 0.80, 'method': 'regex'}
    
    # Experience years - look for patterns like "5+ years", "3 years experience"
    experience_pattern = re.compile(r'(\d+[\+]?)\s*(?:years?|yrs?)(?:\s+(?:of\s+)?experience)?', re.IGNORECASE)
    exp_match = experience_pattern.search(text)
    if exp_match:
        fields['experience'] = {'value': f"{exp_match.group(1)} years", 'confidence': 0.75, 'method': 'regex'}
    
    # Skills section
    skills_pattern = re.compile(r'(?:Skills?|Technical Skills?|Core Competencies)[:\s]*([^\n]+(?:\n[^\n]+){0,5})', re.IGNORECASE)
    skills_match = skills_pattern.search(text)
    if skills_match:
        skills_text = skills_match.group(1).strip()
        skills_text = re.sub(r'\s+', ' ', skills_text)[:200]  # Limit length
        fields['skills'] = {'value': skills_text, 'confidence': 0.85, 'method': 'regex'}
    
    return fields

