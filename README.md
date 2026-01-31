# Identity Spoofing & Fake Credentials Detection System

## Problem Statement
Residential societies, campuses, offices, and gated communities rely on identity cards, QR codes, access passes, or mobile-based credentials to grant entry to delivery personnel, vendors, domestic help, and visitors.

However, identity spoofing has emerged as a major security threat, where fake, cloned, borrowed, or shared credentials are misused to gain unauthorized access.

In many real-world scenarios, access verification remains manual or semi-automated, making it ineffective against impersonation and credential misuse. Such breaches pose serious risks related to theft, intrusion, safety violations, and erosion of resident trust.

## Objective
Design and prototype a smart, privacy-aware identity verification system capable of detecting fake credentials, impersonation attempts, or credential sharing, while ensuring seamless and secure access for legitimate users.

## Expected Outcome
- A working prototype that detects or flags identity spoofing or fake credential usage
- Identity verification logic such as face-to-ID matching (core), credential validation (optional), behavior analysis / anomaly detection (optional)
- Real-time alerts or logged incidents with timestamps and verification evidence
- A basic monitoring interface showing valid versus suspicious access attempts (optional but preferred)
- Explanation of scalability and integration with existing access control or CCTV systems

## Key Challenges
- Balancing identity verification with privacy, ethics, and Responsible AI practices
- Detecting impersonation and credential sharing with minimal false positives
- Handling real-world constraints such as lighting conditions, camera quality, partial visibility, or occlusion
- Ensuring fast verification suitable for peak-hour access
- Designing a cost-effective and deployable solution

## Evaluation Focus
Teams are evaluated on detection accuracy, robustness of identity verification logic, quality of the working demo, privacy-aware design, and practicality of real-world deployment.

## One-line Outcome
Build a smart, privacy-conscious system that prevents identity spoofing and fake credential misuse while ensuring smooth and secure access.

---

## What This Prototype Delivers (kept minimal)
- Enroll a new user + store face embedding (no raw image storage)
- Verify a live face and identify the best match among enrolled users (1:N)
- Log every verification attempt with timestamp + confidence
- Flag failed attempts as suspicious with evidence payload (reasons + scores)

Note: This repository is intentionally simplified to **enrollment + face verification** (no demo users, no gate/parking demo flows).

### 🚀 Quick Start

#### Prerequisites
- Python 3.10+
- Node.js 16+
- Docker & Docker Compose (optional)

#### Installation

**1. Clone and Navigate**
```bash
cd identity-spoofing-detection
```

**2. Backend Setup**
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

**3. Frontend Setup**
```bash
cd frontend
npm install
```

#### Running the Application

**Option 1: Local Development**

Terminal 1 - Backend:
```bash
cd backend
python app.py
# Server runs on http://localhost:5000
```

Terminal 2 - Frontend:
```bash
cd frontend
npm start
# Dashboard runs on http://localhost:3000
```

**Option 2: Docker Compose**
```bash
docker-compose up -d
# Backend: http://localhost:5000
# Frontend: http://localhost:3000
# Database: PostgreSQL on port 5432
```

### 📡 API Endpoints

#### Authentication
- `POST /api/auth/register-and-enroll` - Register + enroll face (multipart)
- `POST /api/auth/register-user` - Register user (JSON)
- `POST /api/auth/enroll-face/<user_id>` - Enroll face for existing user (multipart)
- `GET /api/auth/list-users` - List users

#### Access Control
- `POST /api/access/verify-access` - Verify/identify face (1:N if `user_id` omitted). When `REQUIRE_LIVENESS=true`, send multiple frames via `face_images`.
- `GET /api/access/access-history/<user_id>` - Get user access history
- `GET /api/access/access-stats` - Get statistics

## Scalability & Integration (short)
- **CCTV / Camera feeds**: Replace webcam capture with RTSP/IP camera frames at entry points.
- **Existing access control**: On `ALLOWED`, trigger gate/door relay; on `BLOCKED`, alert guard + log incident.
- **Performance**: Keep embeddings lightweight; pre-load models; run inference at the edge for low latency.
- **Privacy**: Store embeddings + audit logs only; rotate logs; role-based access.

### 🎓 Technical Stack

**Backend**
- Flask (Web Framework)
- OpenCV (Face Recognition)
- SQLAlchemy (ORM)
- PostgreSQL (Production Database)
- Docker (Containerization)

**Frontend**
- React 18 (UI Framework)
- Recharts (Analytics)
- Axios (HTTP Client)
- CSS3 (Styling)

**ML/AI**
- OpenCV (Face detection + lightweight embedding)

### 🔧 Configuration

Edit `backend/.env`:
```
DATABASE_URL=sqlite:///identity_spoofing.db
FACE_RECOGNITION_THRESHOLD=0.4
DEBUG_MODE=True
REQUIRE_LIVENESS=true
```

### 📝 Testing

```bash
# Test register + enroll (multipart)
curl -X POST http://localhost:5000/api/auth/register-and-enroll \
   -F "name=John Doe" \
   -F "email=john@example.com" \
   -F "phone=9876543210" \
   -F "unit=A101" \
   -F "face_image=@./test.jpg"

# Verify / identify (multipart)
curl -X POST http://localhost:5000/api/access/verify-access \
   -F "entry_point=Web" \
   -F "face_images=@./frame1.jpg" \
   -F "face_images=@./frame2.jpg" \
   -F "face_images=@./frame3.jpg"
```

### 🏆 Hackathon Winning Strategy

1. **Technical Depth**: Multiple AI components showcase engineering skill
2. **Real-World Problem**: Solves actual security challenges
3. **User-Centric Design**: Clean, intuitive dashboard
4. **Scalability Story**: Explains cloud deployment
5. **Privacy-First**: Emphasizes ethical AI practices
6. **Working Demo**: Fully functional prototype

### 🤝 Team Roles

- **Backend Developer**: Flask API, face recognition service
- **Frontend Developer**: React dashboard, UI/UX
- **ML Engineer**: Anomaly detection, model optimization
- **DevOps**: Docker, deployment automation

### 📚 References

- [DeepFace Documentation](https://github.com/serengp/deepface)
- [Face Recognition Papers](https://arxiv.org/abs/1503.03832)
- [Secure QR Code Systems](https://tools.ietf.org/html/rfc3394)
- [Anomaly Detection in Time Series](https://scikit-learn.org/stable/modules/outlier_detection.html)

### 📞 Support

For issues or questions:
1. Check the API documentation
2. Review the code comments
3. Check Flask debug mode output
4. Inspect browser console for frontend errors

### 📄 License

This project is created for educational and hackathon purposes.

---

**Last Updated**: January 2026
**Version**: 2.0.0 (Simplified Prototype)
**Status**: Demo Ready
