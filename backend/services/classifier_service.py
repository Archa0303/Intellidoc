"""
Document Classification Service
ML-based document type classification using TF-IDF and Naive Bayes
"""
import os
import re
import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
import config


class DocumentClassifier:
    """ML-based document classifier"""
    
    def __init__(self):
        self.model_path = os.path.join(
            os.path.dirname(__file__), 
            '..', 'ml_models', 'saved_models', 'classifier.pkl'
        )
        self.model = None
        self.load_or_create_model()
    
    def load_or_create_model(self):
        """Load existing model or create new one"""
        if os.path.exists(self.model_path):
            try:
                self.model = joblib.load(self.model_path)
                return
            except:
                pass
        
        # Create and train a new model with synthetic data
        self.model = self._create_model()
        self._train_with_synthetic_data()
        self._save_model()
    
    def _create_model(self):
        """Create the ML pipeline"""
        return Pipeline([
            ('tfidf', TfidfVectorizer(
                ngram_range=(1, 2),
                max_features=1000,
                stop_words='english',
                lowercase=True
            )),
            ('classifier', MultinomialNB(alpha=0.1))
        ])
    
    def _generate_synthetic_data(self):
        """Generate synthetic training data for each document type"""
        
        # Aadhaar card samples
        aadhaar_samples = [
            "Government of India Aadhaar Unique Identification Authority UIDAI Name Date of Birth DOB Gender Male Female Address",
            "AADHAAR CARD Government India UID Number Name DOB Date Birth Address S/O D/O",
            "Unique Identification Authority India Aadhaar Number Name Male Female Gender Address State District",
            "UIDAI Aadhaar Card Enrollment Number Name Father Mother DOB Gender Address Pin Code",
            "Government India Aadhaar 1234 5678 9012 Name Address DOB Gender Male",
            "Unique ID Aadhaar Authority India Name Date Birth Gender Address",
            "Aadhaar Enrollment UIDAI Government Name DOB Address Pin",
            "Indian Government Aadhaar Card UID Name Gender Address",
            "Aadhaar Number VID Name DOB Gender Male Female Address State",
            "UIDAI Unique Identification Name Birth Gender Address India",
        ]
        
        # PAN card samples
        pan_samples = [
            "Income Tax Department Permanent Account Number PAN Card Name Father Date Birth Signature",
            "PAN CARD Income Tax India Permanent Account Number Name Father's Name DOB Signature",
            "Government India Income Tax Department PAN Name Father Birth Date",
            "Permanent Account Number Income Tax Name Father Date Signature India",
            "PAN Card Tax Department Name Father's Name DOB Government India",
            "Income Tax PAN Permanent Account Name Father Date Birth",
            "Tax Department India PAN Card Name Father Signature Date",
            "Permanent Account Number Card Name Father Date Birth Tax",
            "NSDL PAN Card Income Tax Name Father DOB Signature",
            "Income Tax India Permanent Account Number Name Birth Father",
        ]
        
        # Passport samples
        passport_samples = [
            "Republic of India Passport Name Date Birth Place Birth Nationality Indian",
            "PASSPORT Government India Republic Name DOB Gender Male Female Nationality",
            "Indian Passport Number Name Date Birth Place Issue Expiry Nationality",
            "Passport Republic India Name Father Mother Birth Place Nationality Indian",
            "Government India Passport Holder Name DOB POB Address Nationality",
            "Indian Passport Immigration Name Date Birth Gender Address",
            "Passport Document India Name Birth Nationality Issue Date Expiry",
            "Republic India Passport Number Name Gender DOB Place Birth",
            "Passport Name Surname Given Name Nationality Indian Birth Date Place",
            "Indian Government Passport Holder Name DOB Gender Nationality Address",
        ]
        
        # Driving License samples
        driving_license_samples = [
            "Driving License Transport Department Name DOB Address Vehicle Class LMV",
            "DL Driving Licence Motor Vehicle Name Father Address Valid From To",
            "Transport Authority Driving License Name DOB Blood Group Address COV",
            "Driving License Number Name Date Birth Address Vehicle Category LMV MCWG",
            "Motor Vehicle License Name Father Name DOB Address Issue Expiry",
            "Regional Transport Office Driving License Name Address Class Vehicle",
            "DL Number Name DOB Father Address Blood Group Vehicle Class Authorization",
            "Transport Department License Driving Name Address Validity Issue Date",
            "Driving Licence India Name DOB Address Authorization Vehicle LMV HMV",
            "Motor Driving License RTO Name Father DOB Address Vehicle Class",
        ]
        
        # Voter ID samples
        voter_id_samples = [
            "Election Commission India Voter ID EPIC Name Father DOB Address",
            "Voter Identity Card Electoral Photo ID Name Father Husband Address",
            "EPIC Election Commission Name Date Birth Gender Address Constituency",
            "Voter ID Card India Name Father Mother DOB Gender Address Photo",
            "Electoral Photo Identity Card Name DOB Gender Address Part Number",
            "Election Commission Voter Card EPIC Number Name Father Address",
            "Voter Identity EPIC Name Gender DOB Father Address Polling Station",
            "India Election Commission Voter ID Name Address Father DOB Gender",
            "Electoral Roll Voter Card Name Father DOB Address Constituency",
            "EPIC Card Election Commission Name Gender Father Address India",
        ]
        
        # Certificate samples
        certificate_samples = [
            "Certificate This is to certify that has successfully completed course awarded degree diploma",
            "CERTIFICATE Achievement Award presented to for excellent performance",
            "Certificate Completion hereby certify student has completed training program",
            "Academic Certificate University College degree awarded to for completing course",
            "Certificate Merit Excellence Achievement Award presented recognition",
            "Diploma Certificate awarded completion course training program",
            "Certificate Appreciation Award presented excellent work dedication",
            "Educational Certificate Institution University awarded degree diploma",
            "Certificate Achievement presented to in recognition outstanding performance",
            "Training Certificate awarded for successful completion program course",
        ]
        
        # Resume samples
        resume_samples = [
            "Resume CV Personal Information Contact Details Phone Email Address Career Objective Professional Summary Work Experience Skills",
            "Curriculum Vitae Name Phone Email LinkedIn Profile Professional Summary Work History Employment Skills Technical Skills",
            "Resume Career Objective Work Experience Company Position Responsibilities Projects Skills Languages References Available",
            "CV Professional Experience Software Developer Technical Skills Programming Languages Projects GitHub Portfolio Contact",
            "Resume Personal Details Phone Email Address Work Experience Job Title Company Responsibilities Skills References",
            "Professional Resume Career Summary Employment History Position Company Duration Responsibilities Technical Skills Soft Skills",
            "CV Curriculum Vitae Contact Information Career Objective Work History Projects Achievements Skills Languages Known",
            "Resume Profile Summary Work Experience Technical Skills Soft Skills Projects Personal Details References Declaration",
            "Job Application Resume Name Contact Phone Email Professional Experience Skills Qualifications Languages Hobbies",
            "Resume Career Summary Professional Experience Employment Details Job Title Company Skills Technical Programming References",
            "CV Personal Details Contact Information Objective Employment History Technical Skills Projects Certifications Languages",
            "Professional CV Work Experience Multiple Companies Positions Technical Expertise Programming Skills Projects Portfolio",
        ]
        
        # Admit card / Hall ticket samples
        admit_card_samples = [
            "Admit Card Hall Ticket Examination Roll Number Candidate Name Father Name Exam Centre Date Time Photo Signature",
            "ADMIT CARD Examination Hall Ticket Roll No Candidate Photo Registration Number Exam Date Venue Instructions",
            "Hall Ticket Admit Card Entrance Exam Roll Number Name Photo Examination Centre Reporting Time Important Instructions",
            "Examination Admit Card Roll Number Registration Candidate Name Exam Date Time Centre Address Photo Signature",
            "HALL TICKET Admit Card Examination Centre Roll No Candidate Name Father Name DOB Photo Reporting Time",
            "Admit Card Download Print Roll Number Examination Name Date Venue Candidate Instructions Signature Photo",
            "National Examination Admit Card Roll Number Name Registration Centre Date Time Hall Ticket Photo",
            "State Examination Hall Ticket Admit Card Roll No Candidate Name Exam Centre Date Instructions Photo Signature",
            "Recruitment Exam Admit Card Roll Number Post Name Exam Date Venue Candidate Photo Instructions",
            "University Examination Hall Ticket Roll Number Student Name Course Exam Date Time Centre Photo",
        ]
        
        # Experience letter samples
        experience_letter_samples = [
            "Experience Letter Certificate Employment This is to certify that worked with our organization from to designation",
            "EXPERIENCE CERTIFICATE To Whom It May Concern certify employee worked organization position period duties",
            "Employment Certificate Experience Letter worked company designation responsibilities from date to date",
            "Work Experience Certificate hereby certify was employed position department period performance satisfactory",
            "Service Certificate Experience Letter worked organization role responsibilities from to relieved",
            "Experience Letter certify employed our company designation department worked satisfactorily relieved duties",
            "Employment Experience Certificate worked position responsibilities period relieved resignation",
            "To Whom It May Concern Experience Letter certify worked organization role from to satisfactory performance",
            "Company Experience Certificate employee worked designation department period duties responsibilities relieved",
            "Professional Experience Letter certify worked our organization capacity responsibilities tenure relieved",
        ]
        
        # Marksheet samples
        marksheet_samples = [
            "Marksheet Statement Marks Name Roll Number Subject Marks Total Percentage Result Pass",
            "Grade Card Marksheet University Name Registration Subjects Marks Total CGPA Result",
            "Statement of Marks Board Examination Name Roll Number Father Subjects Total Percentage",
            "Marksheet Academic Year Name Student ID Subjects Internal External Total Grade",
            "University Marksheet Name Roll Number Course Semester Subjects Marks CGPA Result",
            "Board Examination Marksheet Name Father Roll Number Subjects Marks Total Pass Fail",
            "Academic Marksheet Statement Marks Name Registration Semester Subjects Grade Points",
            "Examination Result Marksheet Name Roll Subjects Theory Practical Total Percentage Division",
            "University Grade Card Name Student ID Programme Semester Credits Grade CGPA",
            "Board Marksheet Name Father DOB Roll Number Subjects Marks Total Result",
        ]
        
        # Combine all data
        texts = (aadhaar_samples + pan_samples + passport_samples + 
                driving_license_samples + voter_id_samples +
                certificate_samples + resume_samples +
                admit_card_samples + experience_letter_samples + marksheet_samples)
        labels = (['aadhaar'] * len(aadhaar_samples) +
                 ['pan'] * len(pan_samples) +
                 ['passport'] * len(passport_samples) +
                 ['driving_license'] * len(driving_license_samples) +
                 ['voter_id'] * len(voter_id_samples) +
                 ['certificate'] * len(certificate_samples) +
                 ['resume'] * len(resume_samples) +
                 ['admit_card'] * len(admit_card_samples) +
                 ['experience_letter'] * len(experience_letter_samples) +
                 ['marksheet'] * len(marksheet_samples))
        
        return texts, labels
    
    def _train_with_synthetic_data(self):
        """Train model with synthetic data"""
        texts, labels = self._generate_synthetic_data()
        self.model.fit(texts, labels)
    
    def _save_model(self):
        """Save model to disk"""
        os.makedirs(os.path.dirname(self.model_path), exist_ok=True)
        joblib.dump(self.model, self.model_path)
    
    def predict(self, text):
        """
        Predict document type
        Returns: (document_type, confidence)
        """
        if not text or len(text.strip()) < 10:
            return 'unknown', 0.0
        
        # Clean text
        text = text.lower()
        text = re.sub(r'[^\w\s]', ' ', text)
        text = re.sub(r'\s+', ' ', text)
        
        # Get prediction probabilities
        probabilities = self.model.predict_proba([text])[0]
        classes = self.model.classes_
        
        # Get best prediction
        max_idx = probabilities.argmax()
        predicted_class = classes[max_idx]
        confidence = probabilities[max_idx]
        
        return predicted_class, float(confidence)
    
    def retrain(self, texts, labels):
        """Retrain model with new data"""
        self.model.fit(texts, labels)
        self._save_model()


