"""
Confidence Scoring Service
Aggregates all verification scores into a comprehensive confidence assessment
with field-level heatmap data and manual verification flagging
"""
from datetime import datetime
import json


# Manual verification threshold - below this, flag for manual review
MANUAL_VERIFICATION_THRESHOLD = 0.70

# Field confidence thresholds for heatmap colors
CONFIDENCE_THRESHOLDS = {
    'high': 0.85,      # Green - confident
    'medium': 0.70,    # Yellow - acceptable
    'low': 0.50,       # Orange - needs review
    'critical': 0.30   # Red - unreliable
}


def get_confidence_level(score):
    """Get confidence level based on score"""
    if score >= CONFIDENCE_THRESHOLDS['high']:
        return 'high'
    elif score >= CONFIDENCE_THRESHOLDS['medium']:
        return 'medium'
    elif score >= CONFIDENCE_THRESHOLDS['low']:
        return 'low'
    else:
        return 'critical'


def get_heatmap_color(score):
    """Get heatmap color for a confidence score"""
    if score >= CONFIDENCE_THRESHOLDS['high']:
        return {'color': '#10b981', 'bg': 'rgba(16, 185, 129, 0.15)', 'label': 'High'}
    elif score >= CONFIDENCE_THRESHOLDS['medium']:
        return {'color': '#f59e0b', 'bg': 'rgba(245, 158, 11, 0.15)', 'label': 'Medium'}
    elif score >= CONFIDENCE_THRESHOLDS['low']:
        return {'color': '#f97316', 'bg': 'rgba(249, 115, 22, 0.15)', 'label': 'Low'}
    else:
        return {'color': '#ef4444', 'bg': 'rgba(239, 68, 68, 0.15)', 'label': 'Critical'}


def generate_field_heatmap(extracted_fields):
    """
    Generate heatmap data for extracted fields
    
    Args:
        extracted_fields: Dict of field_name -> {value, confidence, ...}
    
    Returns:
        Dict with heatmap visualization data
    """
    heatmap_data = {
        'fields': [],
        'summary': {
            'total_fields': 0,
            'high_confidence': 0,
            'medium_confidence': 0,
            'low_confidence': 0,
            'critical_confidence': 0,
            'average_confidence': 0,
            'needs_manual_review': False,
            'manual_review_fields': []
        }
    }
    
    if not extracted_fields:
        return heatmap_data
    
    total_confidence = 0
    field_count = 0
    
    for field_name, field_data in extracted_fields.items():
        if isinstance(field_data, dict):
            confidence = field_data.get('confidence', 0)
            value = field_data.get('value')
        else:
            confidence = 0
            value = field_data
        
        # Normalize confidence to 0-1
        if confidence > 1:
            confidence = confidence / 100
        
        level = get_confidence_level(confidence)
        color_info = get_heatmap_color(confidence)
        needs_review = confidence < MANUAL_VERIFICATION_THRESHOLD
        
        field_info = {
            'field_name': field_name,
            'display_name': field_name.replace('_', ' ').title(),
            'value': value,
            'confidence': round(confidence * 100, 1),
            'confidence_level': level,
            'color': color_info['color'],
            'background': color_info['bg'],
            'label': color_info['label'],
            'needs_manual_review': needs_review,
            'is_sensitive': field_name in ['aadhaar_number', 'pan_number', 'passport_number', 
                                           'dl_number', 'voter_id', 'phone', 'email']
        }
        
        heatmap_data['fields'].append(field_info)
        
        # Update summary counts
        heatmap_data['summary']['total_fields'] += 1
        if level == 'high':
            heatmap_data['summary']['high_confidence'] += 1
        elif level == 'medium':
            heatmap_data['summary']['medium_confidence'] += 1
        elif level == 'low':
            heatmap_data['summary']['low_confidence'] += 1
        else:
            heatmap_data['summary']['critical_confidence'] += 1
        
        if needs_review:
            heatmap_data['summary']['manual_review_fields'].append(field_name)
        
        total_confidence += confidence
        field_count += 1
    
    # Calculate average
    if field_count > 0:
        heatmap_data['summary']['average_confidence'] = round((total_confidence / field_count) * 100, 1)
    
    # Determine if manual review is needed
    heatmap_data['summary']['needs_manual_review'] = len(heatmap_data['summary']['manual_review_fields']) > 0
    
    # Sort fields by confidence (lowest first for review priority)
    heatmap_data['fields'].sort(key=lambda x: x['confidence'])
    
    return heatmap_data


