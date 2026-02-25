import React, { useState, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { 
  FiUploadCloud, FiShield, FiUsers, FiCheckCircle, 
  FiLock, FiZap, FiGrid, FiFileText, FiCamera,
  FiArrowRight, FiCpu
} from 'react-icons/fi';
import { DropZone, FilePreview, DocumentTypeSelector } from '../components/upload';
import { LoadingSpinner } from '../components/common';
import { uploadDocument, processDocument } from '../services/api';
import './HomePage.css';

const HomePage = () => {
  const navigate = useNavigate();
  const [file, setFile] = useState(null);
  const [documentType, setDocumentType] = useState('auto');
  const [error, setError] = useState(null);
  const [isUploading, setIsUploading] = useState(false);

  const handleFileSelect = useCallback((selectedFile, fileError) => {
    if (fileError) {
      setError(fileError);
      setFile(null);
      return;
    }
    setError(null);
    setFile(selectedFile);
  }, []);

  const handleRemoveFile = useCallback(() => {
    setFile(null);
    setError(null);
  }, []);

  const handleProcess = async () => {
    if (!file) return;

    setIsUploading(true);
    setError(null);

    try {
      const uploadResponse = await uploadDocument(file, documentType);
      const documentId = uploadResponse.document_id;
      await processDocument(documentId);
      navigate(`/processing/${documentId}`);
    } catch (err) {
      setError(err.message || 'Failed to upload document');
      setIsUploading(false);
    }
  };

  const stats = [
    { value: '99.5%', label: 'Accuracy Rate' },
    { value: '<2s', label: 'Processing Time' },
    { value: '10+', label: 'Document Types' },
    { value: 'AES-256', label: 'Encryption' }
  ];

  const features = [
    {
      icon: <FiCpu />,
      title: 'AI-Powered OCR',
      description: 'Advanced text extraction with machine learning for maximum accuracy'
    },
    {
      icon: <FiShield />,
      title: 'Tampering Detection',
      description: 'Error Level Analysis (ELA) to detect document manipulation'
    },
    {
      icon: <FiUsers />,
      title: 'Face Matching',
      description: 'Cross-validate identity photos across multiple documents'
    },
    {
      icon: <FiCheckCircle />,
      title: 'Cross-Validation',
      description: 'Match names, DOB, and IDs across document sets'
    },
    {
      icon: <FiLock />,
      title: 'Encrypted Storage',
      description: 'AES-256 encryption for all sensitive extracted data'
    },
    {
      icon: <FiGrid />,
      title: 'QR Verification',
      description: 'Validate QR codes against extracted document data'
    }
  ];

  const documentTypes = [
    { name: 'Aadhaar Card', icon: <FiFileText /> },
    { name: 'PAN Card', icon: <FiFileText /> },
    { name: 'Passport', icon: <FiFileText /> },
    { name: 'Driving License', icon: <FiFileText /> },
    { name: 'Voter ID', icon: <FiFileText /> },
    { name: 'Certificates', icon: <FiFileText /> },
    { name: 'Resume/CV', icon: <FiFileText /> },
    { name: 'Admit Card', icon: <FiFileText /> },
    { name: 'Experience Letter', icon: <FiFileText /> },
    { name: 'Marksheet', icon: <FiFileText /> }
  ];

  return (
    <div className="home-page">
      {/* Hero Section */}
      <section className="hero-section">
        <div className="hero-content">
          <motion.div 
            className="hero-badge"
            initial={{ opacity: 0, y: -20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5 }}
          >
            <FiZap className="badge-icon" />
            <span>AI-Powered Document Intelligence</span>
          </motion.div>

          <motion.h1 
            className="hero-title"
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, delay: 0.1 }}
          >
            Verify Any Document with{' '}
            <span className="text-gradient">Artificial Intelligence</span>
          </motion.h1>

          <motion.p 
            className="hero-subtitle"
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, delay: 0.2 }}
          >
            Extract, validate, and cross-verify official documents using cutting-edge AI.
            Multi-document face matching, tampering detection, and encrypted data storage.
          </motion.p>

          <motion.div 
            className="hero-cta"
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, delay: 0.3 }}
          >
            <a href="#upload-section" className="btn btn-primary btn-lg">
              Start Verification
              <FiArrowRight />
            </a>
            <a href="#features" className="btn btn-secondary btn-lg">
              Learn More
            </a>
          </motion.div>

          {/* Stats */}
          <motion.div 
            className="hero-stats"
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, delay: 0.4 }}
          >
            {stats.map((stat, index) => (
              <div key={index} className="stat-item">
                <div className="stat-value">{stat.value}</div>
                <div className="stat-label">{stat.label}</div>
              </div>
            ))}
          </motion.div>
        </div>

        {/* Animated Background Elements */}
        <div className="hero-bg-elements">
          <div className="bg-glow bg-glow-1"></div>
          <div className="bg-glow bg-glow-2"></div>
          <div className="bg-grid"></div>
        </div>
      </section>

      {/* Upload Section */}
      <section id="upload-section" className="upload-section">
        <div className="container">
          <motion.div 
            className="section-header"
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
          >
            <h2>Upload Your Documents</h2>
            <p>Drag and drop or click to upload. We support multiple document formats.</p>
          </motion.div>

          <motion.div 
            className="upload-card glass-card"
            initial={{ opacity: 0, y: 30 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            transition={{ delay: 0.2 }}
          >
            {!file ? (
              <DropZone 
                onFileSelect={handleFileSelect}
                disabled={isUploading}
              />
            ) : (
              <div className="preview-container">
                <FilePreview 
                  file={file} 
                  onRemove={handleRemoveFile}
                />
                
                <DocumentTypeSelector
                  selected={documentType}
                  onChange={setDocumentType}
                  disabled={isUploading}
                />

                <button
                  className="btn btn-primary btn-lg process-btn"
                  onClick={handleProcess}
                  disabled={isUploading}
                >
                  {isUploading ? (
                    <>Processing...</>
                  ) : (
                    <>
                      <FiCpu /> Process Document
                    </>
                  )}
                </button>
              </div>
            )}

            {error && (
              <div className="error-message">
                <FiShield />
                <span>{error}</span>
              </div>
            )}
          </motion.div>
        </div>
      </section>

      {/* Features Section */}
      <section id="features" className="features-section">
        <div className="container">
          <motion.div 
            className="section-header"
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
          >
            <h2>Powerful AI Features</h2>
            <p>Enterprise-grade document verification with advanced security</p>
          </motion.div>

          <div className="features-grid">
            {features.map((feature, index) => (
              <motion.div
                key={feature.title}
                className="feature-card glass-card"
                initial={{ opacity: 0, y: 30 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: index * 0.1 }}
              >
                <div className="feature-icon">{feature.icon}</div>
                <h3 className="feature-title">{feature.title}</h3>
                <p className="feature-description">{feature.description}</p>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* Supported Documents Section */}
      <section className="documents-section">
        <div className="container">
          <motion.div 
            className="section-header"
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
          >
            <h2>Supported Documents</h2>
            <p>Verify a wide range of official documents with AI precision</p>
          </motion.div>

          <motion.div 
            className="documents-grid"
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            transition={{ delay: 0.2 }}
          >
            {documentTypes.map((doc, index) => (
              <div key={index} className="document-chip">
                {doc.icon}
                <span>{doc.name}</span>
              </div>
            ))}
          </motion.div>
        </div>
      </section>

      {/* How It Works Section */}
      <section className="workflow-section">
        <div className="container">
          <motion.div 
            className="section-header"
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
          >
            <h2>How It Works</h2>
            <p>Simple 4-step verification process</p>
          </motion.div>

          <div className="workflow-steps">
            {[
              { step: '01', title: 'Upload', desc: 'Drop your documents', icon: <FiUploadCloud /> },
              { step: '02', title: 'Extract', desc: 'AI reads content', icon: <FiCpu /> },
              { step: '03', title: 'Validate', desc: 'Cross-check data', icon: <FiCheckCircle /> },
              { step: '04', title: 'Secure', desc: 'Encrypt & store', icon: <FiLock /> }
            ].map((item, index) => (
              <motion.div
                key={item.step}
                className="workflow-step"
                initial={{ opacity: 0, y: 30 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: index * 0.15 }}
              >
                <div className="step-number">{item.step}</div>
                <div className="step-icon">{item.icon}</div>
                <h4 className="step-title">{item.title}</h4>
                <p className="step-desc">{item.desc}</p>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="cta-section">
        <div className="container">
          <motion.div 
            className="cta-card glass-card"
            initial={{ opacity: 0, scale: 0.95 }}
            whileInView={{ opacity: 1, scale: 1 }}
            viewport={{ once: true }}
          >
            <h2>Ready to Verify Documents?</h2>
            <p>Start using AI-powered document verification today. Secure, fast, and accurate.</p>
            <a href="#upload-section" className="btn btn-primary btn-lg">
              Get Started Now
              <FiArrowRight />
            </a>
          </motion.div>
        </div>
      </section>

      {/* Loading Overlay */}
      {isUploading && (
        <LoadingSpinner 
          overlay 
          variant="ai" 
          size="lg" 
          text="Uploading and initializing AI processing..."
        />
      )}
    </div>
  );
};

export default HomePage;
