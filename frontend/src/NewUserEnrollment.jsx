import React, { useState, useRef, useEffect } from 'react';
import axios from 'axios';
import './NewUserEnrollment.css';

function NewUserEnrollment({ onSuccess }) {
  const [step, setStep] = useState(1); // 1: Info, 2: Camera, 3: Review
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [cameraActive, setCameraActive] = useState(false);
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const streamRef = useRef(null);

  const [formData, setFormData] = useState({
    name: '',
    email: '',
    phone: '',
    unit: '',
    proofType: 'national_id'
  });

  const [capturedPhoto, setCapturedPhoto] = useState(null);
  const [photoPreview, setPhotoPreview] = useState(null);

  const proofTypes = [
    { value: 'national_id', label: '🆔 National ID' },
    { value: 'passport', label: '📕 Passport' },
    { value: 'license', label: '🚗 Driving License' },
    { value: 'voter_id', label: '🗳️ Voter ID' },
    { value: 'employee_card', label: '💼 Employee Card' }
  ];

  useEffect(() => {
    return () => {
      if (streamRef.current) {
        streamRef.current.getTracks().forEach(track => track.stop());
      }
    };
  }, []);

  const handleInputChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({
      ...prev,
      [name]: value
    }));
    setError(null);
  };

  const startCamera = async () => {
    try {
      setError(null);
      console.log('🎥 Requesting camera access...');
      
      // Check if mediaDevices API is available
      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        setError('❌ Camera not available. Please access via localhost:3000 instead of IP address (or use HTTPS)');
        return;
      }
      
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: 'user' },
        audio: false
      });

      console.log('✅ Stream obtained:', stream.getTracks());
      streamRef.current = stream;
      
      // CRITICAL: Show camera UI first
      setCameraActive(true);
      
      // Wait for video element to be in DOM
      setTimeout(() => {
        const video = videoRef.current;
        if (video) {
          console.log('📹 Setting video stream...');
          video.srcObject = stream;
          
          // Force play
          video.play()
            .then(() => console.log('✅ Video playing'))
            .catch(err => {
              console.log('⚠️ Play failed, trying onloadedmetadata...');
              video.onloadedmetadata = () => {
                video.play()
                  .then(() => console.log('✅ Video now playing'))
                  .catch(e => console.error('❌ Play error:', e));
              };
            });
        } else {
          console.error('❌ Video element not found');
        }
      }, 100);
      
    } catch (err) {
      console.error('❌ Camera error:', err.name, err.message);
      setError(`❌ Camera Error: ${err.message}`);
    }
  };

  const stopCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach(track => track.stop());
      streamRef.current = null;
    }
    setCameraActive(false);
  };

  const capturePhoto = () => {
    const video = videoRef.current;
    const canvas = canvasRef.current;

    if (!video || !canvas) {
      setError('❌ Camera not ready');
      return;
    }

    try {
      canvas.width = video.videoWidth;
      canvas.height = video.videoHeight;

      if (!canvas.width || !canvas.height) {
        setError('⏳ Camera still loading...');
        setTimeout(capturePhoto, 500);
        return;
      }

      const ctx = canvas.getContext('2d');
      ctx.drawImage(video, 0, 0);

      canvas.toBlob((blob) => {
        if (blob) {
          console.log('✅ Photo captured:', blob.size, 'bytes');
          setCapturedPhoto(blob);
          setPhotoPreview(URL.createObjectURL(blob));
          stopCamera();
          setStep(3);
        } else {
          setError('❌ Failed to capture');
        }
      }, 'image/jpeg', 0.85);
    } catch (err) {
      console.error('❌ Capture error:', err);
      setError(`❌ ${err.message}`);
    }
  };

  const validateStep1 = () => {
    if (!formData.name.trim()) return '❌ Name is required';
    if (!formData.email.trim()) return '❌ Email is required';
    if (!formData.phone.trim()) return '❌ Phone is required';
    if (!formData.unit.trim()) return '❌ Unit/Address is required';
    return null;
  };

  const submitEnrollment = async () => {
    if (!capturedPhoto) {
      setError('❌ Photo not captured. Please capture a photo first.');
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const formDataToSend = new FormData();
      formDataToSend.append('name', formData.name);
      formDataToSend.append('email', formData.email);
      formDataToSend.append('phone', formData.phone);
      formDataToSend.append('unit', formData.unit);
      formDataToSend.append('proof_type', formData.proofType);
      formDataToSend.append('face_image', capturedPhoto, 'photo.jpg');

      console.log('Submitting enrollment with photo size:', capturedPhoto.size);

      const response = await axios.post(
        'http://localhost:5000/api/enrollment/enroll-new-user',
        formDataToSend,
        { 
          headers: { 'Content-Type': 'multipart/form-data' },
          timeout: 10000
        }
      );

      console.log('Enrollment response:', response.data);

      if (response.data.success) {
        setStep(4); // Success screen
        if (onSuccess) {
          setTimeout(onSuccess, 2000);
        }
      } else {
        setError(`❌ ${response.data.error || 'Enrollment failed'}`);
      }
    } catch (err) {
      console.error('Enrollment error details:', err);
      const errorMsg = err.response?.data?.error || err.message || 'Network error';
      setError(`❌ ${errorMsg}`);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="enrollment-container">
      <div className="enrollment-header">
        <h1>🎯 New User Enrollment</h1>
        <p>Create your secure identity profile</p>
        <div className="progress-bar">
          <div className={`step ${step >= 1 ? 'active' : ''}`}>1</div>
          <div className={`step ${step >= 2 ? 'active' : ''}`}>2</div>
          <div className={`step ${step >= 3 ? 'active' : ''}`}>3</div>
          <div className={`step ${step >= 4 ? 'active' : ''}`}>✓</div>
        </div>
      </div>

      {error && <div className="error-banner">{error}</div>}

      {/* Step 1: User Information */}
      {step === 1 && (
        <div className="enrollment-section">
          <h2>📋 Personal Information</h2>
          <div>
            <div className="form-group">
              <label>Full Name *</label>
              <input
                type="text"
                name="name"
                value={formData.name}
                onChange={handleInputChange}
                placeholder="Enter your full name"
              />
            </div>

            <div className="form-group">
              <label>Email Address *</label>
              <input
                type="email"
                name="email"
                value={formData.email}
                onChange={handleInputChange}
                placeholder="your@email.com"
              />
            </div>

            <div className="form-group">
              <label>Phone Number *</label>
              <input
                type="tel"
                name="phone"
                value={formData.phone}
                onChange={handleInputChange}
                placeholder="+91 98765 43210"
              />
            </div>

            <div className="form-group">
              <label>Unit / Address *</label>
              <input
                type="text"
                name="unit"
                value={formData.unit}
                onChange={handleInputChange}
                placeholder="e.g., A-101, Block 2"
              />
            </div>

            <div className="form-group">
              <label>Proof Type *</label>
              <select name="proofType" value={formData.proofType} onChange={handleInputChange}>
                {proofTypes.map(type => (
                  <option key={type.value} value={type.value}>
                    {type.label}
                  </option>
                ))}
              </select>
            </div>

            <button
              className="btn-primary"
              onClick={() => {
                const validation = validateStep1();
                if (validation) {
                  setError(validation);
                } else {
                  setStep(2);
                }
              }}
            >
              Continue to Face Capture →
            </button>
          </div>
        </div>
      )}

      {/* Step 2: Face Capture */}
      {step === 2 && (
        <div className="enrollment-section">
          <h2>📸 Capture Your Face</h2>
          <p className="instruction">Please ensure good lighting and face the camera directly</p>

          {!cameraActive ? (
            <div className="camera-starter">
              <div className="camera-icon">📷</div>
              <p style={{color: '#666', marginBottom: '20px', fontSize: '14px'}}>Click to start your device camera</p>
              <button 
                className="btn-primary" 
                onClick={() => {
                  console.log('🔴 Start Camera button clicked!');
                  startCamera();
                }}
                style={{cursor: 'pointer'}}
              >
                Start Camera
              </button>
            </div>
          ) : (
            <div className="camera-setup">
              <div className="video-container">
                <video
                  ref={videoRef}
                  autoPlay={true}
                  playsInline={true}
                  muted={true}
                  style={{ 
                    width: '100%', 
                    height: '100%', 
                    objectFit: 'cover',
                    backgroundColor: '#000'
                  }}
                  onLoadedMetadata={() => console.log('📹 Video metadata loaded')}
                  onPlay={() => console.log('📹 Video playing')}
                  onError={(e) => {
                    console.error('📹 Video error:', e);
                    setError('❌ Video playback error');
                  }}
                />
                <canvas ref={canvasRef} style={{ display: 'none' }} />
                <div className="camera-guide">
                  <div className="face-oval"></div>
                  <p>Position your face in the circle</p>
                </div>
              </div>

              <div className="camera-buttons">
                <button className="btn-capture" onClick={capturePhoto}>
                  📸 Capture Photo
                </button>
                <button className="btn-secondary" onClick={stopCamera}>
                  Cancel
                </button>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Step 3: Review */}
      {step === 3 && (
        <div className="enrollment-section">
          <h2>✅ Review Your Enrollment</h2>

          <div className="review-grid">
            <div className="review-info">
              <h3>Personal Details</h3>
              <p><strong>Name:</strong> {formData.name}</p>
              <p><strong>Email:</strong> {formData.email}</p>
              <p><strong>Phone:</strong> {formData.phone}</p>
              <p><strong>Unit:</strong> {formData.unit}</p>
              <p><strong>Proof Type:</strong> {proofTypes.find(t => t.value === formData.proofType)?.label}</p>
            </div>

            <div className="review-photo">
              <h3>Your Face</h3>
              <img src={photoPreview} alt="Captured face" />
            </div>
          </div>

          <div className="review-buttons">
            <button className="btn-secondary" onClick={() => setStep(2)}>
              ← Retake Photo
            </button>
            <button
              className="btn-primary"
              onClick={submitEnrollment}
              disabled={loading}
            >
              {loading ? '⏳ Enrolling...' : '✅ Complete Enrollment'}
            </button>
          </div>
        </div>
      )}

      {/* Step 4: Success */}
      {step === 4 && (
        <div className="enrollment-section success-section">
          <div className="success-icon">🎉</div>
          <h2>Enrollment Successful!</h2>
          <p className="success-message">
            Welcome {formData.name}! Your identity has been securely registered.
          </p>
          <div className="success-details">
            <p>✅ Face recognized and stored</p>
            <p>✅ Profile created successfully</p>
            <p>✅ Ready for verification</p>
          </div>
          <button className="btn-primary" onClick={() => window.location.reload()}>
            Go to Home
          </button>
        </div>
      )}
    </div>
  );
}

export default NewUserEnrollment;
