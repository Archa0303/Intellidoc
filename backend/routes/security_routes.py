"""
Security Routes
Handles security analysis endpoints (tampering, QR, face, encryption)
"""
from flask import Blueprint, jsonify, send_file, request
from models.document import db, Document, ExtractedField
from services.tampering_service import detect_tampering
from services.qr_service import extract_qr_data, get_qr_service_status
from services.face_service import get_face_extraction_result, detect_faces
from services.encryption_service import (
    EncryptionService, 
    SENSITIVE_FIELDS,
    encrypt_sensitive_fields,
    decrypt_sensitive_fields,
    get_access_code_manager
)
from utils.file_handlers import get_file_path
import os
import json

# Name changed to security_bp for consistency with app.py registration
security_bp = Blueprint('security_bp', __name__)
encryption_service = EncryptionService()
access_code_manager = get_access_code_manager()

@security_bp.route('/security/<int:doc_id>/tampering', methods=['GET'])
def get_tampering_analysis(doc_id):
    document = Document.query.get(doc_id)
    if not document:
        return jsonify({'success': False, 'error': 'Document not found'}), 404
    
    if document.tampering_status:
        return jsonify({
            'success': True,
            'document_id': doc_id,
            'tampering_score': document.tampering_score,
            'tampering_status': document.tampering_status,
            'ela_image': document.ela_image_path,
            'analyzed': True
        }), 200
    
    file_path = get_file_path(document.filename)
    if not os.path.exists(file_path):
        return jsonify({'success': False, 'error': 'Document file not found'}), 404
    
    try:
        result = detect_tampering(file_path)
        document.tampering_score = result.get('tampering_score')
        document.tampering_status = result.get('tampering_status')
        if result.get('ela_image'):
            document.ela_image_path = result['ela_image']
        db.session.commit()
        
        return jsonify({'success': True, 'document_id': doc_id, **result}), 200
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@security_bp.route('/security/<int:doc_id>/ela-image', methods=['GET'])
def get_ela_image(doc_id):
    document = Document.query.get(doc_id)
    if not document or not document.ela_image_path:
        return jsonify({'success': False, 'error': 'ELA image not available'}), 404
    
    ela_path = get_file_path(document.ela_image_path)
    if not os.path.exists(ela_path):
        return jsonify({'success': False, 'error': 'ELA file not found'}), 404
    
    return send_file(ela_path, mimetype='image/png')

@security_bp.route('/security/<int:doc_id>/qr-data', methods=['GET'])
def get_qr_data(doc_id):
    document = Document.query.get(doc_id)
    if not document:
        return jsonify({'success': False, 'error': 'Document not found'}), 404
    
    if document.qr_data:
        try:
            parsed_qr = json.loads(document.qr_data)
        except:
            parsed_qr = document.qr_data

        return jsonify({
            'success': True,
            'document_id': doc_id,
            'qr_detected': document.qr_detected,
            'qr_data': parsed_qr,
            'qr_data_match': document.qr_data_match,
            'analyzed': True
        }), 200
    
    file_path = get_file_path(document.filename)
    try:
        result = extract_qr_data(file_path)
        document.qr_detected = result.get('qr_detected', False)
        if result.get('data'):
            document.qr_data = json.dumps(result['data'])
        db.session.commit()
        return jsonify({'success': True, 'document_id': doc_id, **result}), 200
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@security_bp.route('/security/<int:doc_id>/face', methods=['GET'])
def get_face_data(doc_id):
    document = Document.query.get(doc_id)
    if not document:
        return jsonify({'success': False, 'error': 'Document not found'}), 404
    
    if document.face_detected is not None:
        return jsonify({
            'success': True,
            'document_id': doc_id,
            'face_detected': document.face_detected,
            'face_image': document.face_image_path,
            'analyzed': True
        }), 200
    
    file_path = get_file_path(document.filename)
    try:
        result = get_face_extraction_result(file_path)
        document.face_detected = result.get('face_detected', False)
        if result.get('face_image'):
            document.face_image_path = result['face_image']
        db.session.commit()
        return jsonify({'success': True, 'document_id': doc_id, **result}), 200
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@security_bp.route('/security/<int:doc_id>/report', methods=['GET'])
def get_security_report(doc_id):
    document = Document.query.get(doc_id)
    if not document:
        return jsonify({'success': False, 'error': 'Document not found'}), 404
    
    try:
        qr_data_parsed = json.loads(document.qr_data) if document.qr_data else None
    except:
        qr_data_parsed = document.qr_data

    return jsonify({
        'success': True,
        'document': {
            'id': doc_id,
            'document_type': document.document_type,
            'original_filename': document.original_filename
        },
        'tampering': {
            'analyzed': document.tampering_status is not None,
            'status': document.tampering_status or 'unknown',
            'tampering_score': document.tampering_score or 0,
            'details': {'risk_level': get_risk_level(document.tampering_score)}
        },
        'qr_data': {
            'found': document.qr_detected or False,
            'type': 'Aadhaar QR' if document.qr_detected and qr_data_parsed else None,
            'data': qr_data_parsed,
            'validation': {
                'overall': 'match' if document.qr_data_match else ('mismatch' if document.qr_data_match is False else None)
            } if document.qr_detected else None
        },
        'face_detection': {
            'faces': [{'index': 0, 'quality_score': 75}] if document.face_detected else [],
            'quality': {'overall': 75} if document.face_detected else None
        },
        'security_score': calculate_security_score(document),
        'recommendations': get_security_recommendations(document)
    }), 200