class VerificationScorer:
    """
    Calculates overall verification confidence based on multiple factors
    """
    
    # Score weights for different verification aspects
    WEIGHTS = {
        'document_authenticity': 0.25,  # Tampering detection
        'cross_validation': 0.30,       # Name, face, DOB matching
        'deepfake_detection': 0.20,     # AI face detection
        'qr_validation': 0.15,          # QR code verification
        'ocr_confidence': 0.10          # OCR quality
    }
    
    # Risk level thresholds
    RISK_THRESHOLDS = {
        'low': 0.80,
        'medium': 0.60,
        'high': 0.40,
        'critical': 0.20
    }
    
    def __init__(self):
        self.scores = {}
        self.details = {}
        self.flags = []
    
    def add_tampering_score(self, tampering_result):
        """Add tampering detection score"""
        if not tampering_result:
            return
        
        tampering_score = tampering_result.get('tampering_score')
        if tampering_score is not None:
            # Invert score: low tampering = high confidence
            authenticity = 1 - tampering_score
            self.scores['document_authenticity'] = authenticity
            self.details['tampering'] = {
                'status': tampering_result.get('tampering_status'),
                'score': tampering_score,
                'confidence': round(authenticity * 100, 1)
            }
            
            if tampering_score >= 0.5:
                self.flags.append({
                    'type': 'tampering',
                    'severity': 'high' if tampering_score >= 0.7 else 'medium',
                    'message': f"Document tampering suspected (score: {tampering_score:.2f})"
                })
    
    def add_cross_validation_score(self, cross_validation_result):
        """Add cross-document validation score"""
        if not cross_validation_result:
            return
        
        confidence = cross_validation_result.get('overall_confidence', 0)
        if confidence is None:
            confidence = 0
        if isinstance(confidence, (int, float)):
            # Normalize to 0-1 if percentage
            if confidence > 1:
                confidence = confidence / 100
            
            self.scores['cross_validation'] = confidence
            
            # Safely get nested values
            name_val = cross_validation_result.get('name_validation') or {}
            face_val = cross_validation_result.get('face_validation') or {}
            dob_val = cross_validation_result.get('dob_validation') or {}
            
            self.details['cross_validation'] = {
                'status': cross_validation_result.get('overall_status'),
                'confidence': round(confidence * 100, 1),
                'name_match': name_val.get('match') if name_val else None,
                'face_match': face_val.get('match') if face_val else None,
                'dob_match': dob_val.get('match') if dob_val else None
            }
            
            # Add flags for mismatches - safely check nested values
            if name_val and name_val.get('match') == False:
                self.flags.append({
                    'type': 'name_mismatch',
                    'severity': 'high',
                    'message': 'Name mismatch detected across documents'
                })
            
            if face_val and face_val.get('match') == False:
                self.flags.append({
                    'type': 'face_mismatch',
                    'severity': 'critical',
                    'message': 'Different faces detected across documents'
                })
            
            if dob_val and dob_val.get('match') == False:
                self.flags.append({
                    'type': 'dob_mismatch',
                    'severity': 'medium',
                    'message': 'Date of birth mismatch detected'
                })
    
    def add_deepfake_score(self, deepfake_result):
        """Add deepfake detection score"""
        if not deepfake_result:
            return
        
        probability = deepfake_result.get('deepfake_probability', 0)
        if isinstance(probability, (int, float)):
            # Normalize to 0-1 if percentage
            if probability > 1:
                probability = probability / 100
            
            # Invert: low deepfake probability = high confidence
            confidence = 1 - probability
            self.scores['deepfake_detection'] = confidence
            self.details['deepfake'] = {
                'status': deepfake_result.get('status'),
                'probability': round(probability * 100, 1),
                'confidence': round(confidence * 100, 1)
            }
            
            if probability >= 0.5:
                self.flags.append({
                    'type': 'deepfake',
                    'severity': 'critical' if probability >= 0.7 else 'high',
                    'message': f"AI-generated face suspected (probability: {probability*100:.1f}%)"
                })
    
    def add_qr_validation_score(self, qr_result, qr_match_result=None):
        """Add QR code validation score"""
        if not qr_result:
            return
        
        if qr_result.get('qr_detected'):
            if qr_result.get('is_aadhaar_qr'):
                if qr_match_result and qr_match_result.get('match'):
                    confidence = 1.0
                    status = 'verified'
                elif qr_match_result and not qr_match_result.get('match'):
                    confidence = 0.3
                    status = 'mismatch'
                    self.flags.append({
                        'type': 'qr_mismatch',
                        'severity': 'high',
                        'message': 'QR code data does not match extracted document data'
                    })
                else:
                    confidence = 0.8
                    status = 'detected'
            else:
                confidence = 0.6
                status = 'non_aadhaar'
        else:
            confidence = 0.5  # No QR doesn't necessarily mean fake
            status = 'not_detected'
        
        self.scores['qr_validation'] = confidence
        self.details['qr_validation'] = {
            'detected': qr_result.get('qr_detected'),
            'is_aadhaar': qr_result.get('is_aadhaar_qr'),
            'data_match': qr_match_result.get('match') if qr_match_result else None,
            'status': status,
            'confidence': round(confidence * 100, 1)
        }
    
    def add_ocr_confidence(self, ocr_confidence):
        """Add OCR confidence score"""
        if ocr_confidence is not None:
            # Normalize to 0-1 if percentage
            if ocr_confidence > 1:
                ocr_confidence = ocr_confidence / 100
            
            self.scores['ocr_confidence'] = ocr_confidence
            self.details['ocr'] = {
                'confidence': round(ocr_confidence * 100, 1)
            }
            
            if ocr_confidence < 0.5:
                self.flags.append({
                    'type': 'low_ocr',
                    'severity': 'low',
                    'message': 'Low OCR confidence - document may be unclear'
                })
    
    def calculate_overall_score(self):
        """Calculate weighted overall confidence score"""
        if not self.scores:
            return 0.0
        
        total_weight = 0
        weighted_sum = 0
        
        for key, weight in self.WEIGHTS.items():
            if key in self.scores:
                weighted_sum += self.scores[key] * weight
                total_weight += weight
        
        if total_weight == 0:
            return 0.0
        
        return weighted_sum / total_weight
    
    def get_risk_level(self, score):
        """Determine risk level based on score"""
        if score >= self.RISK_THRESHOLDS['low']:
            return 'low'
        elif score >= self.RISK_THRESHOLDS['medium']:
            return 'medium'
        elif score >= self.RISK_THRESHOLDS['high']:
            return 'high'
        else:
            return 'critical'
    
    def get_recommendation(self, score, risk_level):
        """Get recommendation based on score and risk"""
        if risk_level == 'low':
            return "Documents verified successfully - proceed with confidence"
        elif risk_level == 'medium':
            return "Some concerns detected - recommend additional verification"
        elif risk_level == 'high':
            return "Multiple issues detected - manual review required"
        else:
            return "Critical issues detected - reject or require original documents"
    
    def get_verification_result(self):
        """Get complete verification result"""
        overall_score = self.calculate_overall_score()
        risk_level = self.get_risk_level(overall_score)
        
        # Sort flags by severity
        severity_order = {'critical': 0, 'high': 1, 'medium': 2, 'low': 3}
        sorted_flags = sorted(self.flags, key=lambda x: severity_order.get(x['severity'], 4))
        
        return {
            'overall_score': round(overall_score * 100, 1),
            'risk_level': risk_level,
            'recommendation': self.get_recommendation(overall_score, risk_level),
            'verified': overall_score >= 0.7 and risk_level in ['low', 'medium'],
            'component_scores': {
                k: round(v * 100, 1) for k, v in self.scores.items()
            },
            'details': self.details,
            'flags': sorted_flags,
            'flag_count': {
                'critical': len([f for f in self.flags if f['severity'] == 'critical']),
                'high': len([f for f in self.flags if f['severity'] == 'high']),
                'medium': len([f for f in self.flags if f['severity'] == 'medium']),
                'low': len([f for f in self.flags if f['severity'] == 'low'])
            },
            'timestamp': datetime.now().isoformat()
        }


