"""
Process Routes
Handles document processing endpoints
"""
from flask import Blueprint, request, jsonify, send_file
from models.document import db, Document, ExtractedField
from services.ocr_service import extract_text, extract_from_pdf
from services.classifier_service import classify_document
from services.extraction_service import extract_fields, format_fields_for_response, get_extraction_summary
from services.validation_service import validate_document_fields, get_validation_summary, cross_validate_fields
from services.tampering_service import detect_tampering
from services.qr_service import extract_qr_data
from services.face_service import get_face_extraction_result
from services.scoring_service import generate_comprehensive_score
from utils.file_handlers import get_file_path, file_exists
from concurrent.futures import ThreadPoolExecutor, as_completed
import config
import time
import os
import json

process_bp = Blueprint('process', __name__)


@process_bp.route('/process/<int:doc_id>', methods=['POST'])
def process_document(doc_id):
    """
    Process an uploaded document
    POST /api/process/<doc_id>
    """
    start_time = time.time()
    
    # Get document from database
    document = Document.query.get(doc_id)
    
    if not document:
        return jsonify({
            'success': False,
            'error': 'Document not found'
        }), 404
    
    # Check if file exists
    file_path = get_file_path(document.filename)
    if not file_exists(document.filename):
        return jsonify({
            'success': False,
            'error': 'Document file not found on server'
        }), 404
    
    # Update status to processing
    document.processing_status = 'processing'
    db.session.commit()
    
    try:
        # Step 1: Extract text using OCR
        if document.file_type == 'application/pdf':
            raw_text, ocr_confidence = extract_from_pdf(file_path)
        else:
            raw_text, ocr_confidence = extract_text(file_path)
        
        document.raw_ocr_text = raw_text
        
        # Step 2: Classify document type
        doc_type, classification_confidence = classify_document(raw_text)
        document.document_type = doc_type
        document.classification_confidence = classification_confidence
        
        # Step 3: Run security analysis in PARALLEL for faster processing
        tampering_result = {}
        qr_result = {}
        face_result = {}
        
        with ThreadPoolExecutor(max_workers=3) as executor:
            # Submit all security tasks simultaneously
            futures = {
                executor.submit(detect_tampering, file_path): 'tampering',
                executor.submit(extract_qr_data, file_path): 'qr',
                executor.submit(get_face_extraction_result, file_path): 'face'
            }
            
            # Collect results as they complete
            for future in as_completed(futures):
                task_name = futures[future]
                try:
                    if task_name == 'tampering':
                        tampering_result = future.result()
                    elif task_name == 'qr':
                        qr_result = future.result()
                    elif task_name == 'face':
                        face_result = future.result()
                except Exception as e:
                    # Handle individual task failures gracefully
                    if task_name == 'tampering':
                        tampering_result = {'tampering_score': None, 'tampering_status': 'error'}
                    elif task_name == 'qr':
                        qr_result = {'qr_detected': False}
                    elif task_name == 'face':
                        face_result = {'face_detected': False}
        
        # Store tampering results
        document.tampering_score = tampering_result.get('tampering_score')
        document.tampering_status = tampering_result.get('tampering_status')
        if tampering_result.get('ela_image'):
            document.ela_image_path = tampering_result['ela_image']
        
        # Store QR results
        document.qr_detected = qr_result.get('qr_detected', False)
        if qr_result.get('data'):
            document.qr_data = json.dumps(qr_result['data'])
        
        # Store face results
        document.face_detected = face_result.get('face_detected', False)
        if face_result.get('face_image'):
            document.face_image_path = face_result['face_image']
        
        # Step 4: Extract fields
        extracted_fields = extract_fields(raw_text, doc_type)
        
        # Step 5: Cross-validate with QR data if available
        qr_match_result = None
        if qr_result.get('data'):
            extracted_fields, qr_match_result = cross_validate_fields(
                extracted_fields, 
                qr_result['data']
            )
            document.qr_data_match = qr_match_result.get('match')
        
        # Step 6: Validate fields
        validated_fields = validate_document_fields(extracted_fields, doc_type)
        
        # Step 7: Save extracted fields to database
        for field_name, field_data in validated_fields.items():
            extracted_field = ExtractedField(
                document_id=document.id,
                field_name=field_name,
                field_value=str(field_data.get('value', '')),
                confidence_score=field_data.get('confidence', 0),
                extraction_method=field_data.get('method', 'unknown'),
                needs_review=field_data.get('needs_review', False)
            )
            db.session.add(extracted_field)
        
        # Calculate processing time
        processing_time = int((time.time() - start_time) * 1000)
        document.processing_time_ms = processing_time
        document.processing_status = 'completed'
        
        db.session.commit()
        
        # Prepare response
        validation_summary = get_validation_summary(validated_fields)
        
        return jsonify({
            'success': True,
            'document_id': document.id,
            'processing_status': 'completed',
            'processing_time_ms': processing_time,
            'document_type': doc_type,
            'classification_confidence': round(classification_confidence, 2),
            'extracted_fields': format_fields_for_response(validated_fields, doc_type),
            'validation_summary': validation_summary,
            'security_analysis': {
                'tampering': {
                    'score': tampering_result.get('tampering_score'),
                    'status': tampering_result.get('tampering_status'),
                    'recommendation': tampering_result.get('recommendation')
                },
                'qr_code': {
                    'detected': qr_result.get('qr_detected', False),
                    'is_aadhaar': qr_result.get('is_aadhaar_qr', False),
                    'data_match': qr_match_result
                },
                'face': {
                    'detected': face_result.get('face_detected', False),
                    'quality_score': face_result.get('face_data', {}).get('quality_score') if face_result.get('face_data') else None
                }
            },
            'ocr_confidence': round(ocr_confidence, 2)
        }), 200
        
    except Exception as e:
        document.processing_status = 'failed'
        db.session.commit()
        
        return jsonify({
            'success': False,
            'error': f'Processing failed: {str(e)}',
            'document_id': doc_id
        }), 500


