"""
IntelliDoc - Final Multi-Document Optimized Routes
Fixes: Network Errors (Timeout), Missing Photos, and QR extraction.
"""
from flask import Blueprint, request, jsonify
from werkzeug.utils import secure_filename
from models.document import db, Document, ExtractedField
from services.ocr_service import extract_text
from services.classifier_service import classify_document
from services.extraction_service import extract_fields
from services.validation_service import validate_document_fields
from services.tampering_service import detect_tampering
from services.qr_service import extract_qr_data
from services.face_service import get_face_extraction_result
from services.deepfake_service import detect_deepfake
from services.scoring_service import (
    generate_comprehensive_score, 
    get_verification_requirements
)
from utils.file_handlers import get_file_path
from concurrent.futures import ThreadPoolExecutor, as_completed
import config
import os
import uuid
from datetime import datetime
import numpy as np

# Utility to prevent JSON serialization errors with AI models
def convert_numpy_types(obj):
    if isinstance(obj, dict):
        return {k: convert_numpy_types(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [convert_numpy_types(item) for item in obj]
    elif isinstance(obj, (np.bool_, bool)):
        return bool(obj)
    elif isinstance(obj, (np.integer, int)):
        return int(obj)
    elif isinstance(obj, (np.floating, float)):
        return float(obj)
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    else:
        return obj

verification_bp = Blueprint('verification', __name__)
verification_sessions = {}

def store_extracted_fields(document_id, validated_fields):
    """Saves fields to DB for Heatmap and Score calculation."""
    for field_name, field_data in validated_fields.items():
        value = field_data.get('value') if isinstance(field_data, dict) else field_data
        confidence = field_data.get('confidence', 0) if isinstance(field_data, dict) else 0
        
        existing = ExtractedField.query.filter_by(document_id=document_id, field_name=field_name).first()
        if existing:
            existing.field_value = str(value)
            existing.confidence_score = confidence
        else:
            field = ExtractedField(
                document_id=document_id,
                field_name=field_name,
                field_value=str(value),
                confidence_score=confidence
            )
            db.session.add(field)
    db.session.commit()

@verification_bp.route('/verification/start', methods=['POST'])
def start_verification():
    data = request.get_json() or {}
    mode = data.get('mode', 'interview')
    session_id = str(uuid.uuid4())
    verification_sessions[session_id] = {
        'id': session_id,
        'mode': mode,
        'created_at': datetime.now().isoformat(),
        'documents': [],
        'status': 'pending'
    }
    return jsonify({
        'success': True, 
        'session_id': session_id, 
        'requirements': get_verification_requirements(mode)
    })

@verification_bp.route('/verification/<session_id>/upload', methods=['POST'])
def upload_document(session_id):
    if session_id not in verification_sessions:
        return jsonify({'success': False, 'error': 'Session not found'}), 404
    
    file = request.files.get('file')
    if not file: return jsonify({'success': False, 'error': 'No file'}), 400
    
    filename = secure_filename(file.filename)
    unique_name = f"{uuid.uuid4()}_{filename}"
    file_path = os.path.join(config.UPLOAD_FOLDER, unique_name)
    file.save(file_path)
    
    raw_text, _ = extract_text(file_path)
    doc_type, _ = classify_document(raw_text)
    
    document = Document(
        filename=unique_name, 
        original_filename=filename, 
        document_type=doc_type,
        raw_ocr_text=raw_text,
        processing_status='pending'
    )
    db.session.add(document)
    db.session.commit()
    
    verification_sessions[session_id]['documents'].append({
        'document_id': document.id, 'filename': unique_name, 'document_type': doc_type
    })
    return jsonify({'success': True, 'document_id': document.id, 'type': doc_type})

@verification_bp.route('/verification/<session_id>/verify', methods=['POST'])
def verify_documents(session_id):
    if session_id not in verification_sessions:
        return jsonify({'success': False, 'error': 'Session not found'}), 404
    
    session = verification_sessions[session_id]
    processed_docs = []
    
    # Aggregators to hold best results from across multiple documents
    best_face_result = None
    best_qr_result = None
    all_extracted_fields = {}

    try:
        for doc_info in session['documents']:
            document = Document.query.get(doc_info['document_id'])
            file_path = get_file_path(document.filename)
            
            # REDUCED max_workers to 2 to prevent Network Error/Server Crash
            with ThreadPoolExecutor(max_workers=2) as executor:
                futures = {
                    executor.submit(detect_tampering, file_path): 'tampering',
                    executor.submit(extract_qr_data, file_path): 'qr',
                    executor.submit(get_face_extraction_result, file_path): 'face',
                    executor.submit(detect_deepfake, file_path): 'deepfake'
                }
                results = {futures[f]: f.result() for f in as_completed(futures)}

            # OCR Extraction
            fields = extract_fields(document.raw_ocr_text, document.document_type)
            validated_ocr = validate_document_fields(fields, document.document_type)
            store_extracted_fields(document.id, validated_ocr)
            
            # --- AGGREGATION LOGIC ---
            # Capture face if found in this document
            if results.get('face') and results['face'].get('face_found'):
                best_face_result = results['face']
            
            # Capture QR if data found in this document
            if results.get('qr') and results['qr'].get('success'):
                best_qr_result = results['qr']

            # Track processing results for each individual doc
            processed_docs.append({
                'document_id': document.id,
                'type': document.document_type,
                'tampering': results.get('tampering'),
                'qr': results.get('qr'),
                'face': results.get('face'),
                'deepfake': results.get('deepfake')
            })

        # --- FINAL SCORING & NORMALIZATION ---
        # We take fields from the first document as the primary reference
        primary_id = session['documents'][0]['document_id']
        db_fields = ExtractedField.query.filter_by(document_id=primary_id).all()
        
        field_map = {}
        for f in db_fields:
            # FIX 1% BUG: Ensure score is on 0-100 scale
            display_conf = f.confidence_score if f.confidence_score > 1 else f.confidence_score * 100
            field_map[f.field_name] = {
                'value': f.field_value, 
                'confidence': round(display_conf, 1)
            }
        
        avg_ocr_conf = sum([f['confidence'] for f in field_map.values()]) / len(field_map) if field_map else 0

        # Generate report using BEST results found across ALL documents
        final_report = generate_comprehensive_score(
            document_type=session['documents'][0]['document_type'],
            extracted_fields=field_map,
            tampering_result=processed_docs[0]['tampering'], # Score from primary doc
            face_result=best_face_result, # BEST FACE from any doc
            qr_result=best_qr_result,     # BEST QR from any doc
            ocr_confidence=avg_ocr_conf
        )

        final_report['fields_validated'] = len(field_map)
        session['status'] = 'completed'
        
        return jsonify(convert_numpy_types({
            'success': True,
            'session_id': session_id,
            'verification_score': final_report, 
            'results': processed_docs
        })), 200

    except Exception as e:
        session['status'] = 'failed'
        print(f"CRITICAL ERROR: {str(e)}")
        return jsonify({'success': False, 'error': f"Processing failed: {str(e)}"}), 500