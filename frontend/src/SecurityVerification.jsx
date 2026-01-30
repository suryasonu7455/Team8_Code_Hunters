import React, { useState, useRef } from 'react';
import axios from 'axios';
import './SecurityVerification.css';

function SecurityVerification() {
  const [phase, setPhase] = useState('camera'); // camera, result
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [cameraActive, setCameraActive] = useState(false);

  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const streamRef = useRef(null);

  const [verificationResult, setVerificationResult] = useState(null);

  const startCamera = async () => {
    try {
      setError(null);
      console.log('🎥 Starting camera for verification...');
      
      // Check if mediaDevices API is available
      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        setError('❌ Camera not available. Please access via localhost:3000 instead of IP address (or use HTTPS)');
        return;
      }
      
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: 'user' },
        audio: false
      });

      console.log('✅ Camera stream obtained');
      streamRef.current = stream;
      
      // Show camera UI first
      setCameraActive(true);
      
      // Set stream after UI is ready
      setTimeout(() => {
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
          videoRef.current.play()
            .then(() => console.log('✅ Video playing'))
            .catch(err => console.error('Play error:', err));
        }
      }, 100);
      
    } catch (err) {
      console.error('❌ Camera error:', err);
      setError('❌ Camera access denied. Please allow camera permissions.');
    }
  };

  const stopCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach(track => track.stop());
    }
    setCameraActive(false);
  };

  const captureAndVerify = async () => {
    const video = videoRef.current;
    const canvas = canvasRef.current;

    if (!video || !video.videoWidth) {
      setError('❌ Camera not ready. Please wait.');
      return;
    }

    setLoading(true);
    setError(null);
    console.log('📸 Capturing photo for verification...');

    try {
      canvas.width = video.videoWidth;
      canvas.height = video.videoHeight;
      const ctx = canvas.getContext('2d');
      ctx.drawImage(video, 0, 0);

      canvas.toBlob(async (blob) => {
        if (!blob) {
          setError('❌ Failed to capture photo');
          setLoading(false);
          return;
        }

        try {
          const formData = new FormData();
          formData.append('face_image', blob, 'face_capture.jpg');

          console.log('🔍 Matching face against all enrolled users...');
          const response = await axios.post(
            'http://localhost:5000/api/enrollment/verify-access',
            formData,
            { headers: { 'Content-Type': 'multipart/form-data' } }
          );

          console.log('📊 Verification response:', response.data);
          setVerificationResult(response.data);
          setPhase('result');
          stopCamera();

        } catch (err) {
          console.error('❌ Verification error:', err);
          setError(`❌ ${err.response?.data?.message || err.message}`);
        } finally {
          setLoading(false);
        }
      }, 'image/jpeg', 0.95);
    } catch (err) {
      setError('❌ Verification failed');
      setLoading(false);
    }
  };

  const grantAccess = async () => {
    if (!verificationResult || !verificationResult.user) {
      setError('❌ No user to grant access to');
      return;
    }

    setLoading(true);
    try {
      const response = await axios.post('http://localhost:5000/api/enrollment/grant-access', {
        user_id: verificationResult.user.id,
        user_name: verificationResult.user.name,
        confidence: verificationResult.confidence,
        notes: 'Access granted by security'
      });

      if (response.data.success) {
        alert(`✅ Access GRANTED to ${verificationResult.user.name}`);
        resetVerification();
      }
    } catch (err) {
      setError(`❌ ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  const denyAccess = async () => {
    setLoading(true);
    try {
      const userName = verificationResult?.user?.name || 'Unknown';
      const response = await axios.post('http://localhost:5000/api/enrollment/deny-access', {
        user_id: verificationResult?.user?.id || null,
        user_name: userName,
        confidence: verificationResult?.confidence || 0,
        notes: 'Access denied by security'
      });

      if (response.data.success) {
        alert(`⛔ Access DENIED to ${userName}`);
        resetVerification();
      }
    } catch (err) {
      setError(`❌ ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  const resetVerification = () => {
    setPhase('camera');
    setVerificationResult(null);
    setError(null);
    stopCamera();
  };

  return (
    <div className="verification-container">
      <div className="verification-header">
        <h1>🔒 Face Verification</h1>
        <p>Instant AI-powered identity verification</p>
      </div>

      {error && <div className="error-banner">{error}</div>}

      {/* Camera Phase */}
      {phase === 'camera' && (
        <div className="verification-card">
          <h2>📹 Verify Identity</h2>
          <p>Position your face in the camera to verify access</p>

          <div className="camera-section">
            {!cameraActive ? (
              <div className="camera-placeholder">
                <div className="camera-icon">📷</div>
                <p>Click Start Camera to begin verification</p>
                <button onClick={startCamera} className="btn-primary">
                  🎥 Start Camera
                </button>
              </div>
            ) : (
              <div className="camera-active">
                <div className="camera-container">
                  <video
                    ref={videoRef}
                    autoPlay
                    playsInline
                    muted
                    onLoadedMetadata={(e) => {
                      console.log('📹 Video metadata loaded');
                      e.target.play().catch(err => console.error('Play error:', err));
                    }}
                    onPlay={() => console.log('✅ Video playing')}
                    onError={(e) => console.error('❌ Video error:', e)}
                  />
                  <div className="face-guide-oval"></div>
                </div>
                <canvas ref={canvasRef} style={{ display: 'none' }}></canvas>

                <div className="camera-controls">
                  <button
                    onClick={captureAndVerify}
                    disabled={loading}
                    className="btn-capture"
                  >
                    {loading ? '⏳ Verifying...' : '📸 Capture & Verify'}
                  </button>
                  <button onClick={stopCamera} className="btn-secondary">
                    ❌ Cancel
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Result Phase */}
      {phase === 'result' && verificationResult && (
        <div className="verification-card result-card">
          <h2>📊 Verification Result</h2>

          {verificationResult.match ? (
            <div className="result-match">
              <div className="success-icon">✅</div>
              <h3>Face Matched!</h3>
              <div className="user-info">
                <p><strong>Name:</strong> {verificationResult.user.name}</p>
                <p><strong>Email:</strong> {verificationResult.user.email}</p>
                <p><strong>Unit:</strong> {verificationResult.user.unit}</p>
                <div className="confidence-score">
                  <span>Confidence:</span>
                  <strong>{Math.round(verificationResult.confidence * 100)}%</strong>
                </div>
              </div>

              <div className="decision-buttons">
                <button
                  onClick={grantAccess}
                  disabled={loading}
                  className="btn-grant"
                >
                  {loading ? '⏳ Processing...' : '✅ Grant Access'}
                </button>
                <button
                  onClick={denyAccess}
                  disabled={loading}
                  className="btn-deny"
                >
                  {loading ? '⏳ Processing...' : '⛔ Deny Access'}
                </button>
              </div>
            </div>
          ) : (
            <div className="result-no-match">
              <div className="error-icon">❌</div>
              <h3>No Match Found</h3>
              <p>{verificationResult.message || 'Face not recognized in the system'}</p>

              <div className="decision-buttons">
                <button
                  onClick={denyAccess}
                  disabled={loading}
                  className="btn-deny"
                >
                  {loading ? '⏳ Processing...' : '⛔ Deny Access'}
                </button>
                <button
                  onClick={resetVerification}
                  className="btn-secondary"
                >
                  🔄 Try Again
                </button>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default SecurityVerification;
