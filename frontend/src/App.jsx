import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { MinimalNavbar } from './components/common';
import { 
  HomePage, 
  ProcessingPage, 
  ResultsPage, 
  SecurityPage, 
  HistoryPage, 
  DashboardPage,
  VerificationPage,
  WorkflowPage
} from './pages';
import './App.css';

function App() {
  return (
    <Router>
      <div className="app minimalist">
        <MinimalNavbar />
        <main className="main-content">
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/processing/:documentId" element={<ProcessingPage />} />
            <Route path="/results/:documentId" element={<ResultsPage />} />
            <Route path="/security/:documentId" element={<SecurityPage />} />
            <Route path="/history" element={<HistoryPage />} />
            <Route path="/dashboard" element={<DashboardPage />} />
            <Route path="/verification" element={<VerificationPage />} />
            <Route path="/workflow" element={<WorkflowPage />} />
          </Routes>
        </main>
      </div>
    </Router>
  );
}

export default App;
