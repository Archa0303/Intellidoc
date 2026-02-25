import React, { useState, useEffect } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import { GlassCard, AnimatedButton, LoadingSpinner } from '../components/common';
import { ConfidenceMeter, ExtractedField, ExtractedFieldGroup, ConfidenceHeatmap } from '../components/results';
import { getResults, getDocumentImage, exportDocument } from '../services/api';
import './ResultsPage.css';

const ResultsPage = () => {
  const { documentId } = useParams();
  const navigate = useNavigate();
  const [results, setResults] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [activeTab, setActiveTab] = useState('extraction');

  useEffect(() => {
    const fetchResults = async () => {
      try {
        const data = await getResults(documentId);
        setResults(data);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };

    fetchResults();
  }, [documentId]);

  const handleExport = (format) => {
    window.open(exportDocument(documentId, format), '_blank');
  };

  if (loading) {
    return (
      <div className="results-page">
        <LoadingSpinner fullScreen variant="ai" text="Loading results..." />
      </div>
    );
  }

  if (error) {
    return (
      <div className="results-page">
        <div className="error-container">
          <GlassCard className="error-card">
            <div className="error-icon">
              <svg viewBox="0 0 24 24" fill="none">
                <path d="M12 9V13M12 17H12.01M21 12C21 16.9706 16.9706 21 12 21C7.02944 21 3 16.9706 3 12C3 7.02944 7.02944 3 12 3C16.9706 3 21 7.02944 21 12Z" stroke="currentColor" strokeWidth="2"/>
              </svg>
            </div>
            <h2>Error Loading Results</h2>
            <p>{error}</p>
            <AnimatedButton variant="primary" onClick={() => navigate('/')}>
              Back to Home
            </AnimatedButton>
          </GlassCard>
        </div>
      </div>
    );
  }

  const { document, extraction, validation } = results || {};
  const comprehensiveScore = results?.comprehensive_score || null;

  return (
    <div className="results-page">
      <div className="results-container">
        {/* Header */}
        <motion.div 
          className="results-header"
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
        >
          <div className="header-content">
            <h1 className="results-title">Extraction Results</h1>
            <p className="results-subtitle">
              Document processed successfully. Review the extracted information below.
            </p>
          </div>
          <div className="header-actions">
            <AnimatedButton 
              variant="secondary" 
              size="sm"
              onClick={() => handleExport('json')}
              icon={
                <svg viewBox="0 0 24 24" fill="none">
                  <path d="M21 15V19C21 19.5304 20.7893 20.0391 20.4142 20.4142C20.0391 20.7893 19.5304 21 19 21H5C4.46957 21 3.96086 20.7893 3.58579 20.4142C3.21071 20.0391 3 19.5304 3 19V15M7 10L12 15M12 15L17 10M12 15V3" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                </svg>
              }
            >
              Export JSON
            </AnimatedButton>
            <Link to={`/security/${documentId}`}>
              <AnimatedButton 
                variant="outline" 
                size="sm"
                icon={
                  <svg viewBox="0 0 24 24" fill="none">
                    <path d="M9 12L11 14L15 10M20.6179 5.98434C20.4132 5.99472 20.2072 5.99997 20 5.99997C16.9265 5.99997 14.123 4.84453 11.9999 2.94434C9.87691 4.84446 7.07339 5.99985 4 5.99985C3.79277 5.99985 3.58678 5.9946 3.38213 5.98422C3.1327 6.94783 3 7.95842 3 9.00001C3 14.5915 6.82432 19.2898 12 20.622C17.1757 19.2898 21 14.5915 21 9.00001C21 7.95847 20.8673 6.94791 20.6179 5.98434Z" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                  </svg>
                }
              >
                Security Report
              </AnimatedButton>
            </Link>
          </div>
        </motion.div>

        <div className="results-grid">
          {/* Left Column - Document Preview & Confidence */}
          <motion.div 
            className="results-sidebar"
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.1 }}
          >
            {/* Document Preview */}
            <GlassCard className="preview-card">
              <div className="preview-header">
                <h3>Document</h3>
                <span className={`doc-type-badge doc-type-badge--${document?.document_type}`}>
                  {document?.document_type?.replace('_', ' ') || 'Unknown'}
                </span>
              </div>
              <div className="preview-image-container">
                <img 
                  src={getDocumentImage(documentId)} 
                  alt="Document"
                  className="preview-image"
                />
              </div>
              <div className="preview-meta">
                <div className="meta-item">
                  <span className="meta-label">Filename</span>
                  <span className="meta-value">{document?.original_filename}</span>
                </div>
                <div className="meta-item">
                  <span className="meta-label">Processed</span>
                  <span className="meta-value">
                    {new Date(document?.updated_at).toLocaleString()}
                  </span>
                </div>
              </div>
            </GlassCard>

            {/* Confidence Score */}
            <GlassCard className="confidence-card">
              <h3>Overall Confidence</h3>
              <ConfidenceMeter 
                value={validation?.overall_confidence || extraction?.overall_confidence || 0} 
                size="lg"
              />
            </GlassCard>
          </motion.div>

          {/* Right Column - Extracted Data */}
          <motion.div 
            className="results-main"
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.2 }}
          >
            {/* Tabs */}
            <div className="results-tabs">
              <button 
                className={`tab-button ${activeTab === 'extraction' ? 'active' : ''}`}
                onClick={() => setActiveTab('extraction')}
              >
                Extracted Fields
              </button>
              <button 
                className={`tab-button ${activeTab === 'confidence' ? 'active' : ''}`}
                onClick={() => setActiveTab('confidence')}
              >
                Confidence Heatmap
              </button>
              <button 
                className={`tab-button ${activeTab === 'raw' ? 'active' : ''}`}
                onClick={() => setActiveTab('raw')}
              >
                Raw OCR Text
              </button>
            </div>

            {/* Tab Content */}
            <GlassCard className="data-card">
              {activeTab === 'extraction' ? (
                <div className="extracted-fields">
                  {extraction?.fields && Object.keys(extraction.fields).length > 0 ? (
                    <>
                      <div className="fields-table-header">
                        <span>Field</span>
                        <span>Value</span>
                        <span>Confidence</span>
                        <span></span>
                      </div>
                      <ExtractedFieldGroup>
                        {Object.entries(extraction.fields).map(([key, fieldData]) => (
                          <ExtractedField
                            key={key}
                            field={key}
                            value={typeof fieldData === 'object' ? fieldData.value : fieldData}
                            confidence={typeof fieldData === 'object' ? fieldData.confidence : null}
                            isValid={validation?.field_validations?.[key]?.valid}
                          />
                        ))}
                      </ExtractedFieldGroup>
                    </>
                  ) : (
                    <div className="no-data">
                      <svg viewBox="0 0 24 24" fill="none">
                        <path d="M9 12H15M21 12C21 16.9706 16.9706 21 12 21C7.02944 21 3 16.9706 3 12C3 7.02944 7.02944 3 12 3C16.9706 3 21 7.02944 21 12Z" stroke="currentColor" strokeWidth="2"/>
                      </svg>
                      <p>No fields could be extracted from this document</p>
                    </div>
                  )}
                </div>
              ) : activeTab === 'confidence' ? (
                <div className="confidence-heatmap-container">
                  {comprehensiveScore ? (
                    <ConfidenceHeatmap 
                      data={comprehensiveScore}
                      showManualReviewAlert={true}
                    />
                  ) : (
                    <div className="no-data">
                      <svg viewBox="0 0 24 24" fill="none">
                        <path d="M9 12H15M21 12C21 16.9706 16.9706 21 12 21C7.02944 21 3 16.9706 3 12C3 7.02944 7.02944 3 12 3C16.9706 3 21 7.02944 21 12Z" stroke="currentColor" strokeWidth="2"/>
                      </svg>
                      <p>Confidence analysis not available for this document</p>
                    </div>
                  )}
                </div>
              ) : (
                <div className="raw-text-container">
                  <pre className="raw-text">
                    {extraction?.raw_text || 'No text extracted'}
                  </pre>
                </div>
              )}
            </GlassCard>

            {/* Validation Summary */}
            {validation && (
              <GlassCard className="validation-card">
                <h3>Validation Summary</h3>
                <div className="validation-grid">
                  <div className={`validation-item validation-item--${validation.confidence_level}`}>
                    <span className="validation-label">Confidence Level</span>
                    <span className="validation-value">{validation.confidence_level}</span>
                  </div>
                  <div className="validation-item">
                    <span className="validation-label">Fields Validated</span>
                    <span className="validation-value">
                      {validation.field_validations ? Object.keys(validation.field_validations).length : 0}
                    </span>
                  </div>
                </div>
              </GlassCard>
            )}
          </motion.div>
        </div>

        {/* Actions */}
        <motion.div 
          className="results-actions"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.4 }}
        >
          <AnimatedButton variant="secondary" onClick={() => navigate('/')}>
            Process Another Document
          </AnimatedButton>
        </motion.div>
      </div>
    </div>
  );
};

export default ResultsPage;
