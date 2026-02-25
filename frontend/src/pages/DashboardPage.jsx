import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import { AreaChart, Area, PieChart, Pie, Cell, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts';
import { LoadingSpinner } from '../components/common';
import { getDashboardStats, getChartData, getRecentDocuments, getDocumentImage } from '../services/api';
import './DashboardPage.css';

const DashboardPage = () => {
  const [stats, setStats] = useState(null);
  const [chartData, setChartData] = useState([]);
  const [recentDocs, setRecentDocs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [timeRange, setTimeRange] = useState(7);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [statsRes, chartRes, recentRes] = await Promise.all([
          getDashboardStats(),
          getChartData(timeRange),
          getRecentDocuments(5)
        ]);
        // Map API response to expected format
        const statsData = statsRes.stats || statsRes;
        setStats({
          total_documents: statsData.total_documents || 0,
          completed: statsData.processing_status?.completed || 0,
          failed: statsData.processing_status?.failed || 0,
          avg_confidence: statsData.average_confidence || 0,
          by_type: chartRes.chart_data?.documents_by_type?.reduce((acc, item) => {
            acc[item.type] = item.count;
            return acc;
          }, {}) || {}
        });
        setChartData(chartRes.chart_data?.documents_over_time || []);
        setRecentDocs(recentRes.recent_documents || []);
      } catch (err) {
        console.error('Dashboard error:', err);
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, [timeRange]);

  const COLORS = ['#3b82f6', '#06b6d4', '#10b981', '#f59e0b', '#ef4444'];

  const documentTypeData = stats?.by_type ? 
    Object.entries(stats.by_type).map(([name, value]) => ({ name: name.replace('_', ' '), value })) 
    : [];

  if (loading) {
    return (
      <div className="dashboard-page">
        <LoadingSpinner fullScreen variant="ai" text="Loading dashboard..." />
      </div>
    );
  }

  return (
    <div className="dashboard-page">
      <div className="minimal-dashboard-container">
        {/* Header */}
        <motion.div 
          className="minimal-dashboard-header"
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
        >
          <div className="minimal-header-content">
            <h1 className="minimal-dashboard-title">Dashboard</h1>
            <p className="minimal-dashboard-subtitle">Overview of your document processing activity</p>
          </div>
          <div className="minimal-time-filter">
            {[7, 14, 30].map((days) => (
              <button
                key={days}
                className={`minimal-time-button ${timeRange === days ? 'active' : ''}`}
                onClick={() => setTimeRange(days)}
              >
                {days}D
              </button>
            ))}
          </div>
        </motion.div>

        {/* Stats Cards */}
        <motion.div 
          className="minimal-stats-grid"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.1 }}
        >
          <div className="minimal-stat-card">
            <div className="minimal-stat-icon minimal-stat-icon--primary">
              <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                <path d="M9 12H15M9 16H15M17 21H7C5.89543 21 5 20.1046 5 19V5C5 3.89543 5.89543 3 7 3H12.5858C12.851 3 13.1054 3.10536 13.2929 3.29289L18.7071 8.70711C18.8946 8.89464 19 9.149 19 9.41421V19C19 20.1046 18.1046 21 17 21Z" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/>
              </svg>
            </div>
            <div className="minimal-stat-content">
              <span className="minimal-stat-value">{stats?.total_documents || 0}</span>
              <span className="minimal-stat-label">Total Documents</span>
            </div>
          </div>

          <div className="minimal-stat-card">
            <div className="minimal-stat-icon minimal-stat-icon--success">
              <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                <path d="M9 12L11 14L15 10M21 12C21 16.9706 16.9706 21 12 21C7.02944 21 3 16.9706 3 12C3 7.02944 7.02944 3 12 3C16.9706 3 21 7.02944 21 12Z" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/>
              </svg>
            </div>
            <div className="minimal-stat-content">
              <span className="minimal-stat-value">{stats?.completed || 0}</span>
              <span className="minimal-stat-label">Completed</span>
            </div>
          </div>

          <div className="minimal-stat-card">
            <div className="minimal-stat-icon minimal-stat-icon--info">
              <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                <path d="M9 19V13C9 11.8954 9.89543 11 11 11H13C14.1046 11 15 11.8954 15 13V19M9 19H15M9 19H5M15 19H19M12 11V7M7 7H17C18.1046 7 19 7.89543 19 9V19C19 20.1046 18.1046 21 17 21H7C5.89543 21 5 20.1046 5 19V9C5 7.89543 5.89543 7 7 7Z" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/>
              </svg>
            </div>
            <div className="minimal-stat-content">
              <span className="minimal-stat-value">{Math.round(stats?.avg_confidence || 0)}%</span>
              <span className="minimal-stat-label">Avg Confidence</span>
            </div>
          </div>

          <div className="minimal-stat-card">
            <div className="minimal-stat-icon minimal-stat-icon--warning">
              <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                <path d="M12 8V12M12 16H12.01M21 12C21 16.9706 16.9706 21 12 21C7.02944 21 3 16.9706 3 12C3 7.02944 7.02944 3 12 3C16.9706 3 21 7.02944 21 12Z" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/>
              </svg>
            </div>
            <div className="minimal-stat-content">
              <span className="minimal-stat-value">{stats?.failed || 0}</span>
              <span className="minimal-stat-label">Failed</span>
            </div>
          </div>
        </motion.div>

        {/* Charts Row */}
        <div className="minimal-charts-grid">
          {/* Activity Chart */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.2 }}
          >
            <div className="minimal-chart-card">
              <h3 className="minimal-chart-title">Processing Activity</h3>
              <div className="minimal-chart-container">
                <ResponsiveContainer width="100%" height={300}>
                  <AreaChart data={chartData}>
                    <defs>
                      <linearGradient id="colorCount" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.3}/>
                        <stop offset="95%" stopColor="#3b82f6" stopOpacity={0}/>
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                    <XAxis dataKey="date" stroke="#6b7280" fontSize={12} />
                    <YAxis stroke="#6b7280" fontSize={12} />
                    <Tooltip 
                      contentStyle={{ 
                        background: 'white', 
                        border: '1px solid #e5e7eb',
                        borderRadius: '6px',
                        boxShadow: '0 4px 6px rgba(0, 0, 0, 0.1)'
                      }}
                    />
                    <Area 
                      type="monotone" 
                      dataKey="count" 
                      stroke="#3b82f6" 
                      strokeWidth={2}
                      fillOpacity={1} 
                      fill="url(#colorCount)" 
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>
          </motion.div>

          {/* Document Types Pie Chart */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.3 }}
          >
            <div className="minimal-chart-card">
              <h3 className="minimal-chart-title">Document Types</h3>
              <div className="minimal-chart-container">
                <ResponsiveContainer width="100%" height={300}>
                  <PieChart>
                    <Pie
                      data={documentTypeData}
                      cx="50%"
                      cy="50%"
                      innerRadius={60}
                      outerRadius={100}
                      paddingAngle={5}
                      dataKey="value"
                    >
                      {documentTypeData.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip 
                      contentStyle={{ 
                        background: 'white', 
                        border: '1px solid #e5e7eb',
                        borderRadius: '6px',
                        boxShadow: '0 4px 6px rgba(0, 0, 0, 0.1)'
                      }}
                    />
                    <Legend 
                      verticalAlign="bottom" 
                      height={36}
                    />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </div>
          </motion.div>
        </div>

        {/* Recent Documents */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.4 }}
        >
          <div className="minimal-recent-card">
            <div className="minimal-recent-header">
              <h3 className="minimal-chart-title">Recent Documents</h3>
              <Link to="/history" className="minimal-view-all-link">
                View All
                <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                  <path d="M9 18L15 12L9 6" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                </svg>
              </Link>
            </div>
            {recentDocs.length > 0 ? (
              <div className="minimal-recent-list">
                {recentDocs.map((doc, index) => (
                  <Link 
                    key={doc.id} 
                    to={`/results/${doc.id}`}
                    className="minimal-recent-item"
                  >
                    <div className="minimal-recent-thumbnail">
                      <img 
                        src={getDocumentImage(doc.id)} 
                        alt={doc.filename || doc.original_filename}
                        onError={(e) => { e.target.style.display = 'none'; }}
                      />
                    </div>
                    <div className="minimal-recent-info">
                      <span className="minimal-recent-name">{doc.filename || doc.original_filename}</span>
                      <span className="minimal-recent-meta">
                        <span className={`minimal-recent-type minimal-recent-type--${doc.document_type}`}>
                          {doc.document_type?.replace('_', ' ')}
                        </span>
                        <span className="minimal-recent-date">
                          {new Date(doc.upload_timestamp || doc.created_at).toLocaleDateString()}
                        </span>
                      </span>
                    </div>
                    <div className="minimal-recent-confidence">
                      {(doc.classification_confidence || doc.confidence) && (
                        <span className={`minimal-confidence-value minimal-confidence-value--${getConfidenceLevel((doc.classification_confidence || doc.confidence) * 100)}`}>
                          {Math.round((doc.classification_confidence || doc.confidence) * 100)}%
                        </span>
                      )}
                    </div>
                  </Link>
                ))}
              </div>
            ) : (
              <div className="minimal-recent-empty">
                <p>No documents processed yet</p>
                <Link to="/">Upload your first document</Link>
              </div>
            )}
          </div>
        </motion.div>
      </div>
    </div>
  );
};

const getConfidenceLevel = (confidence) => {
  if (confidence >= 80) return 'high';
  if (confidence >= 50) return 'medium';
  return 'low';
};

export default DashboardPage;