def calculate_verification_score(
    tampering_results=None,
    cross_validation_results=None,
    deepfake_results=None,
    qr_results=None,
    qr_match_results=None,
    ocr_confidence=None
):
    """
    Calculate comprehensive verification score
    
    Args:
        tampering_results: Results from tampering detection
        cross_validation_results: Results from cross-document validation
        deepfake_results: Results from deepfake detection
        qr_results: Results from QR code detection
        qr_match_results: Results from QR data matching
        ocr_confidence: OCR confidence score
    
    Returns:
        Complete verification score and analysis
    """
    scorer = VerificationScorer()
    
    if tampering_results:
        scorer.add_tampering_score(tampering_results)
    
    if cross_validation_results:
        scorer.add_cross_validation_score(cross_validation_results)
    
    if deepfake_results:
        scorer.add_deepfake_score(deepfake_results)
    
    if qr_results:
        scorer.add_qr_validation_score(qr_results, qr_match_results)
    
    if ocr_confidence is not None:
        scorer.add_ocr_confidence(ocr_confidence)
    
    return scorer.get_verification_result()


def generate_verification_report(verification_result, documents_info, mode='interview'):
    """
    Generate a detailed verification report
    
    Args:
        verification_result: Result from calculate_verification_score
        documents_info: List of document information dicts
        mode: 'exam' or 'interview'
    
    Returns:
        Formatted report dict
    """
    mode_label = 'Interview' if mode == 'interview' else 'Examination'
    
    report = {
        'title': f'IntelliDoc {mode_label} Verification Report',
        'generated_at': datetime.now().isoformat(),
        'mode': mode,
        'summary': {
            'overall_score': verification_result['overall_score'],
            'risk_level': verification_result['risk_level'],
            'verified': verification_result['verified'],
            'recommendation': verification_result['recommendation']
        },
        'documents_analyzed': len(documents_info),
        'documents': documents_info,
        'verification_details': {
            'component_scores': verification_result['component_scores'],
            'details': verification_result['details']
        },
        'flags': verification_result['flags'],
        'flag_summary': verification_result['flag_count'],
        'status': 'PASSED' if verification_result['verified'] else 'REVIEW_REQUIRED'
    }
    
    return report


