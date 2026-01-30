import React from 'react';
import './LandingPage.css';

function LandingPage({ onSelectEnroll, onSelectVerify }) {
  return (
    <div className="landing-container">
      <div className="landing-background">
        <div className="gradient-blob blob-1"></div>
        <div className="gradient-blob blob-2"></div>
        <div className="gradient-blob blob-3"></div>
        <div className="gradient-blob blob-4"></div>
      </div>

      <div className="grid-overlay"></div>

      <div className="landing-content">
        <header className="landing-header">
          <div className="header-top">
            <div className="header-icon">🛡️</div>
            <span className="badge">AI-Powered Security</span>
          </div>
          <h1>SecureGuard AI</h1>
          <p className="header-subtitle">Advanced Identity Verification System</p>
          <p className="header-description">
            Military-grade face recognition with spoofing detection for enterprise access control
          </p>
          <div className="trust-badges">
            <div className="trust-badge">🔐 256-bit Encryption</div>
            <div className="trust-badge">⚡ Real-time Processing</div>
            <div className="trust-badge">📊 99.9% Accuracy</div>
          </div>
        </header>

        <div className="options-grid">
          {/* Enroll Option */}
          <div className="option-card enroll-card">
            <div className="card-header">
              <div className="option-icon">👤</div>
              <div className="card-badge enroll-badge">NEW USER</div>
            </div>
            <h2>Enroll New User</h2>
            <p className="option-description">
              Create your secure identity profile with advanced face recognition technology
            </p>

            <div className="option-features">
              <div className="feature"><span className="feature-icon">✓</span> Personal Information</div>
              <div className="feature"><span className="feature-icon">✓</span> Live Face Capture</div>
              <div className="feature"><span className="feature-icon">✓</span> AI Spoofing Detection</div>
              <div className="feature"><span className="feature-icon">✓</span> Secure Enrollment</div>
            </div>

            <div className="option-flow">
              <div className="flow-step">
                <div className="step-badge">1</div>
                <div className="step-text">Info</div>
              </div>
              <div className="flow-connector"></div>
              <div className="flow-step">
                <div className="step-badge">2</div>
                <div className="step-text">Capture</div>
              </div>
              <div className="flow-connector"></div>
              <div className="flow-step">
                <div className="step-badge">3</div>
                <div className="step-text">Success</div>
              </div>
            </div>

            <button className="option-button enroll-button" onClick={onSelectEnroll}>
              <span className="button-icon">🎯</span> Start Enrollment
            </button>
          </div>

          {/* Verify Option */}
          <div className="option-card verify-card">
            <div className="card-header">
              <div className="option-icon">🔒</div>
              <div className="card-badge verify-badge">SECURITY</div>
            </div>
            <h2>Verify Access</h2>
            <p className="option-description">
              Authenticate users and grant access with real-time face verification
            </p>

            <div className="option-features">
              <div className="feature"><span className="feature-icon">✓</span> Fast User Search</div>
              <div className="feature"><span className="feature-icon">✓</span> Real-time Verification</div>
              <div className="feature"><span className="feature-icon">✓</span> Confidence Score</div>
              <div className="feature"><span className="feature-icon">✓</span> Audit Logging</div>
            </div>

            <div className="option-flow">
              <div className="flow-step">
                <div className="step-badge">1</div>
                <div className="step-text">Search</div>
              </div>
              <div className="flow-connector"></div>
              <div className="flow-step">
                <div className="step-badge">2</div>
                <div className="step-text">Verify</div>
              </div>
              <div className="flow-connector"></div>
              <div className="flow-step">
                <div className="step-badge">3</div>
                <div className="step-text">Grant</div>
              </div>
            </div>

            <button className="option-button verify-button" onClick={onSelectVerify}>
              <span className="button-icon">🔐</span> Verify Access
            </button>
          </div>
        </div>

        <footer className="landing-footer">
          <p>🔐 Enterprise-grade security powered by AI face recognition</p>
          <p className="footer-detail">For authorized personnel only</p>
        </footer>
      </div>
    </div>
  );
}

export default LandingPage;
