import React, { useState, useRef } from 'react';
import axios from 'axios';
import './SecurityVerification.css';

function SecurityVerification() {
  const [phase, setPhase] = useState('camera'); // camera, result
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [cameraActive, setCameraActive] = useState(false);
  const [entryPoint, setEntryPoint] = useState('Main Gate');
  const [frameCount, setFrameCount] = useState(6);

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

  const sleep = (ms) => new Promise(resolve => setTimeout(resolve, ms));

  const captureFrameBlob = async () => {
    const video = videoRef.current;
    const canvas = canvasRef.current;
    if (!video || !canvas || !video.videoWidth) return null;

    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    const ctx = canvas.getContext('2d');
    ctx.drawImage(video, 0, 0);

    return await new Promise((resolve) => {
      canvas.toBlob((blob) => resolve(blob), 'image/jpeg', 0.95);
    });
  };

  const captureBurst = async (count) => {
    const frames = [];
    const n = Math.max(3, Math.min(10, Number(count) || 6));
    for (let i = 0; i < n; i += 1) {
      // eslint-disable-next-line no-await-in-loop
      await sleep(120);
      // eslint-disable-next-line no-await-in-loop
      const blob = await captureFrameBlob();
      if (blob) frames.push(blob);
    }
    return frames;
  };

  const captureAndVerify = async () => {
    const video = videoRef.current;

    if (!video || !video.videoWidth) {
      setError('❌ Camera not ready. Please wait.');
      return;
    }

    setLoading(true);
    setError(null);
    console.log('📸 Capturing live frames for verification...');

    try {
      const frames = await captureBurst(frameCount);
      if (!frames.length) {
        setError('❌ Failed to capture frames');
        setLoading(false);
        return;
      }

      const formData = new FormData();
      formData.append('entry_point', entryPoint);
      frames.forEach((blob, idx) => {
        formData.append('face_images', blob, `frame_${idx}.jpg`);
      });

      console.log('🔍 Running liveness + matching against all enrolled users...');
      try {
        // Always use absolute backend URL to avoid proxy/CORS issues
        const BACKEND_URL = 'http://127.0.0.1:5000/api/access/verify-access';
        const response = await axios.post(
          BACKEND_URL,
          formData,
          { headers: { 'Content-Type': 'multipart/form-data' } }
        );

        console.log('📊 Verification response:', response.data);
        setVerificationResult(response.data);
        setPhase('result');
        stopCamera();
      } catch (err) {
        // Extra debug info
        console.error('❌ Verification error:', err);
        if (err?.response) {
          console.error('❌ Backend response:', err.response.status, err.response.statusText, err.response.data);
        } else {
          console.error('❌ No response from backend. Error:', err.message);
        }
        // Backend returns structured JSON for blocked/denied cases
        if (err?.response?.data) {
          setVerificationResult(err.response.data);
          setPhase('result');
          stopCamera();
        }
        setError(`❌ ${err.response?.data?.error || err.message}`);
      } finally {
        setLoading(false);
      }
    } catch (err) {
      setError('❌ Verification failed');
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
          <p>Live verification only (blink / slight head movement)</p>

          <div style={{ display: 'grid', gap: 10, marginTop: 12, marginBottom: 8 }}>
            <div>
              <label style={{ display: 'block', marginBottom: 6, opacity: 0.85 }}>Entry Point</label>
              <input
                value={entryPoint}
                onChange={(e) => setEntryPoint(e.target.value)}
                placeholder="Main Gate"
                style={{ width: '100%' }}
              />
            </div>
            <div>
              <label style={{ display: 'block', marginBottom: 6, opacity: 0.85 }}>Frames (liveness)</label>
              <input
                type="number"
                min={3}
                max={10}
                value={frameCount}
                onChange={(e) => setFrameCount(e.target.value)}
                style={{ width: '100%' }}
              />
              <small style={{ opacity: 0.75 }}>
                Recommended: 6 frames. Don’t hold perfectly still.
              </small>
            </div>
          </div>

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
                    {loading ? '⏳ Verifying...' : '📸 Verify (Live)'}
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

          {verificationResult.access_granted ? (
            <div className="result-match">
              <div className="success-icon">✅</div>
              <h3>Identity Verified!</h3>
              <div className="user-info">
                <p><strong>Name:</strong> {verificationResult.identified_user?.name}</p>
                <p><strong>Email:</strong> {verificationResult.identified_user?.email}</p>
                <p><strong>Unit:</strong> {verificationResult.identified_user?.unit}</p>
                <div className="confidence-score">
                  <span>Confidence:</span>
                  <strong>{Math.round((verificationResult.confidence || 0) * 100)}%</strong>
                </div>
              </div>

              <div className="decision-buttons">
                <button
                  onClick={resetVerification}
                  className="btn-secondary"
                >
                  🔄 Verify Another
                </button>
              </div>
            </div>
          ) : (
            <div className="result-no-match">
              <div className="error-icon">❌</div>
              <h3>No Match Found</h3>
              <p>{(verificationResult.reason_codes && verificationResult.reason_codes.join(', ')) || 'Face not recognized in the system'}</p>

              {verificationResult.liveness && (
                <p style={{ opacity: 0.85, marginTop: 8 }}>
                  <strong>Liveness:</strong> {verificationResult.liveness.is_live ? 'LIVE' : 'NOT LIVE'}
                  {typeof verificationResult.liveness.score === 'number' ? ` (score: ${verificationResult.liveness.score.toFixed(2)})` : ''}
                </p>
              )}

              <div className="decision-buttons">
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
