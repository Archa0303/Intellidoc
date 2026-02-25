import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:5000/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 60000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor
api.interceptors.request.use(
  (config) => {
    return config;
  },
  (error) => Promise.reject(error)
);

// Response interceptor
api.interceptors.response.use(
  (response) => response,
  (error) => {
    const message = error.response?.data?.error || error.message || 'An error occurred';
    return Promise.reject(new Error(message));
  }
);

// Upload APIs
export const uploadDocument = async (file, documentType = 'auto') => {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('document_type', documentType);

  const response = await api.post('/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return response.data;
};

export const validateFile = async (file) => {
  const formData = new FormData();
  formData.append('file', file);

  const response = await api.post('/upload/validate', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return response.data;
};

// Processing APIs
export const processDocument = async (documentId) => {
  const response = await api.post(`/process/${documentId}`);
  return response.data;
};

export const getProcessingStatus = async (documentId) => {
  const response = await api.get(`/status/${documentId}`);
  return response.data;
};

export const getResults = async (documentId) => {
  const response = await api.get(`/results/${documentId}`);
  return response.data;
};

export const getDocumentImage = (documentId) => {
  return `${API_BASE_URL}/document/${documentId}/image`;
};

// History APIs
export const getDocuments = async (page = 1, limit = 10, documentType = null) => {
  const params = { page, per_page: limit };
  if (documentType) params.type = documentType;
  
  const response = await api.get('/documents', { params });
  return response.data;
};

export const getDocument = async (documentId) => {
  const response = await api.get(`/documents/${documentId}`);
  return response.data;
};

export const deleteDocument = async (documentId) => {
  const response = await api.delete(`/documents/${documentId}`);
  return response.data;
};

export const downloadDocument = (documentId) => {
  return `${API_BASE_URL}/documents/${documentId}/download`;
};

export const exportDocument = (documentId, format = 'json') => {
  return `${API_BASE_URL}/export/${documentId}/${format}`;
};

// Dashboard APIs
export const getDashboardStats = async () => {
  const response = await api.get('/dashboard/stats');
  return response.data;
};

export const getChartData = async (days = 7) => {
  const response = await api.get('/dashboard/chart-data', { params: { days } });
  return response.data;
};

export const getRecentDocuments = async (limit = 5) => {
  const response = await api.get('/dashboard/recent', { params: { limit } });
  return response.data;
};

export const getProcessingMetrics = async () => {
  const response = await api.get('/dashboard/processing-metrics');
  return response.data;
};

// Security APIs
export const getTamperingAnalysis = async (documentId) => {
  const response = await api.get(`/security/${documentId}/tampering`);
  return response.data;
};

export const getElaImage = (documentId) => {
  return `${API_BASE_URL}/security/${documentId}/ela-image`;
};

export const getQRData = async (documentId) => {
  const response = await api.get(`/security/${documentId}/qr-data`);
  return response.data;
};

export const getFaceData = async (documentId) => {
  const response = await api.get(`/security/${documentId}/face`);
  return response.data;
};

export const getFaceImage = (documentId) => {
  return `${API_BASE_URL}/security/${documentId}/face-image`;
};

export const getSecurityReport = async (documentId) => {
  const response = await api.get(`/security/${documentId}/report`);
  return response.data;
};

export const getSecurityStatus = async () => {
  const response = await api.get('/security/status');
  return response.data;
};

// Verification APIs (Exam/Interview Mode)
export const startVerificationSession = async (mode, workflowSteps = [], candidateName = null) => {
  const response = await api.post('/verification/start', {
    mode,
    candidate_name: candidateName,
    workflow_steps: workflowSteps
  });
  return response.data;
};

export const setVerificationWorkflow = async (sessionId, steps) => {
  const response = await api.post(`/verification/${sessionId}/workflow`, {
    steps
  });
  return response.data;
};

export const getVerificationWorkflow = async (sessionId) => {
  const response = await api.get(`/verification/${sessionId}/workflow`);
  return response.data;
};

export const uploadVerificationDocument = async (sessionId, file, documentType = null) => {
  const formData = new FormData();
  formData.append('file', file);
  if (documentType) {
    formData.append('document_type', documentType);
  }

  const response = await api.post(`/verification/${sessionId}/upload`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return response.data;
};

export const getVerificationStatus = async (sessionId) => {
  const response = await api.get(`/verification/${sessionId}/status`);
  return response.data;
};

export const runVerification = async (sessionId) => {
  const response = await api.post(`/verification/${sessionId}/verify`);
  return response.data;
};

export const getVerificationReport = async (sessionId) => {
  const response = await api.get(`/verification/${sessionId}/report`);
  return response.data;
};

export const getVerificationRequirements = async (mode) => {
  const response = await api.get(`/verification/requirements/${mode}`);
  return response.data;
};

export const deleteVerificationSession = async (sessionId) => {
  const response = await api.delete(`/verification/${sessionId}`);
  return response.data;
};

// Encryption APIs
export const generateAccessCode = async (documentIds = [], expiryHours = 24) => {
  const response = await api.post('/encryption/access-code/generate', {
    document_ids: documentIds,
    expiry_hours: expiryHours
  });
  return response.data;
};

export const verifyAccessCode = async (code, documentId = null) => {
  const response = await api.post('/encryption/access-code/verify', {
    code,
    document_id: documentId
  });
  return response.data;
};

export const revokeAccessCode = async () => {
  const response = await api.post('/encryption/access-code/revoke');
  return response.data;
};

export const decryptDocumentFields = async (documentId, code, fields = null) => {
  const response = await api.post(`/encryption/decrypt/${documentId}`, {
    code,
    fields
  });
  return response.data;
};

export const getMaskedFields = async (documentId) => {
  const response = await api.get(`/encryption/masked/${documentId}`);
  return response.data;
};

export const getSensitiveFieldsList = async () => {
  const response = await api.get('/encryption/sensitive-fields');
  return response.data;
};

// Workflow APIs
export const getWorkflowPresets = async () => {
  const response = await api.get('/workflow/presets');
  return response.data;
};

export const getAvailableWorkflowSteps = async () => {
  const response = await api.get('/workflow/steps');
  return response.data;
};

export const saveWorkflow = async (name, steps) => {
  const response = await api.post('/workflow/save', {
    name,
    steps
  });
  return response.data;
};

export const getWorkflow = async (workflowId) => {
  const response = await api.get(`/workflow/${workflowId}`);
  return response.data;
};

export const deleteWorkflow = async (workflowId) => {
  const response = await api.delete(`/workflow/${workflowId}`);
  return response.data;
};

export const listWorkflows = async () => {
  const response = await api.get('/workflow/list');
  return response.data;
};

export const validateWorkflow = async (steps) => {
  const response = await api.post('/workflow/validate', { steps });
  return response.data;
};

export default api;
