import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { FiCpu, FiCheck, FiShield, FiUser, FiFileText, FiGrid } from 'react-icons/fi';
import { GlassCard } from '../components/common';
import { getDocumentImage } from '../services/api';
import './ProcessingPage.css';

const STEPS = [
  { id: 'preprocessing', label: 'Image Enhancement', desc: 'Optimizing image quality', icon: FiFileText },
  { id: 'ocr', label: 'Text Extraction', desc: 'AI reading document content', icon: FiCpu },
  { id: 'classification', label: 'Document Classification', desc: 'Identifying document type', icon: FiGrid },
  { id: 'extraction', label: 'Field Extraction', desc: 'Extracting structured data', icon: FiFileText },
  { id: 'face', label: 'Face Detection', desc: 'Detecting photo on document', icon: FiUser },
  { id: 'security', label: 'Security Analysis', desc: 'Checking for tampering', icon: FiShield },
];

const ProcessingPage = () => {
  const { documentId } = useParams();
  const navigate = useNavigate();
  const [status, setStatus] = useState('processing');
  const [progress, setProgress] = useState(0);
  const [currentStep, setCurrentStep] = useState('');
  const [imageError, setImageError] = useState(false);

  useEffect(() => {
    let stepIndex = 0;
    const totalDuration = 3000; // 3 seconds total
    const stepDuration = totalDuration / STEPS.length;

    // Start progress immediately
    setCurrentStep(STEPS[0].id);
    setProgress(10);

    const interval = setInterval(() => {
      stepIndex++;
      if (stepIndex >= STEPS.length) {
        setStatus('completed');
        setProgress(100);
        clearInterval(interval);
        setTimeout(() => {
          navigate(`/results/${documentId}`);
        }, 500);
      } else {
        setCurrentStep(STEPS[stepIndex].id);
        setProgress(((stepIndex + 1) / STEPS.length) * 100);
      }
    }, stepDuration);

    return () => clearInterval(interval);
  }, [documentId, navigate]);

  const getStepStatus = (stepId) => {
    const stepIndex = STEPS.findIndex(s => s.id === stepId);
    const currentIndex = STEPS.findIndex(s => s.id === currentStep);
    
    if (stepIndex < currentIndex) return 'completed';
    if (stepIndex === currentIndex) return 'active';
    return 'pending';
  };

  return (
    <div className="processing-page">
      <div className="processing-container">
        {/* AI Active Badge */}
        <motion.div 
          className="ai-active-badge"
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
        >
          <span className="pulse-dot"></span>
          <FiCpu className="ai-icon" />
          <span>AI Active</span>
        </motion.div>

        <div className="processing-grid">
          {/* Left: Document Preview */}
          <motion.div 
            className="preview-section"
            initial={{ opacity: 0, x: -30 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.1 }}
          >
            <GlassCard className="preview-card">
              <div className="preview-header">
                <h3>Document Preview</h3>
                <span className="doc-id">ID: {documentId}</span>
              </div>
              <div className="preview-wrapper">
                {!imageError ? (
                  <img 
                    src={getDocumentImage(documentId)} 
                    alt="Document"
                    className="document-thumbnail"
                    onError={() => setImageError(true)}
                  />
                ) : (
                  <div className="document-placeholder">
                    <FiFileText />
                    <span>Document</span>
                  </div>
                )}
                <div className="scan-effect">
                  <motion.div 
                    className="scan-line"
                    animate={{ y: ['0%', '100%'] }}
                    transition={{ duration: 1.5, repeat: Infinity, ease: 'linear' }}
                  />
                </div>
              </div>
            </GlassCard>
          </motion.div>

          {/* Right: Processing Status */}
          <motion.div 
            className="status-section"
            initial={{ opacity: 0, x: 30 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.2 }}
          >
            <GlassCard className="status-card">
              <div className="status-header">
                <h2>
                  {status === 'completed' ? 'Analysis Complete!' : 
                   status === 'failed' ? 'Processing Failed' : 
                   'Analyzing Document...'}
                </h2>
                <p>
                  {status === 'completed' ? 'Redirecting to results...' :
                   'Our AI is extracting and validating your document'}
                </p>
              </div>

              {/* Progress Bar */}
              <div className="progress-section">
                <div className="progress-header">
                  <span className="progress-label">Overall Progress</span>
                  <span className="progress-value">{Math.round(progress)}%</span>
                </div>
                <div className="progress-bar">
                  <motion.div 
                    className="progress-fill"
                    initial={{ width: 0 }}
                    animate={{ width: `${progress}%` }}
                    transition={{ duration: 0.3 }}
                  />
                </div>
              </div>

              {/* Steps List */}
              <div className="steps-section">
                {STEPS.map((step, index) => {
                  const stepStatus = getStepStatus(step.id);
                  const StepIcon = step.icon;
                  return (
                    <motion.div
                      key={step.id}
                      className={`step-item step-item--${stepStatus}`}
                      initial={{ opacity: 0, x: -20 }}
                      animate={{ opacity: 1, x: 0 }}
                      transition={{ delay: 0.3 + index * 0.08 }}
                    >
                      <div className="step-indicator">
                        {stepStatus === 'completed' ? (
                          <FiCheck />
                        ) : stepStatus === 'active' ? (
                          <div className="step-spinner" />
                        ) : (
                          <StepIcon />
                        )}
                      </div>
                      <div className="step-content">
                        <span className="step-label">{step.label}</span>
                        <span className="step-desc">{step.desc}</span>
                      </div>
                      {stepStatus === 'active' && (
                        <span className="step-badge">Processing</span>
                      )}
                    </motion.div>
                  );
                })}
              </div>
            </GlassCard>
          </motion.div>
        </div>

        {/* Bottom Info */}
        <motion.div 
          className="info-section"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.5 }}
        >
          <div className="info-item">
            <FiShield />
            <span>Tampering Detection</span>
          </div>
          <div className="info-item">
            <FiUser />
            <span>Face Recognition</span>
          </div>
          <div className="info-item">
            <FiGrid />
            <span>QR Validation</span>
          </div>
          <div className="info-item">
            <FiCpu />
            <span>AI Verification</span>
          </div>
        </motion.div>
      </div>
    </div>
  );
};

export default ProcessingPage;