@security_bp.route('/security/status', methods=['GET'])
def get_security_service_status_route():
    qr_status = get_qr_service_status()
    return jsonify({
        'success': True,
        'services': {
            'tampering_detection': {'available': True, 'method': 'ELA'},
            'qr_extraction': qr_status,
            'face_detection': {'available': True, 'method': 'OpenCV Haar Cascades'}
        }
    }), 200

# Helper functions for Risk and Scoring
def get_risk_level(tampering_score):
    if tampering_score is None: return 'unknown'
    if tampering_score < 0.2: return 'very_low'
    if tampering_score < 0.3: return 'low'
    if tampering_score < 0.5: return 'medium'
    if tampering_score < 0.7: return 'high'
    return 'very_high'

def calculate_security_score(document):
    score = 100
    if document.tampering_score: score -= document.tampering_score * 50
    if document.qr_detected and document.qr_data_match: score += 10
    elif document.qr_detected and document.qr_data_match is False: score -= 20
    return max(0, min(100, round(score, 0)))

def get_security_recommendations(document):
    recommendations = []
    if document.tampering_score and document.tampering_score > 0.5:
        recommendations.append({'type': 'warning', 'message': 'High tampering probability detected.'})
    if document.qr_detected and document.qr_data_match is False:
        recommendations.append({'type': 'warning', 'message': 'QR code data does not match OCR data.'})
    return recommendations

# --- Encryption Endpoints ---
@security_bp.route('/security/access-code/generate', methods=['POST'])
def generate_access_code():
    data = request.get_json() or {}
    session_id, document_ids = data.get('session_id'), data.get('document_ids', [])
    if not session_id: return jsonify({'success': False, 'error': 'Session ID required'}), 400
    code = access_code_manager.generate_code(session_id, document_ids=document_ids)
    return jsonify({'success': True, 'access_code': code}), 200

@security_bp.route('/security/access-code/verify', methods=['POST'])
def verify_access_code():
    data = request.get_json() or {}
    is_valid = access_code_manager.verify_code(data.get('session_id'), data.get('code'), data.get('document_id'))
    return jsonify({'success': True, 'valid': is_valid}), 200

@security_bp.route('/security/<int:doc_id>/sensitive-fields', methods=['GET'])
def get_sensitive_fields_masked(doc_id):
    document = Document.query.get(doc_id)
    if not document: return jsonify({'success': False, 'error': 'Not found'}), 404
    fields = ExtractedField.query.filter_by(document_id=doc_id).all()
    result = []
    for f in fields:
        val = encryption_service.mask_value(f.field_value, f.field_name) if f.field_name in SENSITIVE_FIELDS else f.field_value
        result.append({'field_name': f.field_name, 'value': val, 'is_sensitive': f.field_name in SENSITIVE_FIELDS})
    return jsonify({'success': True, 'fields': result}), 200

@security_bp.route('/security/encryption/status', methods=['GET'])
def get_encryption_status():
    return jsonify({
        'success': True,
        'encryption': {'enabled': True, 'algorithm': 'AES-256-GCM', 'sensitive_fields': SENSITIVE_FIELDS}
    }), 200