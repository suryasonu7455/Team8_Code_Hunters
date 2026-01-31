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
            <span className="badge">Prototype • Enroll + Verify</span>
          </div>
          <h1>Identity Spoofing Detection</h1>
          <p className="header-subtitle">Privacy-aware Face Verification</p>
          <p className="header-description">
            Enroll a user once, then verify any incoming face with 1:N matching and confidence scoring.
          </p>
          <div className="trust-badges">
            <div className="trust-badge">🧠 Face Embeddings Only</div>
            <div className="trust-badge">⚡ Real-time Verification</div>
            <div className="trust-badge">🧾 Audit Logs</div>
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
              Register a user and store their face embedding (no raw image storage).
            </p>

            <div className="option-features">
              <div className="feature"><span className="feature-icon">✓</span> Personal Information</div>
              <div className="feature"><span className="feature-icon">✓</span> Live Face Capture</div>
              <div className="feature"><span className="feature-icon">✓</span> Store Face Embedding</div>
              <div className="feature"><span className="feature-icon">✓</span> Ready to Verify</div>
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
                <div className="step-text">Enrolled</div>
              </div>
            </div>

            <button className="option-button enroll-button" onClick={onSelectEnroll}>
              <span className="button-icon">🎯</span> Enroll User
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
              Capture a live face and identify the best match (1:N) with confidence.
            </p>

            <div className="option-features">
              <div className="feature"><span className="feature-icon">✓</span> Live Camera Capture</div>
              <div className="feature"><span className="feature-icon">✓</span> 1:N Face Matching</div>
              <div className="feature"><span className="feature-icon">✓</span> Confidence Score</div>
              <div className="feature"><span className="feature-icon">✓</span> Logged Decisions</div>
            </div>

            <div className="option-flow">
              <div className="flow-step">
                <div className="step-badge">1</div>
                <div className="step-text">Capture</div>
              </div>
              <div className="flow-connector"></div>
              <div className="flow-step">
                <div className="step-badge">2</div>
                <div className="step-text">Verify</div>
              </div>
              <div className="flow-connector"></div>
              <div className="flow-step">
                <div className="step-badge">3</div>
                <div className="step-text">Result</div>
              </div>
            </div>

            <button className="option-button verify-button" onClick={onSelectVerify}>
              <span className="button-icon">🔐</span> Verify Face
            </button>
          </div>
        </div>

        <footer className="landing-footer">
          <p>Built for hackathon demo: simple, fast, privacy-aware</p>
          <p className="footer-detail">Enroll → Verify → Log</p>
        </footer>
      </div>
    </div>
  );
}

export default LandingPage;