# Document requirements for different modes
VERIFICATION_REQUIREMENTS = {
    'exam': {
        'required': ['admit_card', 'id_proof'],
        'optional': ['photo', 'previous_certificate'],
        'description': 'Examination verification requires admit card and valid ID proof'
    },
    'interview': {
        'required': ['resume', 'id_proof'],
        'optional': ['certificate', 'experience_letter', 'photo'],
        'description': 'Interview verification requires resume and valid ID proof'
    }
}


def get_verification_requirements(mode):
    """Get document requirements for verification mode"""
    return VERIFICATION_REQUIREMENTS.get(mode, VERIFICATION_REQUIREMENTS['interview'])


def check_required_documents(documents, mode):
    """
    Check if all required documents are present
    
    Args:
        documents: List of document dicts with 'document_type' key
        mode: 'exam' or 'interview'
    
    Returns:
        Dict with missing documents and completeness status
    """
    requirements = get_verification_requirements(mode)
    required = set(requirements['required'])
    
    # Map document types
    type_mapping = {
        'aadhaar': 'id_proof',
        'pan': 'id_proof',
        'driving_license': 'id_proof',
        'passport': 'id_proof',
        'voter_id': 'id_proof',
        'admit_card': 'admit_card',
        'hall_ticket': 'admit_card',
        'resume': 'resume',
        'cv': 'resume',
        'certificate': 'certificate',
        'degree': 'certificate',
        'experience_letter': 'experience_letter',
        'photo': 'photo'
    }
    
    # Get document types present
    present_types = set()
    for doc in documents:
        doc_type = doc.get('document_type', '').lower()
        mapped_type = type_mapping.get(doc_type, doc_type)
        present_types.add(mapped_type)
    
    # Find missing required documents
    missing = required - present_types
    
    return {
        'complete': len(missing) == 0,
        'missing': list(missing),
        'present': list(present_types),
        'requirements': requirements
    }


