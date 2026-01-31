import React, { useState } from 'react';
import './App.css';
import NewUserEnrollment from './NewUserEnrollment';
import SecurityVerification from './SecurityVerification';
import LandingPage from './LandingPage';

function App() {
  const [currentPage, setCurrentPage] = useState('landing');

  const renderPage = () => {
    switch(currentPage) {
      case 'landing':
        return (
          <LandingPage
            onSelectEnroll={() => setCurrentPage('enroll')}
            onSelectVerify={() => setCurrentPage('verify')}
          />
        );
      case 'enroll':
        return <NewUserEnrollment />;
      case 'verify':
        return <SecurityVerification />;
      default:
        return <LandingPage
          onSelectEnroll={() => setCurrentPage('enroll')}
          onSelectVerify={() => setCurrentPage('verify')}
        />;
    }
  };

  return (
    <div className="app-container">
      <nav className="sidebar">
        <div className="logo-section">
          <div className="logo-icon">🛡️</div>
          <h2>SecureGuard AI</h2>
          <p className="tagline">Identity Protection System</p>
        </div>
        
        <div className="nav-menu">
          <button 
            className={`nav-item ${currentPage === 'landing' ? 'active' : ''}`}
            onClick={() => setCurrentPage('landing')}
          >
            <span className="nav-icon">🏠</span>
            <span>Home</span>
          </button>
          
          <button 
            className={`nav-item ${currentPage === 'enroll' ? 'active' : ''}`}
            onClick={() => setCurrentPage('enroll')}
          >
            <span className="nav-icon">👤</span>
            <span>Enroll User</span>
          </button>

          <button 
            className={`nav-item ${currentPage === 'verify' ? 'active' : ''}`}
            onClick={() => setCurrentPage('verify')}
          >
            <span className="nav-icon">🔒</span>
            <span>Verify Access</span>
          </button>
        </div>

        <div className="sidebar-footer">
          <div className="system-status">
            <div className="status-indicator active"></div>
            <span>System Active</span>
          </div>
          <div className="user-info">
            <div className="avatar">SA</div>
            <div>
              <div className="username">Security Admin</div>
              <div className="role">Administrator</div>
            </div>
          </div>
        </div>
      </nav>

      <main className="main-content">
        {renderPage()}
      </main>
    </div>
  );
}

export default App;
