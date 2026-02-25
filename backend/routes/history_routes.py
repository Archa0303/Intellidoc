"""
History Routes
Handles document history and management endpoints
"""
from flask import Blueprint, request, jsonify, send_file
from models.document import db, Document, ExtractedField
from utils.file_handlers import get_file_path, delete_file
import os
import json
import csv
from io import StringIO
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.units import inch

history_bp = Blueprint('history', __name__)


@history_bp.route('/documents', methods=['GET'])
def list_documents():
    """
    List all documents with pagination
    GET /api/documents?page=1&per_page=10&type=aadhaar
    """
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    doc_type = request.args.get('type', None)
    status = request.args.get('status', None)
    
    # Build query
    query = Document.query
    
    if doc_type:
        query = query.filter(Document.document_type == doc_type)
    
    if status:
        query = query.filter(Document.processing_status == status)
    
    # Order by most recent
    query = query.order_by(Document.upload_timestamp.desc())
    
    # Paginate
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    
    documents = [{
        'id': doc.id,
        'filename': doc.original_filename,
        'document_type': doc.document_type,
        'classification_confidence': doc.classification_confidence,
        'processing_status': doc.processing_status,
        'upload_timestamp': doc.upload_timestamp.isoformat() if doc.upload_timestamp else None,
        'processing_time_ms': doc.processing_time_ms,
        'tampering_status': doc.tampering_status
    } for doc in pagination.items]
    
    return jsonify({
        'success': True,
        'documents': documents,
        'pagination': {
            'page': page,
            'per_page': per_page,
            'total_pages': pagination.pages,
            'total_items': pagination.total,
            'has_next': pagination.has_next,
            'has_prev': pagination.has_prev
        }
    }), 200


@history_bp.route('/documents/<int:doc_id>', methods=['GET'])
def get_document(doc_id):
    """
    Get document details
    GET /api/documents/<doc_id>
    """
    document = Document.query.get(doc_id)
    
    if not document:
        return jsonify({
            'success': False,
            'error': 'Document not found'
        }), 404
    
    # Get extracted fields
    fields = [{
        'field_name': field.field_name,
        'field_value': field.field_value,
        'confidence_score': field.confidence_score,
        'extraction_method': field.extraction_method,
        'needs_review': field.needs_review
    } for field in document.extracted_fields]
    
    return jsonify({
        'success': True,
        'document': {
            **document.to_dict(),
            'extracted_fields': fields,
            'qr_data': json.loads(document.qr_data) if document.qr_data else None
        }
    }), 200


@history_bp.route('/documents/<int:doc_id>', methods=['DELETE'])
def delete_document(doc_id):
    """
    Delete a document
    DELETE /api/documents/<doc_id>
    """
    document = Document.query.get(doc_id)
    
    if not document:
        return jsonify({
            'success': False,
            'error': 'Document not found'
        }), 404
    
    try:
        # Delete associated files
        file_path = get_file_path(document.filename)
        if os.path.exists(file_path):
            delete_file(file_path)
        
        # Delete ELA image if exists
        if document.ela_image_path:
            ela_path = get_file_path(document.ela_image_path)
            if os.path.exists(ela_path):
                delete_file(ela_path)
        
        # Delete face image if exists
        if document.face_image_path:
            face_path = get_file_path(document.face_image_path)
            if os.path.exists(face_path):
                delete_file(face_path)
        
        # Delete from database (cascades to extracted_fields)
        db.session.delete(document)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Document deleted successfully'
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'error': f'Delete failed: {str(e)}'
        }), 500