@process_bp.route('/status/<int:doc_id>', methods=['GET'])
def get_status(doc_id):
    """
    Get processing status
    GET /api/status/<doc_id>
    """
    document = Document.query.get(doc_id)
    
    if not document:
        return jsonify({
            'success': False,
            'error': 'Document not found'
        }), 404
    
    return jsonify({
        'success': True,
        'document_id': doc_id,
        'processing_status': document.processing_status,
        'document_type': document.document_type,
        'processing_time_ms': document.processing_time_ms
    }), 200


@process_bp.route('/results/<int:doc_id>', methods=['GET'])
def get_results(doc_id):
    """
    Get processing results
    GET /api/results/<doc_id>
    """
    document = Document.query.get(doc_id)
    
    if not document:
        return jsonify({
            'success': False,
            'error': 'Document not found'
        }), 404
    
    if document.processing_status != 'completed':
        return jsonify({
            'success': False,
            'error': f'Document processing not completed. Status: {document.processing_status}',
            'document_id': doc_id
        }), 400
    
    # Get extracted fields as object (for frontend compatibility)
    fields = {}
    for field in document.extracted_fields:
        fields[field.field_name] = {
            'value': field.field_value,
            'confidence': field.confidence_score,
            'method': field.extraction_method,
            'needs_review': field.needs_review
        }
    
    validation_summary = get_validation_summary(fields)
    
    # Generate comprehensive confidence score with heatmap
    comprehensive_score = generate_comprehensive_score(
        document_type=document.document_type,
        extracted_fields=fields,
        tampering_result={
            'tampering_score': document.tampering_score,
            'tampering_status': document.tampering_status
        } if document.tampering_score is not None else None,
        face_result={
            'face_detected': document.face_detected,
            'face_data': {'quality_score': 75} if document.face_detected else None
        },
        qr_result={
            'qr_detected': document.qr_detected,
            'is_aadhaar_qr': document.qr_data_match is not None
        } if document.qr_detected else None,
        ocr_confidence=validation_summary.get('overall_confidence', 0) * 100
    )
    
    # Structure response to match frontend expectations
    return jsonify({
        'success': True,
        # Document info wrapped in 'document' object
        'document': {
            'id': doc_id,
            'document_type': document.document_type,
            'original_filename': document.original_filename,
            'classification_confidence': document.classification_confidence,
            'processing_time_ms': document.processing_time_ms,
            'created_at': document.upload_timestamp.isoformat() if document.upload_timestamp else None,
            'updated_at': document.upload_timestamp.isoformat() if document.upload_timestamp else None
        },
        # Extraction data wrapped in 'extraction' object
        'extraction': {
            'fields': fields,
            'raw_text': document.raw_ocr_text[:1000] + '...' if document.raw_ocr_text and len(document.raw_ocr_text) > 1000 else document.raw_ocr_text,
            'overall_confidence': round(validation_summary.get('overall_confidence', 0) * 100, 1)
        },
        # Validation data (with confidence as percentage for frontend)
        'validation': {
            **validation_summary,
            'overall_confidence': round(validation_summary.get('overall_confidence', 0) * 100, 1)
        },
        # Security analysis
        'security_analysis': {
            'tampering_score': document.tampering_score,
            'tampering_status': document.tampering_status,
            'qr_detected': document.qr_detected,
            'qr_data_match': document.qr_data_match,
            'face_detected': document.face_detected
        },
        # Comprehensive confidence score with heatmap
        'comprehensive_score': comprehensive_score,
        # Keep flat fields for backward compatibility
        'document_id': doc_id,
        'document_type': document.document_type,
        'extracted_fields': format_fields_for_response(fields, document.document_type),
        'validation_summary': validation_summary,
        'raw_text': document.raw_ocr_text[:1000] + '...' if document.raw_ocr_text and len(document.raw_ocr_text) > 1000 else document.raw_ocr_text
    }), 200


@process_bp.route('/document/<int:doc_id>/image', methods=['GET'])
def get_document_image(doc_id):
    """
    Get the original document image
    GET /api/document/<doc_id>/image
    """
    document = Document.query.get(doc_id)
    
    if not document:
        return jsonify({
            'success': False,
            'error': 'Document not found'
        }), 404
    
    file_path = get_file_path(document.filename)
    
    if not os.path.exists(file_path):
        return jsonify({
            'success': False,
            'error': 'File not found'
        }), 404
    
    return send_file(file_path, mimetype=document.file_type)