def classify_document_rule_based(text):
    """
    Rule-based document classification as fallback
    Uses keyword matching for classification
    """
    text_lower = text.lower()
    
    scores = {
        'aadhaar': 0,
        'pan': 0,
        'passport': 0,
        'driving_license': 0,
        'voter_id': 0,
        'certificate': 0,
        'resume': 0,
        'admit_card': 0,
        'experience_letter': 0,
        'marksheet': 0
    }
    
    # Aadhaar keywords
    aadhaar_keywords = ['aadhaar', 'uidai', 'unique identification', 'uid', 
                        'government of india', 'enrolment']
    for kw in aadhaar_keywords:
        if kw in text_lower:
            scores['aadhaar'] += 1
    
    # Check for 12-digit pattern (Aadhaar number)
    if re.search(r'\d{4}\s?\d{4}\s?\d{4}', text):
        scores['aadhaar'] += 2
    
    # PAN keywords
    pan_keywords = ['pan', 'permanent account number', 'income tax', 
                    'tax department', 'father\'s name']
    for kw in pan_keywords:
        if kw in text_lower:
            scores['pan'] += 1
    
    # Check for PAN pattern
    if re.search(r'[A-Z]{5}\d{4}[A-Z]', text.upper()):
        scores['pan'] += 2
    
    # Passport keywords
    passport_keywords = ['passport', 'republic of india', 'nationality', 'place of birth',
                        'date of issue', 'date of expiry', 'immigration']
    for kw in passport_keywords:
        if kw in text_lower:
            scores['passport'] += 2
    
    # Check for passport pattern
    if re.search(r'[A-Z][0-9]{7}', text.upper()):
        scores['passport'] += 1
    
    # Driving License keywords
    dl_keywords = ['driving', 'license', 'licence', 'transport', 'rto', 'motor vehicle',
                   'vehicle class', 'lmv', 'mcwg', 'cov', 'authorization']
    for kw in dl_keywords:
        if kw in text_lower:
            scores['driving_license'] += 2
    
    # Voter ID keywords
    voter_keywords = ['voter', 'epic', 'election commission', 'electoral', 'constituency',
                     'polling station', 'elector']
    for kw in voter_keywords:
        if kw in text_lower:
            scores['voter_id'] += 2
    
    # Check for EPIC pattern
    if re.search(r'[A-Z]{3}[0-9]{7}', text.upper()):
        scores['voter_id'] += 1
    
    # Certificate keywords - strong indicators
    cert_strong_keywords = ['certificate', 'certify', 'hereby certify', 'this is to certify',
                            'awarded to', 'presented to', 'conferred upon']
    for kw in cert_strong_keywords:
        if kw in text_lower:
            scores['certificate'] += 3
    
    # Certificate keywords - moderate indicators
    cert_moderate_keywords = ['completion', 'achievement', 'merit', 'excellence',
                              'diploma', 'degree awarded', 'graduation', 'convocation']
    for kw in cert_moderate_keywords:
        if kw in text_lower:
            scores['certificate'] += 1
    
    # Check for institutional signatures/stamps
    if re.search(r'(principal|director|registrar|dean|chairman)\s*(signature)?', text_lower):
        scores['certificate'] += 1
    
    # Reduce certificate score if resume keywords are strongly present
    if scores['resume'] >= 5:
        scores['certificate'] = max(0, scores['certificate'] - 2)
    
    # Resume keywords - strong indicators
    resume_strong_keywords = ['resume', 'curriculum vitae', 'cv', 'career objective',
                              'professional summary', 'work experience', 'employment history',
                              'job responsibilities', 'professional experience', 'career summary']
    for kw in resume_strong_keywords:
        if kw in text_lower:
            scores['resume'] += 3
    
    # Resume keywords - moderate indicators
    resume_moderate_keywords = ['skills', 'qualifications', 'references', 'languages known',
                                'technical skills', 'soft skills', 'projects', 'achievements',
                                'hobbies', 'interests', 'personal details', 'contact information',
                                'objective', 'declaration', 'date of birth']
    for kw in resume_moderate_keywords:
        if kw in text_lower:
            scores['resume'] += 1
    
    # Check for email pattern (common in resumes)
    if re.search(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', text):
        scores['resume'] += 2
    
    # Check for phone number pattern (common in resumes)
    if re.search(r'(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}', text):
        scores['resume'] += 1
    
    # Check for LinkedIn or portfolio URLs
    if re.search(r'linkedin|github|portfolio|behance', text_lower):
        scores['resume'] += 2
    
    # Admit card / Hall ticket keywords - strong indicators
    admit_strong_keywords = ['admit card', 'hall ticket', 'roll number', 'roll no',
                             'examination centre', 'exam centre', 'exam center',
                             'reporting time', 'examination hall']
    for kw in admit_strong_keywords:
        if kw in text_lower:
            scores['admit_card'] += 3
    
    # Admit card keywords - moderate indicators
    admit_moderate_keywords = ['registration number', 'exam date', 'venue', 'instructions',
                               'candidate name', 'examination', 'entrance exam', 'recruitment']
    for kw in admit_moderate_keywords:
        if kw in text_lower:
            scores['admit_card'] += 1
    
    # Check for roll number pattern
    if re.search(r'roll\s*(?:no|number)[:\s]*\d+', text_lower):
        scores['admit_card'] += 2
    
    # Experience letter keywords - strong indicators
    exp_strong_keywords = ['experience letter', 'experience certificate', 'employment certificate',
                           'service certificate', 'to whom it may concern', 'this is to certify that']
    for kw in exp_strong_keywords:
        if kw in text_lower:
            scores['experience_letter'] += 3
    
    # Experience letter keywords - moderate indicators
    exp_moderate_keywords = ['worked with', 'employed as', 'designation', 'duties',
                             'responsibilities', 'tenure', 'relieved', 'resignation',
                             'satisfactory performance', 'our organization', 'our company']
    for kw in exp_moderate_keywords:
        if kw in text_lower:
            scores['experience_letter'] += 1
    
    # Check for date range pattern (common in experience letters)
    if re.search(r'from\s+\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\s+to\s+\d{1,2}[/-]\d{1,2}[/-]\d{2,4}', text_lower):
        scores['experience_letter'] += 2
    
    # Differentiate experience letter from certificate
    if scores['experience_letter'] > 3 and scores['certificate'] > 0:
        scores['certificate'] = max(0, scores['certificate'] - 2)
    
    # Marksheet keywords - strong indicators
    marksheet_strong_keywords = ['marksheet', 'statement of marks', 'grade card', 'result card',
                                 'marks obtained', 'total marks', 'percentage', 'cgpa', 'sgpa']
    for kw in marksheet_strong_keywords:
        if kw in text_lower:
            scores['marksheet'] += 3
    
    # Marksheet keywords - moderate indicators
    marksheet_moderate_keywords = ['subject', 'theory', 'practical', 'internal', 'external',
                                   'semester', 'examination', 'board', 'university', 'pass', 'fail']
    for kw in marksheet_moderate_keywords:
        if kw in text_lower:
            scores['marksheet'] += 1
    
    # Get best match
    if max(scores.values()) == 0:
        return 'unknown', 0.0
    
    best_type = max(scores, key=scores.get)
    total_score = sum(scores.values())
    confidence = scores[best_type] / total_score if total_score > 0 else 0
    
    return best_type, confidence


def classify_document(text):
    """
    Main classification function
    Combines ML and rule-based approaches
    """
    # Try ML classifier first
    try:
        classifier = DocumentClassifier()
        ml_type, ml_confidence = classifier.predict(text)
    except:
        ml_type, ml_confidence = 'unknown', 0.0
    
    # Get rule-based classification
    rule_type, rule_confidence = classify_document_rule_based(text)
    
    # Combine results
    if ml_confidence > 0.7:
        return ml_type, ml_confidence
    elif rule_confidence > 0.5:
        return rule_type, rule_confidence
    elif ml_confidence > rule_confidence:
        return ml_type, ml_confidence
    else:
        return rule_type, rule_confidence


# Create singleton classifier instance
_classifier_instance = None

def get_classifier():
    """Get or create classifier instance"""
    global _classifier_instance
    if _classifier_instance is None:
        _classifier_instance = DocumentClassifier()
    return _classifier_instance
