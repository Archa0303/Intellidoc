"""
Manual Review Routes
Handles the manual review queue for documents flagged for human verification
"""
from flask import Blueprint, request, jsonify
from models.document import db, Document
from datetime import datetime

review_bp = Blueprint('review', __name__)


@review_bp.route('/queue', methods=['GET'])
def get_review_queue():
    """
    Get documents pending manual review
    GET /api/review/queue?status=pending_review&priority=critical
    """
    status = request.args.get('status', 'all')
    priority = request.args.get('priority')
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    # Build query
    query = Document.query
    
    # Filter by review status
    if status == 'pending_review':
        query = query.filter(Document.needs_review == True, Document.review_status == 'pending')
    elif status == 'in_review':
        query = query.filter(Document.review_status == 'in_review')
    elif status == 'critical':
        query = query.filter(Document.needs_review == True, Document.tampering_score >= 0.5)
    elif status != 'all':
        query = query.filter(Document.review_status == status)
    else:
        query = query.filter(Document.needs_review == True)
    
    # Order by priority (tampering score, then date)
    query = query.order_by(
        Document.tampering_score.desc().nullslast(),
        Document.upload_timestamp.desc()
    )
    
    # Paginate
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    
    documents = []
    for doc in pagination.items:
        # Determine priority
        if doc.tampering_score and doc.tampering_score >= 0.7:
            priority = 'critical'
        elif doc.tampering_score and doc.tampering_score >= 0.5:
            priority = 'high'
        elif doc.classification_confidence and doc.classification_confidence < 0.7:
            priority = 'medium'
        else:
            priority = 'low'
        
        # Collect flags
        flags = []
        if doc.tampering_score and doc.tampering_score >= 0.5:
            flags.append('tampering_detected')
        if not doc.face_detected and doc.document_type in ['aadhaar', 'pan', 'passport', 'driving_license', 'voter_id']:
            flags.append('no_face_detected')
        if doc.classification_confidence and doc.classification_confidence < 0.7:
            flags.append('low_classification_confidence')
        
        # Check for low confidence fields
        for field in doc.extracted_fields:
            if field.confidence_score and field.confidence_score < 70:
                if 'low_confidence_field' not in flags:
                    flags.append('low_confidence_field')
                break
        
        documents.append({
            'id': doc.id,
            'document_type': doc.document_type,
            'original_filename': doc.original_filename,
            'confidence_score': round(doc.classification_confidence * 100, 1) if doc.classification_confidence else 0,
            'status': doc.review_status or 'pending_review',
            'flags': flags,
            'priority': priority,
            'created_at': doc.upload_timestamp.isoformat() if doc.upload_timestamp else None,
            'reviewer': doc.reviewed_by,
            'reviewed_at': doc.reviewed_at.isoformat() if doc.reviewed_at else None
        })
    
    return jsonify({
        'success': True,
        'documents': documents,
        'pagination': {
            'page': pagination.page,
            'per_page': pagination.per_page,
            'total': pagination.total,
            'pages': pagination.pages
        }
    }), 200


@review_bp.route('/<int:doc_id>/approve', methods=['POST'])
def approve_document(doc_id):
    """
    Approve a document after manual review
    POST /api/review/<doc_id>/approve
    """
    data = request.get_json() or {}
    reviewer = data.get('reviewer', 'admin')
    notes = data.get('notes', '')
    
    document = Document.query.get(doc_id)
    if not document:
        return jsonify({
            'success': False,
            'error': 'Document not found'
        }), 404
    
    document.review_status = 'approved'
    document.reviewed_by = reviewer
    document.reviewed_at = datetime.now()
    document.review_notes = notes
    document.needs_review = False
    
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': 'Document approved successfully',
        'document_id': doc_id
    }), 200


@review_bp.route('/<int:doc_id>/reject', methods=['POST'])
def reject_document(doc_id):
    """
    Reject a document after manual review
    POST /api/review/<doc_id>/reject
    """
    data = request.get_json() or {}
    reviewer = data.get('reviewer', 'admin')
    reason = data.get('reason', 'Document verification failed')
    notes = data.get('notes', '')
    
    document = Document.query.get(doc_id)
    if not document:
        return jsonify({
            'success': False,
            'error': 'Document not found'
        }), 404
    
    document.review_status = 'rejected'
    document.reviewed_by = reviewer
    document.reviewed_at = datetime.now()
    document.review_notes = f"{reason}. {notes}".strip()
    document.needs_review = False
    
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': 'Document rejected',
        'document_id': doc_id
    }), 200


@review_bp.route('/<int:doc_id>/assign', methods=['POST'])
def assign_reviewer(doc_id):
    """
    Assign a document to a reviewer
    POST /api/review/<doc_id>/assign
    """
    data = request.get_json() or {}
    reviewer = data.get('reviewer')
    
    if not reviewer:
        return jsonify({
            'success': False,
            'error': 'Reviewer name is required'
        }), 400
    
    document = Document.query.get(doc_id)
    if not document:
        return jsonify({
            'success': False,
            'error': 'Document not found'
        }), 404
    
    document.review_status = 'in_review'
    document.reviewed_by = reviewer
    
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': f'Document assigned to {reviewer}',
        'document_id': doc_id
    }), 200


@review_bp.route('/stats', methods=['GET'])
def get_review_stats():
    """
    Get review queue statistics
    GET /api/review/stats
    """
    total_pending = Document.query.filter(Document.needs_review == True).count()
    total_in_review = Document.query.filter(Document.review_status == 'in_review').count()
    total_approved = Document.query.filter(Document.review_status == 'approved').count()
    total_rejected = Document.query.filter(Document.review_status == 'rejected').count()
    
    # Critical priority (high tampering score)
    critical = Document.query.filter(
        Document.needs_review == True,
        Document.tampering_score >= 0.7
    ).count()
    
    return jsonify({
        'success': True,
        'stats': {
            'pending': total_pending,
            'in_review': total_in_review,
            'approved': total_approved,
            'rejected': total_rejected,
            'critical': critical,
            'total_processed': total_approved + total_rejected
        }
    }), 200