@history_bp.route('/documents/<int:doc_id>/download', methods=['GET'])
def download_document(doc_id):
    """
    Download original document
    GET /api/documents/<doc_id>/download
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
    
    return send_file(
        file_path,
        mimetype=document.file_type,
        as_attachment=True,
        download_name=document.original_filename
    )


@history_bp.route('/export/<int:doc_id>/json', methods=['GET'])
def export_json(doc_id):
    """
    Export extraction results as JSON
    GET /api/export/<doc_id>/json
    """
    document = Document.query.get(doc_id)
    
    if not document:
        return jsonify({
            'success': False,
            'error': 'Document not found'
        }), 404
    
    # Build export data
    export_data = {
        'document_info': {
            'id': document.id,
            'filename': document.original_filename,
            'document_type': document.document_type,
            'classification_confidence': document.classification_confidence,
            'upload_timestamp': document.upload_timestamp.isoformat() if document.upload_timestamp else None,
            'processing_time_ms': document.processing_time_ms
        },
        'extracted_fields': {},
        'security_analysis': {
            'tampering_score': document.tampering_score,
            'tampering_status': document.tampering_status,
            'qr_detected': document.qr_detected,
            'qr_data_match': document.qr_data_match,
            'face_detected': document.face_detected
        }
    }
    
    for field in document.extracted_fields:
        export_data['extracted_fields'][field.field_name] = {
            'value': field.field_value,
            'confidence': field.confidence_score,
            'method': field.extraction_method,
            'needs_review': field.needs_review
        }
    
    return jsonify(export_data), 200


@history_bp.route('/export/<int:doc_id>/csv', methods=['GET'])
def export_csv(doc_id):
    """
    Export extraction results as CSV
    GET /api/export/<doc_id>/csv
    """
    document = Document.query.get(doc_id)
    
    if not document:
        return jsonify({
            'success': False,
            'error': 'Document not found'
        }), 404
    
    # Create CSV
    output = StringIO()
    writer = csv.writer(output)
    
    # Header
    writer.writerow(['Field Name', 'Value', 'Confidence', 'Method', 'Needs Review'])
    
    # Data
    for field in document.extracted_fields:
        writer.writerow([
            field.field_name,
            field.field_value,
            f"{field.confidence_score:.2f}",
            field.extraction_method,
            'Yes' if field.needs_review else 'No'
        ])
    
    output.seek(0)
    
    from flask import Response
    return Response(
        output.getvalue(),
        mimetype='text/csv',
        headers={'Content-Disposition': f'attachment;filename=document_{doc_id}_extraction.csv'}
    )


@history_bp.route('/export/<int:doc_id>/pdf', methods=['GET'])
def export_pdf(doc_id):
    """
    Export extraction results as PDF report
    GET /api/export/<doc_id>/pdf
    """
    document = Document.query.get(doc_id)
    
    if not document:
        return jsonify({
            'success': False,
            'error': 'Document not found'
        }), 404
    
    # Create PDF
    from io import BytesIO
    buffer = BytesIO()
    
    c = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter
    
    # Title
    c.setFont("Helvetica-Bold", 18)
    c.drawString(1*inch, height - 1*inch, "IntelliDoc Extraction Report")
    
    # Document info
    c.setFont("Helvetica-Bold", 12)
    c.drawString(1*inch, height - 1.5*inch, "Document Information")
    
    c.setFont("Helvetica", 10)
    y = height - 1.8*inch
    c.drawString(1*inch, y, f"Filename: {document.original_filename}")
    y -= 0.25*inch
    c.drawString(1*inch, y, f"Document Type: {document.document_type or 'Unknown'}")
    y -= 0.25*inch
    c.drawString(1*inch, y, f"Classification Confidence: {document.classification_confidence:.1%}" if document.classification_confidence else "Classification Confidence: N/A")
    y -= 0.25*inch
    c.drawString(1*inch, y, f"Upload Date: {document.upload_timestamp.strftime('%Y-%m-%d %H:%M:%S') if document.upload_timestamp else 'N/A'}")
    
    # Extracted fields
    y -= 0.5*inch
    c.setFont("Helvetica-Bold", 12)
    c.drawString(1*inch, y, "Extracted Fields")
    
    c.setFont("Helvetica", 10)
    y -= 0.3*inch
    
    for field in document.extracted_fields:
        if y < 1*inch:
            c.showPage()
            y = height - 1*inch
        
        field_name = field.field_name.replace('_', ' ').title()
        c.drawString(1*inch, y, f"{field_name}: {field.field_value}")
        c.drawString(5*inch, y, f"Confidence: {field.confidence_score:.1%}")
        y -= 0.25*inch
    
    # Security analysis
    y -= 0.3*inch
    c.setFont("Helvetica-Bold", 12)
    c.drawString(1*inch, y, "Security Analysis")
    
    c.setFont("Helvetica", 10)
    y -= 0.3*inch
    c.drawString(1*inch, y, f"Tampering Status: {document.tampering_status or 'Not analyzed'}")
    y -= 0.25*inch
    c.drawString(1*inch, y, f"QR Code Detected: {'Yes' if document.qr_detected else 'No'}")
    y -= 0.25*inch
    c.drawString(1*inch, y, f"Face Detected: {'Yes' if document.face_detected else 'No'}")
    
    c.save()
    buffer.seek(0)
    
    return send_file(
        buffer,
        mimetype='application/pdf',
        as_attachment=True,
        download_name=f'document_{doc_id}_report.pdf'
    )
