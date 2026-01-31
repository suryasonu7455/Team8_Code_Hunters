"""
Access Control and Verification Routes
Core identity verification and entry control endpoints
"""

from flask import Blueprint, request, jsonify
from datetime import datetime
import logging
import json
import os

# Import db and models
from database.models import db, User, Credential, AccessLog, SuspiciousActivity

logger = logging.getLogger(__name__)

access_bp = Blueprint('access', __name__)

@access_bp.route('/verify-access', methods=['POST'])
def verify_access():
    # DEBUG: Log incoming files and form fields
    print('--- /verify-access DEBUG ---')
    print('request.files:', list(request.files.keys()))
    print('request.form:', dict(request.form))
    print('request.content_type:', request.content_type)
    print('--------------------------')
    """
    Main access verification endpoint - verifies face against enrolled user.

        Supported inputs:
        - JSON (base64 data URL):
            {
                "user_id": 1,                      // optional
                "live_image_path": "data:image/jpeg;base64,...",
                "face_image_data": "data:image/jpeg;base64,...", // alias
                "entry_point": "Web"              // optional
            }
        - multipart/form-data:
            user_id=<id>                          // optional
            face_images=<file> (repeat 3-8 times) // preferred for liveness
            face_image=<file>                     // legacy single image
            entry_point=<optional>
    """
    temp_image_path = None
    temp_frame_paths = []
    try:
        data = request.get_json(silent=True) or {}

        # Accept both JSON and multipart.
        # If user_id is omitted, we do 1:N recognition (identify the person).
        user_id = data.get('user_id') or request.form.get('user_id')
        entry_point = data.get('entry_point') or request.form.get('entry_point') or 'Web'
        live_image_path = data.get('live_image_path') or data.get('face_image_data')

        if user_id is not None and user_id != '':
            try:
                user_id = int(user_id)
            except Exception:
                return jsonify({'error': 'Invalid user_id'}), 400
        else:
            user_id = None

        # If multipart, save file(s) to temp paths
        import tempfile
        temp_dir = tempfile.gettempdir()

        # Preferred: multiple frames for liveness
        frame_files = request.files.getlist('face_images') if request.files else []
        if frame_files:
            for idx, f in enumerate(frame_files[:8]):
                if not f or f.filename == '':
                    continue
                p = os.path.join(temp_dir, f'verify_frame_{idx}_{datetime.now().timestamp()}.jpg')
                f.save(p)
                temp_frame_paths.append(p)
        elif 'face_image' in request.files:
            f = request.files['face_image']
            if not f or f.filename == '':
                return jsonify({'error': 'Face image not provided'}), 400
            temp_image_path = os.path.join(temp_dir, f'verify_{datetime.now().timestamp()}.jpg')
            f.save(temp_image_path)
            live_image_path = temp_image_path

        # Handle base64 images
        if live_image_path and isinstance(live_image_path, str) and live_image_path.startswith('data:image'):
            import base64
            import os
            import tempfile
            image_data = live_image_path.split(',')[1]
            image_bytes = base64.b64decode(image_data)
            temp_dir = tempfile.gettempdir()
            temp_image_path = os.path.join(temp_dir, f'verify_{datetime.now().timestamp()}.jpg')
            with open(temp_image_path, 'wb') as f:
                f.write(image_bytes)
            live_image_path = temp_image_path

        # Decide which paths we will use
        if temp_frame_paths:
            # We'll pick the best frame for matching after liveness check
            live_image_path = None

        if not live_image_path and not temp_frame_paths:
            return jsonify({'error': 'Face image is required'}), 400

        from services.face_recognition_service import FaceRecognitionService
        face_service = FaceRecognitionService()

        reason_codes = []
        face_method = None

        require_liveness = os.getenv('REQUIRE_LIVENESS', 'true').lower() in ('1', 'true', 'yes')
        liveness_result = None

        # Liveness / anti-replay check
        if require_liveness:
            if not temp_frame_paths:
                return jsonify({
                    'access_granted': False,
                    'decision': 'BLOCKED',
                    'reason_codes': ['LIVENESS_REQUIRED'],
                    'identified_user': None,
                    'confidence': 0.0,
                    'timestamp': datetime.utcnow().isoformat(),
                }), 403

            liveness_result = face_service.detect_liveness_from_frames(temp_frame_paths)
            if not liveness_result.get('is_live', False):
                reason_codes.extend(['SPOOFING_SUSPECTED'] + list(liveness_result.get('reasons', [])))

                access_log = AccessLog(
                    user_id=None,
                    entry_point=entry_point,
                    access_status='denied',
                    face_match_confidence=0.0,
                    credential_valid=True,
                    notes=f"Decision=BLOCKED; Reasons={','.join(reason_codes)}"
                )
                db.session.add(access_log)
                db.session.flush()

                suspicious = SuspiciousActivity(
                    access_log_id=access_log.id,
                    incident_type='spoofing_suspected',
                    severity='high',
                    description='Liveness checks failed; possible photo/screen replay',
                    evidence=json.dumps({'liveness': liveness_result, 'reasons': reason_codes})
                )
                db.session.add(suspicious)
                db.session.commit()

                return jsonify({
                    'access_granted': False,
                    'decision': 'BLOCKED',
                    'reason_codes': reason_codes,
                    'identified_user': None,
                    'confidence': 0.0,
                    'liveness': liveness_result,
                    'timestamp': datetime.utcnow().isoformat(),
                }), 403

            # Use the sharpest frame for embedding/matching
            best_frame = face_service.pick_best_frame(temp_frame_paths)
            if not best_frame:
                return jsonify({
                    'access_granted': False,
                    'decision': 'BLOCKED',
                    'reason_codes': ['NO_VALID_FRAMES'],
                    'identified_user': None,
                    'confidence': 0.0,
                    'timestamp': datetime.utcnow().isoformat(),
                }), 403
            live_image_path = best_frame

        # Single-frame spoofing heuristic (when liveness is disabled)
        if not require_liveness and live_image_path:
            spoof = face_service.detect_face_spoofing(live_image_path)
            if spoof.get('is_spoofed'):
                reason_codes.append('SPOOFING_SUSPECTED')
                reason_codes.extend(spoof.get('indicators', []) or [])

        live_embedding_data = face_service.extract_face_embedding(live_image_path)
        if not live_embedding_data:
            reason_codes.append('NO_FACE_DETECTED')
            decision_label = 'BLOCKED'
            access_log = AccessLog(
                user_id=None,
                entry_point=entry_point,
                access_status='denied',
                face_match_confidence=0.0,
                credential_valid=True,
                notes=f"Decision={decision_label}; Reasons={','.join(reason_codes)}"
            )
            db.session.add(access_log)
            db.session.flush()
            suspicious = SuspiciousActivity(
                access_log_id=access_log.id,
                incident_type='verification_failed',
                severity='high',
                description='Access attempt denied',
                evidence=json.dumps({'reasons': reason_codes})
            )
            db.session.add(suspicious)
            db.session.commit()
            return jsonify({
                'access_granted': False,
                'decision': decision_label,
                'reason_codes': reason_codes,
                'identified_user': None,
                'entry_point': entry_point,
                'timestamp': datetime.utcnow().isoformat(),
                'liveness': liveness_result,
            }), 403

        face_method = live_embedding_data.get('method')

        if user_id is not None:
            user = User.query.get(user_id)
            if not user:
                return jsonify({'access_granted': False, 'reason_codes': ['USER_NOT_FOUND']}), 404
            candidates = [user]
        else:
            candidates = User.query.filter(User.is_active == True, User.face_embedding.isnot(None)).all()
            if not candidates:
                return jsonify({'access_granted': False, 'reason_codes': ['NO_USERS_ENROLLED']}), 200

        best_user = None
        best_confidence = 0.0
        best_verified = False

        for cand in candidates:
            if not cand or not cand.face_embedding:
                continue
            try:
                stored_embedding = json.loads(cand.face_embedding)
                comparison = face_service.compare_embeddings(live_embedding_data['embedding'], stored_embedding)
                conf = float(comparison.get('confidence', 0.0))
                if conf > best_confidence:
                    best_confidence = conf
                    best_user = cand
                    best_verified = bool(comparison.get('verified'))
            except Exception:
                continue

        access_granted = bool(best_user and best_verified)
        if not access_granted:
            reason_codes.append('FACE_MISMATCH' if user_id is not None else 'FACE_NOT_RECOGNIZED')

        decision_label = 'ALLOWED' if access_granted else 'BLOCKED'
        matched_user = best_user if access_granted else None

        access_log = AccessLog(
            user_id=(matched_user.id if matched_user else None),
            entry_point=entry_point,
            access_status='granted' if access_granted else 'denied',
            face_match_confidence=float(best_confidence),
            credential_valid=True,
            notes=f"Decision={decision_label}; Reasons={','.join(reason_codes) if reason_codes else 'NONE'}"
        )
        db.session.add(access_log)
        db.session.flush()

        if not access_granted:
            evidence_payload = {
                'face_confidence': float(best_confidence),
                'reasons': reason_codes,
                'face_method': face_method,
                'best_candidate_user_id': (best_user.id if best_user else None),
            }
            suspicious = SuspiciousActivity(
                access_log_id=access_log.id,
                incident_type='verification_failed',
                severity='high',
                description='Access attempt denied',
                evidence=json.dumps(evidence_payload)
            )
            db.session.add(suspicious)

        db.session.commit()

        return jsonify({
            'access_granted': access_granted,
            'decision': decision_label,
            'reason_codes': reason_codes,
            'identified_user': matched_user.to_dict() if matched_user else None,
            'confidence': float(best_confidence),
            'entry_point': entry_point,
            'timestamp': datetime.utcnow().isoformat(),
            'liveness': liveness_result,
            'verification_details': {
                'face_method': face_method,
            }
        }), 200 if access_granted else 403
    
    except Exception as e:
        logger.error(f"❌ Access verification failed: {str(e)}")
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

    finally:
        # Clean up any temporary image file we created
        try:
            import os
            if temp_image_path and os.path.exists(temp_image_path):
                os.remove(temp_image_path)
            for p in temp_frame_paths:
                if p and os.path.exists(p):
                    os.remove(p)
        except Exception:
            pass

