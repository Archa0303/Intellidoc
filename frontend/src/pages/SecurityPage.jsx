import React, { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import { GlassCard, AnimatedButton, LoadingSpinner } from '../components/common';
import { TamperingIndicator, QRDataDisplay, FaceDetectionResult } from '../components/security';
import { 
  getSecurityReport, 
  getDocumentImage, 
  getElaImage, 
  getFaceImage 
} from '../services/api';
import './SecurityPage.css';

const SecurityPage = () => {
  const { documentId } = useParams();
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [activeSection, setActiveSection] = useState('tampering');

  useEffect(() => {
    const fetchReport = async () => {
      try {
        const data = await getSecurityReport(documentId);
        // API now returns data directly, not nested in 'report'
        setReport(data);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };

    fetchReport();
  }, [documentId]);

  if (loading) {
    return (
      <div className="security-page">
        <LoadingSpinner fullScreen variant="ai" text="Loading security report..." />
      </div>
    );
  }

  if (error) {
    return (
      <div className="security-page">
        <div className="error-container">
          <GlassCard className="error-card">
            <div className="error-icon">
              <svg viewBox="0 0 24 24" fill="none">
                <path d="M12 9V13M12 17H12.01M21 12C21 16.9706 16.9706 21 12 21C7.02944 21 3 16.9706 3 12C3 7.02944 7.02944 3 12 3C16.9706 3 21 7.02944 21 12Z" stroke="currentColor" strokeWidth="2"/>
              </svg>
            </div>
            <h2>Error Loading Report</h2>
            <p>{error}</p>
            <Link to={`/results/${documentId}`}>
              <AnimatedButton variant="primary">Back to Results</AnimatedButton>
            </Link>
          </GlassCard>
        </div>
      </div>
    );
  }

  const { tampering, qr_data, face_detection, document } = report || {};

  const securityScore = calculateSecurityScore(tampering, qr_data, face_detection);

  const sections = [
    { id: 'tampering', label: 'Tampering Analysis', icon: '🔍' },
    { id: 'qr', label: 'QR Validation', icon: '📱' },
    { id: 'face', label: 'Face Detection', icon: '👤' },
  ];

  return (
    <div className="security-page">
      <div className="security-container">
        {/* Header */}
        <motion.div 
          className="security-header"
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
        >
          <div className="header-content">
            <Link to={`/results/${documentId}`} className="back-link">
              <svg viewBox="0 0 24 24" fill="none">
                <path d="M19 12H5M5 12L12 19M5 12L12 5" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
              </svg>
              Back to Results
            </Link>
            <h1 className="security-title">Security Analysis Report</h1>
            <p className="security-subtitle">
              Comprehensive security verification for your document
            </p>
          </div>
        </motion.div>

        <div className="security-grid">
          {/* Sidebar */}
          <motion.div 
            className="security-sidebar"
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.1 }}
          >
            {/* Document Info */}
            <GlassCard className="doc-info-card">
              <div className="doc-thumbnail">
                <img 
                  src={getDocumentImage(documentId)} 
                  alt="Document"
                />
              </div>
              <div className="doc-details">
                <span className="doc-type">{document?.document_type?.replace('_', ' ')}</span>
                <span className="doc-name">{document?.original_filename}</span>
              </div>
            </GlassCard>

            {/* Security Score */}
            <GlassCard className={`security-score-card security-score--${securityScore.level}`}>
              <h3>Security Score</h3>
              <div className="score-display">
                <span className="score-value">{securityScore.score}</span>
                <span className="score-max">/100</span>
              </div>
              <span className={`score-badge score-badge--${securityScore.level}`}>
                {securityScore.label}
              </span>
            </GlassCard>

            {/* Navigation */}
            <div className="section-nav">
              {sections.map((section) => (
                <button
                  key={section.id}
                  className={`nav-item ${activeSection === section.id ? 'active' : ''}`}
                  onClick={() => setActiveSection(section.id)}
                >
                  <span className="nav-icon">{section.icon}</span>
                  <span className="nav-label">{section.label}</span>
                </button>
              ))}
            </div>
          </motion.div>

          {/* Main Content */}
          <motion.div 
            className="security-main"
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.2 }}
          >
            {activeSection === 'tampering' && (
              <div className="section-content">
                <h2 className="section-title">
                  <span className="section-icon">🔍</span>
                  Tampering Detection
                </h2>
                <p className="section-description">
                  Error Level Analysis (ELA) examines compression artifacts to detect potential image manipulation.
                </p>
                <TamperingIndicator
                  status={tampering?.status || 'unknown'}
                  score={tampering?.tampering_score || 0}
                  details={tampering?.details}
                  elaImageUrl={tampering?.analyzed ? getElaImage(documentId) : null}
                />
              </div>
            )}

            {activeSection === 'qr' && (
              <div className="section-content">
                <h2 className="section-title">
                  <span className="section-icon">📱</span>
                  QR Code Validation
                </h2>
                <p className="section-description">
                  Extracts and validates QR code data against OCR-extracted information.
                </p>
                <QRDataDisplay
                  qrData={qr_data}
                  matchStatus={qr_data?.validation}
                />
              </div>
            )}

            {activeSection === 'face' && (
              <div className="section-content">
                <h2 className="section-title">
                  <span className="section-icon">👤</span>
                  Face Detection
                </h2>
                <p className="section-description">
                  Detects and extracts passport photos from ID documents for verification.
                </p>
                <FaceDetectionResult
                  faces={face_detection?.faces}
                  extractedFaceUrl={face_detection?.faces?.length > 0 ? getFaceImage(documentId) : null}
                  quality={face_detection?.quality}
                />
              </div>
            )}
          </motion.div>
        </div>
      </div>
    </div>
  );
};

const calculateSecurityScore = (tampering, qrData, faceDetection) => {
  let score = 100;
  
  // Tampering penalty
  if (tampering?.status === 'tampered') score -= 50;
  else if (tampering?.status === 'suspicious') score -= 25;
  
  // QR validation bonus/penalty
  if (qrData?.found) {
    if (qrData?.validation?.overall === 'mismatch') score -= 20;
    else if (qrData?.validation?.overall === 'match') score += 0;
  }
  
  // Ensure score is between 0-100
  score = Math.max(0, Math.min(100, score));
  
  let level, label;
  if (score >= 80) {
    level = 'high';
    label = 'Secure';
  } else if (score >= 50) {
    level = 'medium';
    label = 'Review Needed';
  } else {
    level = 'low';
    label = 'Security Risk';
  }
  
  return { score, level, label };
};

export default SecurityPage;