def generate_comprehensive_score(
    document_type,
    extracted_fields,
    tampering_result=None,
    face_result=None,
    qr_result=None,
    ocr_confidence=None,
    cross_validation_result=None
):
    """
    Generate comprehensive confidence score with heatmap data and manual verification flags
    
    Args:
        document_type: Type of document being verified
        extracted_fields: Dict of extracted fields with confidence scores
        tampering_result: Tampering detection results
        face_result: Face detection results
        qr_result: QR validation results
        ocr_confidence: Overall OCR confidence
        cross_validation_result: Cross-document validation results
    
    Returns:
        Comprehensive score with heatmap and verification status
    """
    # Generate field-level heatmap
    heatmap = generate_field_heatmap(extracted_fields)
    
    # Component scores
    component_scores = {
        'extraction': {
            'score': heatmap['summary']['average_confidence'],
            'weight': 0.30,
            'status': 'pass' if heatmap['summary']['average_confidence'] >= 70 else 'review'
        }
    }
    
    # Tampering score
    if tampering_result:
        tampering_score = tampering_result.get('tampering_score', 0)
        authenticity = (1 - tampering_score) * 100
        component_scores['authenticity'] = {
            'score': round(authenticity, 1),
            'weight': 0.25,
            'status': 'pass' if authenticity >= 70 else 'fail' if authenticity < 50 else 'review',
            'details': tampering_result.get('tampering_status', 'unknown')
        }
    
    # Face detection score
    if face_result:
        if face_result.get('face_detected'):
            face_score = face_result.get('face_data', {}).get('quality_score', 70)
            component_scores['face_detection'] = {
                'score': face_score,
                'weight': 0.15,
                'status': 'pass' if face_score >= 60 else 'review',
                'details': 'Face detected and extracted'
            }
        else:
            component_scores['face_detection'] = {
                'score': 0,
                'weight': 0.15,
                'status': 'fail',
                'details': 'No face detected'
            }
    
    # QR validation score
    if qr_result:
        if qr_result.get('qr_detected'):
            qr_score = 100 if qr_result.get('is_aadhaar_qr') else 80
            component_scores['qr_validation'] = {
                'score': qr_score,
                'weight': 0.15,
                'status': 'pass',
                'details': 'QR code validated' if qr_result.get('is_aadhaar_qr') else 'QR detected'
            }
        else:
            component_scores['qr_validation'] = {
                'score': 50,
                'weight': 0.15,
                'status': 'neutral',
                'details': 'No QR code found'
            }
    
    # OCR confidence
    if ocr_confidence is not None:
        ocr_score = ocr_confidence if ocr_confidence <= 100 else ocr_confidence / 100 * 100
        component_scores['ocr_quality'] = {
            'score': round(ocr_score, 1),
            'weight': 0.15,
            'status': 'pass' if ocr_score >= 70 else 'review'
        }
    
    # Cross-validation score
    if cross_validation_result:
        cv_score = cross_validation_result.get('overall_confidence', 0)
        if cv_score > 1:
            cv_score = cv_score  # Already percentage
        else:
            cv_score = cv_score * 100
        
        component_scores['cross_validation'] = {
            'score': round(cv_score, 1),
            'weight': 0.30,
            'status': 'pass' if cv_score >= 70 else 'fail' if cv_score < 50 else 'review',
            'details': cross_validation_result.get('message', '')
        }
    
    # Calculate weighted overall score
    total_weight = 0
    weighted_sum = 0
    for component in component_scores.values():
        weighted_sum += component['score'] * component['weight']
        total_weight += component['weight']
    
    overall_score = weighted_sum / total_weight if total_weight > 0 else 0
    
    # Determine verification status
    verification_flags = []
    
    # Check for critical issues
    if component_scores.get('authenticity', {}).get('status') == 'fail':
        verification_flags.append({
            'type': 'tampering_detected',
            'severity': 'critical',
            'message': 'Document tampering detected - requires manual verification',
            'action': 'MANUAL_REVIEW_REQUIRED'
        })
    
    if component_scores.get('face_detection', {}).get('status') == 'fail':
        verification_flags.append({
            'type': 'no_face',
            'severity': 'high',
            'message': 'No face detected in ID document',
            'action': 'VERIFY_PHOTO'
        })
    
    if component_scores.get('cross_validation', {}).get('status') == 'fail':
        verification_flags.append({
            'type': 'cross_validation_failed',
            'severity': 'critical',
            'message': 'Cross-document validation failed - data mismatch',
            'action': 'MANUAL_REVIEW_REQUIRED'
        })
    
    # Check for fields needing manual review
    if heatmap['summary']['needs_manual_review']:
        for field in heatmap['summary']['manual_review_fields']:
            verification_flags.append({
                'type': 'low_confidence_field',
                'severity': 'medium',
                'message': f'Field "{field.replace("_", " ").title()}" has low confidence',
                'action': 'VERIFY_FIELD',
                'field': field
            })
    
    # Overall verification decision
    needs_manual_review = (
        overall_score < MANUAL_VERIFICATION_THRESHOLD * 100 or
        any(f['severity'] == 'critical' for f in verification_flags)
    )
    
    # Determine final status
    if overall_score >= 85 and not needs_manual_review:
        verification_status = 'VERIFIED'
        status_message = 'Document verified successfully with high confidence'
    elif overall_score >= 70 and not any(f['severity'] == 'critical' for f in verification_flags):
        verification_status = 'VERIFIED_WITH_WARNINGS'
        status_message = 'Document verified with some warnings - review recommended'
    elif overall_score >= 50:
        verification_status = 'MANUAL_REVIEW_REQUIRED'
        status_message = 'Document requires manual verification before acceptance'
    else:
        verification_status = 'REJECTED'
        status_message = 'Document verification failed - too many issues detected'
    
    return {
        'document_type': document_type,
        'overall_score': round(overall_score, 1),
        'verification_status': verification_status,
        'status_message': status_message,
        'needs_manual_review': needs_manual_review,
        'component_scores': component_scores,
        'field_heatmap': heatmap,
        'verification_flags': verification_flags,
        'flag_count': {
            'critical': len([f for f in verification_flags if f['severity'] == 'critical']),
            'high': len([f for f in verification_flags if f['severity'] == 'high']),
            'medium': len([f for f in verification_flags if f['severity'] == 'medium']),
            'low': len([f for f in verification_flags if f['severity'] == 'low'])
        },
        'thresholds': {
            'manual_review': MANUAL_VERIFICATION_THRESHOLD * 100,
            'confidence_levels': {k: v * 100 for k, v in CONFIDENCE_THRESHOLDS.items()}
        },
        'timestamp': datetime.now().isoformat()
    }
