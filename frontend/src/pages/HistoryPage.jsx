import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import { GlassCard, AnimatedButton, LoadingSpinner } from '../components/common';
import { getDocuments, deleteDocument, getDocumentImage } from '../services/api';
import './HistoryPage.css';

const HistoryPage = () => {
  const [documents, setDocuments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [filter, setFilter] = useState('all');
  const [deleteId, setDeleteId] = useState(null);

  useEffect(() => {
    fetchDocuments();
  }, [page, filter]);

  const fetchDocuments = async () => {
    setLoading(true);
    try {
      const params = filter === 'all' ? null : filter;
      const response = await getDocuments(page, 12, params);
      setDocuments(response.documents || []);
      setTotalPages(response.pagination?.total_pages || 1);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (docId) => {
    try {
      await deleteDocument(docId);
      setDocuments(documents.filter(d => d.id !== docId));
      setDeleteId(null);
    } catch (err) {
      setError(err.message);
    }
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'completed': return 'success';
      case 'processing': return 'warning';
      case 'failed': return 'danger';
      default: return 'neutral';
    }
  };

  const getConfidenceLevel = (confidence) => {
    if (confidence >= 80) return 'high';
    if (confidence >= 50) return 'medium';
    return 'low';
  };

  const filters = [
    { id: 'all', label: 'All' },
    { id: 'aadhaar', label: 'Aadhaar' },
    { id: 'pan', label: 'PAN' },
    { id: 'passport', label: 'Passport' },
    { id: 'certificate', label: 'Certificate' },
    { id: 'resume', label: 'Resume' },
  ];

  return (
    <div className="history-page">
      <div className="history-container">
        {/* Header */}
        <motion.div 
          className="history-header"
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
        >
          <div className="header-content">
            <h1 className="history-title">Document History</h1>
            <p className="history-subtitle">View and manage your processed documents</p>
          </div>
          <Link to="/">
            <AnimatedButton variant="primary" icon={
              <svg viewBox="0 0 24 24" fill="none">
                <path d="M12 5V19M5 12H19" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/>
              </svg>
            }>
              New Document
            </AnimatedButton>
          </Link>
        </motion.div>

        {/* Filters */}
        <motion.div 
          className="filter-section"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.1 }}
        >
          <div className="filter-tabs">
            {filters.map((f) => (
              <button
                key={f.id}
                className={`filter-tab ${filter === f.id ? 'active' : ''}`}
                onClick={() => { setFilter(f.id); setPage(1); }}
              >
                {f.label}
              </button>
            ))}
          </div>
        </motion.div>

        {/* Content */}
        {loading ? (
          <div className="loading-container">
            <LoadingSpinner size="lg" text="Loading documents..." />
          </div>
        ) : error ? (
          <GlassCard className="error-state">
            <p>{error}</p>
            <AnimatedButton variant="secondary" onClick={fetchDocuments}>
              Retry
            </AnimatedButton>
          </GlassCard>
        ) : documents.length === 0 ? (
          <motion.div 
            className="empty-state"
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
          >
            <GlassCard className="empty-card">
              <div className="empty-icon">
                <svg viewBox="0 0 24 24" fill="none">
                  <path d="M9 12H15M9 16H15M17 21H7C5.89543 21 5 20.1046 5 19V5C5 3.89543 5.89543 3 7 3H12.5858C12.851 3 13.1054 3.10536 13.2929 3.29289L18.7071 8.70711C18.8946 8.89464 19 9.149 19 9.41421V19C19 20.1046 18.1046 21 17 21Z" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/>
                </svg>
              </div>
              <h3>No Documents Found</h3>
              <p>Start by uploading your first document</p>
              <Link to="/">
                <AnimatedButton variant="primary">Upload Document</AnimatedButton>
              </Link>
            </GlassCard>
          </motion.div>
        ) : (
          <>
            <motion.div 
              className="documents-grid"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.2 }}
            >
              {documents.map((doc, index) => (
                <motion.div
                  key={doc.id}
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.05 * index }}
                >
                  <GlassCard className="document-card" hover>
                    <div className="card-thumbnail">
                      <img 
                        src={getDocumentImage(doc.id)} 
                        alt={doc.filename}
                        onError={(e) => {
                          e.target.style.display = 'none';
                        }}
                      />
                      <span className={`status-badge status-badge--${getStatusColor(doc.processing_status)}`}>
                        {doc.processing_status}
                      </span>
                    </div>
                    
                    <div className="card-content">
                      <div className="card-header">
                        <span className={`type-badge type-badge--${doc.document_type}`}>
                          {doc.document_type?.replace('_', ' ')}
                        </span>
                        {doc.classification_confidence && (
                          <span className={`confidence-badge confidence-badge--${getConfidenceLevel(doc.classification_confidence * 100)}`}>
                            {Math.round(doc.classification_confidence * 100)}%
                          </span>
                        )}
                      </div>
                      
                      <h4 className="card-title" title={doc.filename}>
                        {doc.filename}
                      </h4>
                      
                      <p className="card-date">
                        {new Date(doc.upload_timestamp).toLocaleDateString('en-US', {
                          year: 'numeric',
                          month: 'short',
                          day: 'numeric',
                          hour: '2-digit',
                          minute: '2-digit'
                        })}
                      </p>
                    </div>
                    
                    <div className="card-actions">
                      <Link to={`/results/${doc.id}`} className="action-link">
                        <svg viewBox="0 0 24 24" fill="none">
                          <path d="M15 12C15 13.6569 13.6569 15 12 15C10.3431 15 9 13.6569 9 12C9 10.3431 10.3431 9 12 9C13.6569 9 15 10.3431 15 12Z" stroke="currentColor" strokeWidth="2"/>
                          <path d="M2.45825 12C3.73253 7.94288 7.52281 5 12.0004 5C16.4781 5 20.2684 7.94291 21.5426 12C20.2684 16.0571 16.4781 19 12.0005 19C7.52281 19 3.73251 16.0571 2.45825 12Z" stroke="currentColor" strokeWidth="2"/>
                        </svg>
                        View
                      </Link>
                      <button 
                        className="action-button action-button--delete"
                        onClick={() => setDeleteId(doc.id)}
                      >
                        <svg viewBox="0 0 24 24" fill="none">
                          <path d="M19 7L18.1327 19.1425C18.0579 20.1891 17.187 21 16.1378 21H7.86224C6.81296 21 5.94208 20.1891 5.86732 19.1425L5 7M10 11V17M14 11V17M15 7V4C15 3.44772 14.5523 3 14 3H10C9.44772 3 9 3.44772 9 4V7M4 7H20" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                        </svg>
                      </button>
                    </div>
                  </GlassCard>
                </motion.div>
              ))}
            </motion.div>

            {/* Pagination */}
            {totalPages > 1 && (
              <div className="pagination">
                <button
                  className="page-button"
                  disabled={page === 1}
                  onClick={() => setPage(p => p - 1)}
                >
                  <svg viewBox="0 0 24 24" fill="none">
                    <path d="M15 18L9 12L15 6" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                  </svg>
                </button>
                <span className="page-info">
                  Page {page} of {totalPages}
                </span>
                <button
                  className="page-button"
                  disabled={page === totalPages}
                  onClick={() => setPage(p => p + 1)}
                >
                  <svg viewBox="0 0 24 24" fill="none">
                    <path d="M9 18L15 12L9 6" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                  </svg>
                </button>
              </div>
            )}
          </>
        )}

        {/* Delete Confirmation Modal */}
        {deleteId && (
          <div className="modal-overlay" onClick={() => setDeleteId(null)}>
            <motion.div 
              className="delete-modal glass"
              onClick={(e) => e.stopPropagation()}
              initial={{ opacity: 0, scale: 0.9 }}
              animate={{ opacity: 1, scale: 1 }}
            >
              <h3>Delete Document?</h3>
              <p>This action cannot be undone. The document and all associated data will be permanently removed.</p>
              <div className="modal-actions">
                <AnimatedButton variant="secondary" onClick={() => setDeleteId(null)}>
                  Cancel
                </AnimatedButton>
                <AnimatedButton variant="danger" onClick={() => handleDelete(deleteId)}>
                  Delete
                </AnimatedButton>
              </div>
            </motion.div>
          </div>
        )}
      </div>
    </div>
  );
};

export default HistoryPage;