@access_bp.route('/access-history/<int:user_id>', methods=['GET'])
def get_access_history(user_id: int):
    """Get access history for a specific user"""
    try:
        limit = request.args.get('limit', 50, type=int)
        logs = AccessLog.query.filter_by(user_id=user_id).order_by(
            AccessLog.timestamp.desc()
        ).limit(limit).all()
        
        return jsonify({
            'user_id': user_id,
            'total_records': len(logs),
            'access_logs': [log.to_dict() for log in logs]
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@access_bp.route('/all-access-logs', methods=['GET'])
def get_all_access_logs():
    """Get all access logs with optional filtering"""
    try:
        status = request.args.get('status')  # granted or denied
        limit = request.args.get('limit', 100, type=int)
        
        query = AccessLog.query.order_by(AccessLog.timestamp.desc())
        
        if status:
            query = query.filter_by(access_status=status)
        
        logs = query.limit(limit).all()
        
        return jsonify({
            'total_records': len(logs),
            'access_logs': [log.to_dict() for log in logs]
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@access_bp.route('/access-stats', methods=['GET'])
def get_access_stats():
    """Get access statistics and trends"""
    try:
        total_attempts = AccessLog.query.count()
        granted = AccessLog.query.filter_by(access_status='granted').count()
        denied = AccessLog.query.filter_by(access_status='denied').count()
        
        return jsonify({
            'total_access_attempts': total_attempts,
            'granted_access': granted,
            'denied_access': denied,
            'grant_rate': f"{(granted/total_attempts*100):.1f}%" if total_attempts > 0 else "0%"
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500
