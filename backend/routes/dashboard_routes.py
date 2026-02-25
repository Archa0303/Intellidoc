"""
Dashboard Routes
Handles analytics and statistics endpoints
"""
from flask import Blueprint, jsonify
from models.document import db, Document, ExtractedField
from sqlalchemy import func
from datetime import datetime, timedelta

dashboard_bp = Blueprint('dashboard', __name__)


@dashboard_bp.route('/dashboard/stats', methods=['GET'])
def get_stats():
    """
    Get overall dashboard statistics
    GET /api/dashboard/stats
    """
    # Total documents
    total_docs = Document.query.count()
    
    # Documents processed today
    today = datetime.utcnow().date()
    today_start = datetime.combine(today, datetime.min.time())
    docs_today = Document.query.filter(
        Document.upload_timestamp >= today_start
    ).count()
    
    # Average confidence
    avg_confidence = db.session.query(
        func.avg(Document.classification_confidence)
    ).filter(
        Document.classification_confidence.isnot(None)
    ).scalar() or 0
    
    # Average processing time
    avg_time = db.session.query(
        func.avg(Document.processing_time_ms)
    ).filter(
        Document.processing_time_ms.isnot(None)
    ).scalar() or 0
    
    # Documents by status
    status_counts = db.session.query(
        Document.processing_status,
        func.count(Document.id)
    ).group_by(Document.processing_status).all()
    
    status_dict = {status: count for status, count in status_counts}
    
    # Documents needing review
    fields_needing_review = ExtractedField.query.filter(
        ExtractedField.needs_review == True
    ).count()
    
    # Security stats
    tampered_docs = Document.query.filter(
        Document.tampering_status.in_(['suspicious', 'tampered'])
    ).count()
    
    qr_detected_docs = Document.query.filter(
        Document.qr_detected == True
    ).count()
    
    face_detected_docs = Document.query.filter(
        Document.face_detected == True
    ).count()
    
    return jsonify({
        'success': True,
        'stats': {
            'total_documents': total_docs,
            'documents_today': docs_today,
            'average_confidence': round(avg_confidence * 100, 1) if avg_confidence else 0,
            'average_processing_time_ms': round(avg_time, 0) if avg_time else 0,
            'processing_status': {
                'completed': status_dict.get('completed', 0),
                'pending': status_dict.get('pending', 0),
                'processing': status_dict.get('processing', 0),
                'failed': status_dict.get('failed', 0)
            },
            'fields_needing_review': fields_needing_review,
            'security': {
                'suspicious_documents': tampered_docs,
                'qr_detected': qr_detected_docs,
                'face_detected': face_detected_docs
            }
        }
    }), 200


@dashboard_bp.route('/dashboard/chart-data', methods=['GET'])
def get_chart_data():
    """
    Get data for dashboard charts
    GET /api/dashboard/chart-data
    """
    # Documents by type
    type_counts = db.session.query(
        Document.document_type,
        func.count(Document.id)
    ).filter(
        Document.document_type.isnot(None)
    ).group_by(Document.document_type).all()
    
    documents_by_type = [
        {'type': doc_type or 'unknown', 'count': count}
        for doc_type, count in type_counts
    ]
    
    # Documents over last 7 days
    end_date = datetime.utcnow().date()
    start_date = end_date - timedelta(days=6)
    
    daily_counts = []
    current_date = start_date
    
    while current_date <= end_date:
        day_start = datetime.combine(current_date, datetime.min.time())
        day_end = datetime.combine(current_date, datetime.max.time())
        
        count = Document.query.filter(
            Document.upload_timestamp >= day_start,
            Document.upload_timestamp <= day_end
        ).count()
        
        daily_counts.append({
            'date': current_date.isoformat(),
            'count': count
        })
        
        current_date += timedelta(days=1)
    
    # Confidence distribution
    confidence_ranges = [
        (0.9, 1.0, 'High (90-100%)'),
        (0.7, 0.9, 'Medium (70-90%)'),
        (0.5, 0.7, 'Low (50-70%)'),
        (0.0, 0.5, 'Very Low (0-50%)')
    ]
    
    confidence_distribution = []
    for low, high, label in confidence_ranges:
        count = Document.query.filter(
            Document.classification_confidence >= low,
            Document.classification_confidence < high
        ).count()
        confidence_distribution.append({
            'range': label,
            'count': count
        })
    
    # Tampering status distribution
    tampering_counts = db.session.query(
        Document.tampering_status,
        func.count(Document.id)
    ).filter(
        Document.tampering_status.isnot(None)
    ).group_by(Document.tampering_status).all()
    
    tampering_distribution = [
        {'status': status or 'not_analyzed', 'count': count}
        for status, count in tampering_counts
    ]
    
    return jsonify({
        'success': True,
        'chart_data': {
            'documents_by_type': documents_by_type,
            'documents_over_time': daily_counts,
            'confidence_distribution': confidence_distribution,
            'tampering_distribution': tampering_distribution
        }
    }), 200


@dashboard_bp.route('/dashboard/recent', methods=['GET'])
def get_recent_documents():
    """
    Get recently processed documents
    GET /api/dashboard/recent
    """
    recent = Document.query.order_by(
        Document.upload_timestamp.desc()
    ).limit(10).all()
    
    documents = [{
        'id': doc.id,
        'filename': doc.original_filename,
        'document_type': doc.document_type,
        'classification_confidence': doc.classification_confidence,
        'processing_status': doc.processing_status,
        'upload_timestamp': doc.upload_timestamp.isoformat() if doc.upload_timestamp else None,
        'tampering_status': doc.tampering_status
    } for doc in recent]
    
    return jsonify({
        'success': True,
        'recent_documents': documents
    }), 200


@dashboard_bp.route('/dashboard/processing-metrics', methods=['GET'])
def get_processing_metrics():
    """
    Get processing performance metrics
    GET /api/dashboard/processing-metrics
    """
    # Average processing time by document type
    avg_time_by_type = db.session.query(
        Document.document_type,
        func.avg(Document.processing_time_ms)
    ).filter(
        Document.processing_time_ms.isnot(None)
    ).group_by(Document.document_type).all()
    
    time_by_type = {
        doc_type or 'unknown': round(avg_time or 0, 0)
        for doc_type, avg_time in avg_time_by_type
    }
    
    # Success rate
    total_processed = Document.query.filter(
        Document.processing_status.in_(['completed', 'failed'])
    ).count()
    
    successful = Document.query.filter(
        Document.processing_status == 'completed'
    ).count()
    
    success_rate = (successful / total_processed * 100) if total_processed > 0 else 0
    
    # Fields extraction stats
    total_fields = ExtractedField.query.count()
    high_confidence_fields = ExtractedField.query.filter(
        ExtractedField.confidence_score >= 0.85
    ).count()
    
    return jsonify({
        'success': True,
        'metrics': {
            'average_time_by_type': time_by_type,
            'success_rate': round(success_rate, 1),
            'total_documents_processed': total_processed,
            'successful_extractions': successful,
            'total_fields_extracted': total_fields,
            'high_confidence_fields': high_confidence_fields,
            'high_confidence_percentage': round(high_confidence_fields / total_fields * 100, 1) if total_fields > 0 else 0
        }
    }), 200
