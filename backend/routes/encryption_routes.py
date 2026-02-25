"""
Encryption Routes
Handles access code generation, verification, and sensitive data decryption
"""
from flask import Blueprint, request, jsonify, session
from services.encryption_service import (
    get_encryption_service,
    get_access_code_manager,
    encrypt_sensitive_fields,
    decrypt_sensitive_fields,
    SENSITIVE_FIELDS
)
from models.document import db, Document, ExtractedField
import uuid

encryption_bp = Blueprint('encryption', __name__)


@encryption_bp.route('/access-code/generate', methods=['POST'])
def generate_access_code():
    """
    Generate an access code for revealing sensitive data
    POST /api/encryption/access-code/generate
    
    Body:
        document_ids: Optional list of document IDs to grant access to
        expiry_hours: Optional expiry time in hours (default 24)
    """
    data = request.get_json() or {}
    document_ids = data.get('document_ids', [])
    expiry_hours = data.get('expiry_hours', 24)
    
    # Limit expiry to max 72 hours
    expiry_hours = min(expiry_hours, 72)
    
    # Generate or get session ID
    session_id = session.get('session_id')
    if not session_id:
        session_id = str(uuid.uuid4())
        session['session_id'] = session_id
    
    # Generate access code
    manager = get_access_code_manager()
    code = manager.generate_code(session_id, document_ids, expiry_hours)
    
    return jsonify({
        'success': True,
        'access_code': code,
        'expires_in_hours': expiry_hours,
        'document_access': document_ids if document_ids else 'all',
        'message': 'Access code generated successfully. Use this code to reveal sensitive data.'
    }), 200


@encryption_bp.route('/access-code/verify', methods=['POST'])
def verify_access_code():
    """
    Verify an access code
    POST /api/encryption/access-code/verify
    
    Body:
        code: The 6-digit access code to verify
        document_id: Optional document ID to check access for
    """
    data = request.get_json() or {}
    code = data.get('code')
    document_id = data.get('document_id')
    
    if not code:
        return jsonify({
            'success': False,
            'error': 'Access code is required'
        }), 400
    
    session_id = session.get('session_id')
    if not session_id:
        return jsonify({
            'success': False,
            'error': 'No active session found'
        }), 401
    
    manager = get_access_code_manager()
    is_valid = manager.verify_code(session_id, code, document_id)
    
    if is_valid:
        return jsonify({
            'success': True,
            'verified': True,
            'message': 'Access code verified successfully'
        }), 200
    else:
        return jsonify({
            'success': False,
            'verified': False,
            'error': 'Invalid or expired access code'
        }), 401


@encryption_bp.route('/access-code/revoke', methods=['POST'])
def revoke_access_code():
    """
    Revoke the current session's access code
    POST /api/encryption/access-code/revoke
    """
    session_id = session.get('session_id')
    
    if not session_id:
        return jsonify({
            'success': False,
            'error': 'No active session found'
        }), 401
    
    manager = get_access_code_manager()
    manager.revoke_code(session_id)
    
    return jsonify({
        'success': True,
        'message': 'Access code revoked successfully'
    }), 200


@encryption_bp.route('/decrypt/<int:doc_id>', methods=['POST'])
def decrypt_document_fields(doc_id):
    """
    Decrypt sensitive fields for a document
    POST /api/encryption/decrypt/<doc_id>
    
    Body:
        code: The 6-digit access code
        fields: Optional list of specific fields to decrypt (defaults to all sensitive)
    """
    data = request.get_json() or {}
    code = data.get('code')
    requested_fields = data.get('fields', SENSITIVE_FIELDS)
    
    if not code:
        return jsonify({
            'success': False,
            'error': 'Access code is required'
        }), 400
    
    # Verify session and access code
    session_id = session.get('session_id')
    if not session_id:
        return jsonify({
            'success': False,
            'error': 'No active session found'
        }), 401
    
    manager = get_access_code_manager()
    if not manager.verify_code(session_id, code, doc_id):
        return jsonify({
            'success': False,
            'error': 'Invalid or expired access code'
        }), 401
    
    # Get document
    document = Document.query.get(doc_id)
    if not document:
        return jsonify({
            'success': False,
            'error': 'Document not found'
        }), 404
    
    # Get encrypted fields from database
    fields = {}
    for field in document.extracted_fields:
        if field.field_name in requested_fields and field.field_name in SENSITIVE_FIELDS:
            fields[field.field_name] = {
                'value': field.field_value,
                'confidence': field.confidence_score,
                'method': field.extraction_method,
                'is_sensitive': True
            }
    
    return jsonify({
        'success': True,
        'document_id': doc_id,
        'decrypted_fields': fields,
        'message': 'Sensitive fields decrypted successfully'
    }), 200


@encryption_bp.route('/masked/<int:doc_id>', methods=['GET'])
def get_masked_fields(doc_id):
    """
    Get masked (hidden) sensitive fields for a document
    GET /api/encryption/masked/<doc_id>
    """
    document = Document.query.get(doc_id)
    
    if not document:
        return jsonify({
            'success': False,
            'error': 'Document not found'
        }), 404
    
    service = get_encryption_service()
    
    masked_fields = {}
    regular_fields = {}
    
    for field in document.extracted_fields:
        if field.field_name in SENSITIVE_FIELDS:
            masked_fields[field.field_name] = {
                'masked_value': service.mask_value(field.field_value, field.field_name),
                'confidence': field.confidence_score,
                'is_sensitive': True,
                'requires_access_code': True
            }
        else:
            regular_fields[field.field_name] = {
                'value': field.field_value,
                'confidence': field.confidence_score,
                'is_sensitive': False
            }
    
    return jsonify({
        'success': True,
        'document_id': doc_id,
        'document_type': document.document_type,
        'sensitive_fields': masked_fields,
        'regular_fields': regular_fields,
        'total_sensitive': len(masked_fields),
        'message': 'Use access code to reveal sensitive fields'
    }), 200


@encryption_bp.route('/sensitive-fields', methods=['GET'])
def list_sensitive_fields():
    """
    List all field types that are considered sensitive
    GET /api/encryption/sensitive-fields
    """
    return jsonify({
        'success': True,
        'sensitive_fields': SENSITIVE_FIELDS,
        'description': 'These fields are automatically encrypted and require an access code to view'
    }), 200
