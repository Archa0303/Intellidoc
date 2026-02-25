import React from 'react';
import { Link, useLocation } from 'react-router-dom';
import { FiHome, FiCheckCircle, FiClock, FiBarChart2, FiGitBranch } from 'react-icons/fi';
import './MinimalNavbar.css';

const MinimalNavbar = () => {
  const location = useLocation();
  
  const navItems = [
    { path: '/', label: 'Home', icon: <FiHome /> },
    { path: '/verification', label: 'Verify', icon: <FiCheckCircle /> },
    { path: '/workflow', label: 'Workflow', icon: <FiGitBranch /> },
    { path: '/history', label: 'History', icon: <FiClock /> },
    { path: '/dashboard', label: 'Dashboard', icon: <FiBarChart2 /> },
  ];

  const isActive = (path) => {
    if (path === '/') return location.pathname === '/';
    return location.pathname.startsWith(path);
  };

  return (
    <nav className="navbar">
      <div className="navbar-container">
        <Link to="/" className="navbar-brand">
          <div className="brand-logo">
            <span className="logo-icon">ID</span>
            <span className="logo-text">IntelliDoc</span>
          </div>
        </Link>

        <ul className="nav-menu">
          {navItems.map((item) => (
            <li key={item.path}>
              <Link 
                to={item.path} 
                className={`nav-link ${isActive(item.path) ? 'active' : ''}`}
              >
                {item.icon}
                <span>{item.label}</span>
              </Link>
            </li>
          ))}
        </ul>

        <div className="nav-actions">
          <Link to="/verification" className="btn btn-primary btn-sm">
            Get Started
          </Link>
        </div>
      </div>
    </nav>
  );
};

export default MinimalNavbar;