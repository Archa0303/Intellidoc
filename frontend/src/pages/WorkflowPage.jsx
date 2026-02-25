import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { useNavigate } from 'react-router-dom';
import { FiSave, FiPlay, FiSettings, FiCheck, FiUpload } from 'react-icons/fi';
import { GlassCard } from '../components/common';
import { WorkflowBuilder } from '../components/workflow';
import './WorkflowPage.css';

const API_BASE = 'http://localhost:5000/api';

const WorkflowPage = () => {
  const navigate = useNavigate();
  const [workflow, setWorkflow] = useState(null);
  const [workflowName, setWorkflowName] = useState('My Workflow');
  const [isSaved, setIsSaved] = useState(false);
  const [isApplied, setIsApplied] = useState(false);
  const [saveMessage, setSaveMessage] = useState('');

  // Load saved workflow from localStorage on mount
  useEffect(() => {
    const savedWorkflow = localStorage.getItem('intellidoc_workflow');
    if (savedWorkflow) {
      try {
        const parsed = JSON.parse(savedWorkflow);
        setWorkflowName(parsed.name || 'My Workflow');
        setIsApplied(true);
      } catch (e) {
        console.error('Failed to parse saved workflow:', e);
      }
    }
  }, []);

  const handleWorkflowChange = (newWorkflow) => {
    setWorkflow(newWorkflow);
    setIsSaved(false);
    setIsApplied(false);
  };

  const saveWorkflow = async () => {
    if (!workflow || workflow.length === 0) {
      setSaveMessage('Please add at least one step to the workflow');
      return;
    }

    try {
      const response = await fetch(`${API_BASE}/workflow/save`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: workflowName,
          steps: workflow.map(s => s.id)
        })
      });
      const data = await response.json();
      if (data.success) {
        setIsSaved(true);
        setSaveMessage('Workflow saved to server!');
        setTimeout(() => setSaveMessage(''), 3000);
      }
    } catch (error) {
      console.error('Failed to save workflow:', error);
      setSaveMessage('Failed to save workflow');
    }
  };

  const applyWorkflow = () => {
    if (!workflow || workflow.length === 0) {
      setSaveMessage('Please configure a workflow first');
      return;
    }

    // Save workflow to localStorage for use in verification
    const workflowConfig = {
      name: workflowName,
      steps: workflow.map(s => s.id),
      appliedAt: new Date().toISOString()
    };
    localStorage.setItem('intellidoc_workflow', JSON.stringify(workflowConfig));
    
    setIsApplied(true);
    setSaveMessage('Workflow applied! It will be used for your next verification.');
    setTimeout(() => setSaveMessage(''), 3000);
  };

  const goToVerification = () => {
    // Apply workflow first if not already applied
    if (!isApplied && workflow && workflow.length > 0) {
      applyWorkflow();
    }
    navigate('/verification');
  };

  return (
    <div className="workflow-page">
      <div className="workflow-container">
        {/* Header */}
        <motion.div 
          className="workflow-header"
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
        >
          <div className="header-content">
            <h1 className="workflow-title">Workflow Builder</h1>
            <p className="workflow-subtitle">
              Create custom verification pipelines by dragging and arranging processing steps
            </p>
          </div>
          <div className="header-actions">
            <div className="workflow-name-input">
              <FiSettings />
              <input
                type="text"
                value={workflowName}
                onChange={(e) => setWorkflowName(e.target.value)}
                placeholder="Workflow name..."
              />
            </div>
            <button className="save-btn" onClick={saveWorkflow}>
              <FiSave />
              <span>Save</span>
            </button>
            <button 
              className={`apply-btn ${isApplied ? 'applied' : ''}`} 
              onClick={applyWorkflow}
            >
              {isApplied ? <FiCheck /> : <FiPlay />}
              <span>{isApplied ? 'Applied' : 'Apply'}</span>
            </button>
            <button className="verify-btn" onClick={goToVerification}>
              <FiUpload />
              <span>Go to Verify</span>
            </button>
          </div>
        </motion.div>

        {/* Status Message */}
        {saveMessage && (
          <motion.div
            className="status-message"
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0 }}
          >
            {saveMessage}
          </motion.div>
        )}

        {/* Workflow Builder */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
        >
          <WorkflowBuilder onWorkflowChange={handleWorkflowChange} />
        </motion.div>

        {/* Workflow Summary */}
        {workflow && workflow.length > 0 && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.2 }}
          >
            <GlassCard className="workflow-summary">
              <h3>Workflow Summary</h3>
              <div className="summary-content">
                <div className="summary-item">
                  <span className="summary-label">Total Steps</span>
                  <span className="summary-value">{workflow.length}</span>
                </div>
                <div className="summary-item">
                  <span className="summary-label">Extraction Steps</span>
                  <span className="summary-value">
                    {workflow.filter(s => s.category === 'extraction').length}
                  </span>
                </div>
                <div className="summary-item">
                  <span className="summary-label">Security Steps</span>
                  <span className="summary-value">
                    {workflow.filter(s => s.category === 'security').length}
                  </span>
                </div>
                <div className="summary-item">
                  <span className="summary-label">Validation Steps</span>
                  <span className="summary-value">
                    {workflow.filter(s => s.category === 'validation').length}
                  </span>
                </div>
              </div>
            </GlassCard>
          </motion.div>
        )}
      </div>
    </div>
  );
};

export default WorkflowPage;
