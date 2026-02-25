"""
Upload Routes
Handles document upload endpoints
"""
from flask import Blueprint, request, jsonify, current_app
from models.document import db, Document
from utils.file_handlers import save_uploaded_file, allowed_file
import config

upload_bp = Blueprint('upload', __name__)


@upload_bp.route('/upload', methods=['POST'])
def upload_document():
    """
    Upload a document file
    POST /api/upload
    """
    # Check if file is present
    if 'file' not in request.files:
        return jsonify({
            'success': False,
            'error': 'No file provided'
        }), 400
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({
            'success': False,
            'error': 'No file selected'
        }), 400
    
    # Validate file type
    if not allowed_file(file.filename):
        return jsonify({
            'success': False,
            'error': f'Invalid file type. Allowed types: {", ".join(config.ALLOWED_EXTENSIONS)}'
        }), 400
    
    # Save the file
    success, result, file_path = save_uploaded_file(file)
    
    if not success:
        return jsonify({
            'success': False,
            'error': result
        }), 400
    
    # Create database record
    try:
        document = Document(
            filename=result['filename'],
            original_filename=result['original_filename'],
            file_type=result['file_type'],
            file_size=result['file_size'],
            processing_status='pending'
        )
        
        db.session.add(document)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'document_id': document.id,
            'filename': document.filename,
            'original_filename': document.original_filename,
            'file_type': document.file_type,
            'file_size': document.file_size,
            'message': 'Document uploaded successfully'
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'error': f'Database error: {str(e)}'
        }), 500


@upload_bp.route('/upload/validate', methods=['POST'])
def validate_file():
    """
    Validate a file before upload (client-side validation helper)
    POST /api/upload/validate
    """
    if 'file' not in request.files:
        return jsonify({
            'valid': False,
            'error': 'No file provided'
        }), 400
    
    file = request.files['file']
    
    # Check filename
    if file.filename == '':
        return jsonify({
            'valid': False,
            'error': 'No file selected'
        }), 400
    
    # Check file type
    if not allowed_file(file.filename):
        return jsonify({
            'valid': False,
            'error': f'Invalid file type. Allowed: {", ".join(config.ALLOWED_EXTENSIONS)}'
        }), 400
    
    # Check file size (read to check, but don't save)
    file.seek(0, 2)  # Seek to end
    file_size = file.tell()
    file.seek(0)  # Reset
    
    if file_size > config.MAX_CONTENT_LENGTH:
        max_mb = config.MAX_CONTENT_LENGTH / (1024 * 1024)
        return jsonify({
            'valid': False,
            'error': f'File too large. Maximum size: {max_mb}MB'
        }), 400
    
    return jsonify({
        'valid': True,
        'filename': file.filename,
        'size': file_size,
        'message': 'File is valid for upload'
    }), 200
