import React, { useState, useCallback, useEffect } from 'react';
import { motion } from 'framer-motion';
import { useNavigate } from 'react-router-dom';
import { GlassCard, AnimatedButton, LoadingSpinner } from '../components/common';
import { DropZone
 } from '../components/upload';
import {
  startVerificationSession,
  uploadVerificationDocument,
  runVerification,
  setVerificationWorkflow,
} from '../services/api';
import './VerificationPage.css';

const VerificationPage = () => {
  const navigate = useNavigate();
  const [mode, setMode] = useState(null); // 'exam' or 'interview'
  const [sessionId, setSessionId] = useState(null);
  const [documents, setDocuments] = useState([]);
  const [isUploading, setIsUploading] = useState(false);
  const [isVerifying, setIsVerifying] = useState(false);
  const [verificationResult, setVerificationResult] = useState(null);
  const [error, setError] = useState(null);
  const [requirements, setRequirements] = useState(null);
  const [appliedWorkflow, setAppliedWorkflow] = useState(null);
  const [accessCode, setAccessCode] = useState(null);

  // Load saved workflow from localStorage
  useEffect(() => {
    const savedWorkflow = localStorage.getItem('intellidoc_workflow');
    if (savedWorkflow) {
      try {
        const parsed = JSON.parse(savedWorkflow);
        setAppliedWorkflow(parsed);
      } catch (e) {
        console.error('Failed to parse saved workflow:', e);
      }
    }
  }, []);

  const handleModeSelect = async (selectedMode) => {
    setMode(selectedMode);
    setError(null);
    
    try {
      // Include workflow steps if a custom workflow is applied
      const workflowSteps = appliedWorkflow?.steps || [];
      const response = await startVerificationSession(selectedMode, workflowSteps);
      setSessionId(response.session_id);
      setRequirements(response.requirements);
      
      // If workflow steps were provided, set them on the session
      if (workflowSteps.length > 0 && response.session_id) {
        try {
          await setVerificationWorkflow(response.session_id, workflowSteps);
        } catch (workflowErr) {
          console.warn('Could not set workflow:', workflowErr);
        }
      }
    } catch (err) {
      setError(err.message || 'Failed to start verification session');
    }
  };

  const handleFileSelect = useCallback(async (file, fileError) => {
    if (fileError) {
      setError(fileError);
      return;
    }
    
    if (!sessionId) {
      setError('No active verification session');
      return;
    }

    setIsUploading(true);
    setError(null);

    try {
      const response = await uploadVerificationDocument(sessionId, file);
      setDocuments(prev => [...prev, {
        id: response.document_id,
        name: file.name,
        type: response.document_type,
        confidence: response.classification_confidence
      }]);
    } catch (err) {
      setError(err.message || 'Failed to upload document');
    } finally {
      setIsUploading(false);
    }
  }, [sessionId]);

  // Handle multiple file uploads
  const handleFilesSelect = useCallback(async (files, filesError) => {
    if (filesError) {
      setError(filesError);
      return;
    }
    
    if (!sessionId) {
      setError('No active verification session');
      return;
    }

    setIsUploading(true);
    setError(null);

    try {
      // Upload files sequentially
      for (const file of files) {
        const response = await uploadVerificationDocument(sessionId, file);
        setDocuments(prev => [...prev, {
          id: response.document_id,
          name: file.name,
          type: response.document_type,
          confidence: response.classification_confidence
        }]);
      }
    } catch (err) {
      setError(err.message || 'Failed to upload documents');
    } finally {
      setIsUploading(false);
    }
  }, [sessionId]);

  const handleRemoveDocument = (docId) => {
    setDocuments(prev => prev.filter(d => d.id !== docId));
  };

  const handleVerify = async () => {
    if (documents.length === 0) {
      setError('Please upload at least one document');
      return;
    }

    setIsVerifying(true);
    setError(null);

    try {
      const result = await runVerification(sessionId);
      setVerificationResult(result);
      
      // Store access code for sensitive data access
      if (result.access_code) {
        setAccessCode(result.access_code);
      }
    } catch (err) {
      setError(err.message || 'Verification failed');
    } finally {
      setIsVerifying(false);
    }
  };

  const handleReset = () => {
    setMode(null);
    setSessionId(null);
    setDocuments([]);
    setVerificationResult(null);
    setError(null);
    setRequirements(null);
  };

  const getRiskColor = (level) => {
    switch (level) {
      case 'low': return '#10b981';
      case 'medium': return '#f59e0b';
      case 'high': return '#ef4444';
      case 'critical': return '#dc2626';
      default: return '#6b7280';
    }
  };

  const getScoreColor = (score) => {
    if (score >= 80) return '#10b981';
    if (score >= 60) return '#f59e0b';
    if (score >= 40) return '#ef4444';
    return '#dc2626';
  };

  // Mode Selection Screen
  if (!mode) {
    return (
      <div className="verification-page">
        <div className="verification-container">
          <motion.div
            className="hero-section"
            initial={{ opacity: 0, y: 30 }}
            animate={{ opacity: 1, y: 0 }}
          >
            <h1 className="hero-title">
              <span className="gradient-text">Document</span> Verification
            </h1>
            <p className="hero-subtitle">
              Verify identity documents for exams or interviews with AI-powered 
              cross-validation, deepfake detection, and tampering analysis.
            </p>
          </motion.div>

          <div className="mode-selection">
            <motion.div
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: 0.2 }}
            >
              <GlassCard 
                className="mode-card" 
                hover
                onClick={() => handleModeSelect('exam')}
              >
                <div className="mode-icon exam-icon">
                  <svg viewBox="0 0 24 24" fill="none">
                    <path d="M9 5H7C5.89543 5 5 5.89543 5 7V19C5 20.1046 5.89543 21 7 21H17C18.1046 21 19 20.1046 19 19V7C19 5.89543 18.1046 5 17 5H15M9 5C9 6.10457 9.89543 7 11 7H13C14.1046 7 15 6.10457 15 5M9 5C9 3.89543 9.89543 3 11 3H13C14.1046 3 15 3.89543 15 5M12 12H15M12 16H15M9 12H9.01M9 16H9.01" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/>
                  </svg>
                </div>
                <h3 className="mode-title">Exam Verification</h3>
                <p className="mode-description">
                  Verify admit card and ID proof for examination centers
                </p>
                <div className="mode-requirements">
                  <span>Required: Admit Card + ID Proof</span>
                </div>
              </GlassCard>
            </motion.div>

            <motion.div
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: 0.3 }}
            >
              <GlassCard 
                className="mode-card" 
                hover
                onClick={() => handleModeSelect('interview')}
              >
                <div className="mode-icon interview-icon">
                  <svg viewBox="0 0 24 24" fill="none">
                    <path d="M17 21V19C17 16.7909 15.2091 15 13 15H5C2.79086 15 1 16.7909 1 19V21M23 21V19C22.9986 17.1771 21.765 15.5857 20 15.13M16 3.13C17.7699 3.58317 19.0078 5.17799 19.0078 7.005C19.0078 8.83201 17.7699 10.4268 16 10.88M13 7C13 9.20914 11.2091 11 9 11C6.79086 11 5 9.20914 5 7C5 4.79086 6.79086 3 9 3C11.2091 3 13 4.79086 13 7Z" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                  </svg>
                </div>
                <h3 className="mode-title">Interview Verification</h3>
                <p className="mode-description">
                  Verify resume, certificates, and ID documents for interviews
                </p>
                <div className="mode-requirements">
                  <span>Required: Resume + ID Proof</span>
                </div>
              </GlassCard>
            </motion.div>
          </div>

          <motion.div 
            className="features-highlight"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.5 }}
          >
            <div className="feature-item">
              <span className="feature-check">&#10003;</span>
              <span>Cross-Document Validation</span>
            </div>
            <div className="feature-item">
              <span className="feature-check">&#10003;</span>
              <span>Deepfake Detection</span>
            </div>
            <div className="feature-item">
              <span className="feature-check">&#10003;</span>
              <span>Face Matching</span>
            </div>
            <div className="feature-item">
              <span className="feature-check">&#10003;</span>
              <span>Name/DOB Validation</span>
            </div>
          </motion.div>

          {/* Workflow Status Indicator */}
          {appliedWorkflow && (
            <motion.div
              className="workflow-indicator"
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.6 }}
            >
              <div className="workflow-badge">
                <span className="workflow-icon">&#9881;</span>
                <span>Custom Workflow: <strong>{appliedWorkflow.name}</strong></span>
                <span className="workflow-steps-count">({appliedWorkflow.steps?.length || 0} steps)</span>
              </div>
              <button 
                className="workflow-edit-btn"
                onClick={() => navigate('/workflow')}
              >
                Edit Workflow
              </button>
            </motion.div>
          )}
        </div>
      </div>
    );
  }

  // Verification Result Screen
  if (verificationResult) {
    const result = verificationResult.verification_result;
    const crossValidation = verificationResult.cross_validation;

    return (
      <div className="verification-page">
        <div className="verification-container">
          <motion.div
            className="result-header"
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
          >
            <div 
              className="result-score-circle"
              style={{ borderColor: getScoreColor(result.overall_score) }}
            >
              <span className="score-value">{result.overall_score}</span>
              <span className="score-label">Score</span>
            </div>
            <h2 className="result-status" style={{ color: getRiskColor(result.risk_level) }}>
              {result.verified ? 'VERIFIED' : 'REVIEW REQUIRED'}
            </h2>
            <p className="result-message">{result.recommendation}</p>
          </motion.div>

          <div className="result-grid">
            {/* Component Scores */}
            <GlassCard className="result-card">
              <h3 className="card-title">Component Scores</h3>
              <div className="scores-list">
                {Object.entries(result.component_scores || {}).map(([key, value]) => (
                  <div key={key} className="score-item">
                    <span className="score-name">{key.replace(/_/g, ' ')}</span>
                    <div className="score-bar-container">
                      <div 
                        className="score-bar"
                        style={{ 
                          width: `${value}%`,
                          backgroundColor: getScoreColor(value)
                        }}
                      />
                    </div>
                    <span className="score-value-small">{value}%</span>
                  </div>
                ))}
              </div>
            </GlassCard>

            {/* Cross Validation Results */}
            {crossValidation && (
              <GlassCard className="result-card">
                <h3 className="card-title">Cross-Validation</h3>
                <div className="validation-items">
                  <div className="validation-item">
                    <span className="validation-label">Name Match</span>
                    <span className={`validation-status ${crossValidation.name_validation?.match ? 'match' : 'mismatch'}`}>
                      {crossValidation.name_validation?.match ? 'Match' : 'Mismatch'}
                    </span>
                  </div>
                  <div className="validation-item">
                    <span className="validation-label">Face Match</span>
                    <span className={`validation-status ${crossValidation.face_validation?.match ? 'match' : 'mismatch'}`}>
                      {crossValidation.face_validation?.match ? 'Match' : 'Mismatch'}
                    </span>
                  </div>
                  <div className="validation-item">
                    <span className="validation-label">DOB Match</span>
                    <span className={`validation-status ${crossValidation.dob_validation?.match ? 'match' : 'mismatch'}`}>
                      {crossValidation.dob_validation?.match ? 'Match' : 'Mismatch'}
                    </span>
                  </div>
                </div>
              </GlassCard>
            )}

            {/* Flags */}
            {result.flags && result.flags.length > 0 && (
              <GlassCard className="result-card flags-card">
                <h3 className="card-title">Issues Detected</h3>
                <div className="flags-list">
                  {result.flags.map((flag, index) => (
                    <div key={index} className={`flag-item flag-${flag.severity}`}>
                      <span className="flag-severity">{flag.severity.toUpperCase()}</span>
                      <span className="flag-message">{flag.message}</span>
                    </div>
                  ))}
                </div>
              </GlassCard>
            )}

            {/* Documents Processed */}
            <GlassCard className="result-card">
              <h3 className="card-title">Documents Analyzed</h3>
              <div className="docs-list">
                {documents.map((doc, index) => (
                  <div key={index} className="doc-item">
                    <span className="doc-icon">&#128196;</span>
                    <span className="doc-name">{doc.name}</span>
                    <span className="doc-type">{doc.type}</span>
                  </div>
                ))}
              </div>
            </GlassCard>

            {/* Encryption & Access Code */}
            {verificationResult.encryption?.enabled && (
              <GlassCard className="result-card encryption-card">
                <h3 className="card-title">Data Protection</h3>
                <div className="encryption-info">
                  <div className="encryption-status">
                    <span className="lock-icon">&#128274;</span>
                    <span>Sensitive fields encrypted with AES-256</span>
                  </div>
                  {accessCode && (
                    <div className="access-code-section">
                      <span className="access-label">Access Code (valid 24hrs):</span>
                      <span className="access-code">{accessCode}</span>
                      <p className="access-hint">Use this code to reveal sensitive data like Aadhaar, PAN numbers</p>
                    </div>
                  )}
                </div>
              </GlassCard>
            )}
          </div>

          <div className="result-actions">
            <AnimatedButton variant="secondary" onClick={handleReset}>
              New Verification
            </AnimatedButton>
          </div>
        </div>
      </div>
    );
  }

  // Document Upload Screen
  return (
    <div className="verification-page">
      <div className="verification-container">
        <motion.div
          className="upload-header"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
        >
          <button className="back-button" onClick={handleReset}>
            <svg viewBox="0 0 24 24" fill="none">
              <path d="M19 12H5M5 12L12 19M5 12L12 5" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
            </svg>
            Back
          </button>
          <h2 className="upload-title">
            {mode === 'exam' ? 'Exam' : 'Interview'} Verification
          </h2>
          <p className="upload-subtitle">
            Upload your documents for verification
          </p>
        </motion.div>

        {requirements && (
          <motion.div 
            className="requirements-banner"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
          >
            <div className="req-section">
              <span className="req-label">Required:</span>
              {requirements.required.map(req => (
                <span key={req} className="req-item required">{req.replace(/_/g, ' ')}</span>
              ))}
            </div>
            <div className="req-section">
              <span className="req-label">Optional:</span>
              {requirements.optional.map(req => (
                <span key={req} className="req-item optional">{req.replace(/_/g, ' ')}</span>
              ))}
            </div>
          </motion.div>
        )}

        <div className="upload-section">
          <GlassCard className="upload-card">
            <DropZone 
              onFileSelect={handleFileSelect}
              onFilesSelect={handleFilesSelect}
              multiple={true}
              disabled={isUploading}
            />
            <p className="upload-hint">You can upload multiple documents at once for cross-validation</p>
          </GlassCard>
        </div>

        {error && (
          <motion.div 
            className="error-message"
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
          >
            <svg viewBox="0 0 24 24" fill="none">
              <path d="M12 9V13M12 17H12.01M21 12C21 16.9706 16.9706 21 12 21C7.02944 21 3 16.9706 3 12C3 7.02944 7.02944 3 12 3C16.9706 3 21 7.02944 21 12Z" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/>
            </svg>
            <span>{error}</span>
          </motion.div>
        )}

        {documents.length > 0 && (
          <motion.div
            className="documents-list"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
          >
            <h3 className="list-title">Uploaded Documents ({documents.length})</h3>
            <div className="docs-grid">
              {documents.map((doc) => (
                <div key={doc.id} className="document-item">
                  <div className="doc-info">
                    <span className="doc-icon">&#128196;</span>
                    <div className="doc-details">
                      <span className="doc-name">{doc.name}</span>
                      <span className="doc-type">
                        {doc.type} ({Math.round(doc.confidence * 100)}% confidence)
                      </span>
                    </div>
                  </div>
                  <button 
                    className="remove-btn"
                    onClick={() => handleRemoveDocument(doc.id)}
                  >
                    &times;
                  </button>
                </div>
              ))}
            </div>
          </motion.div>
        )}

        <motion.div 
          className="action-section"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.3 }}
        >
          <AnimatedButton
            variant="primary"
            size="lg"
            onClick={handleVerify}
            loading={isVerifying}
            disabled={documents.length === 0 || isVerifying}
          >
            {isVerifying ? 'Verifying...' : 'Start Verification'}
          </AnimatedButton>
        </motion.div>
      </div>

      {(isUploading || isVerifying) && (
        <LoadingSpinner 
          overlay 
          variant="ai" 
          size="lg" 
          text={isUploading ? 'Uploading document...' : 'Running AI verification...'}
        />
      )}
    </div>
  );
};

export default VerificationPage;
