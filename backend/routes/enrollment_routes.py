from flask import Blueprint, request, jsonify
from werkzeug.utils import secure_filename
from services.face_recognition_service import extract_face_embedding, compare_faces
import os
import tempfile
import json
from datetime import datetime
import numpy as np

enrollment_routes = Blueprint('enrollment', __name__, url_prefix='/api/enrollment')

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

# Simple file-based storage
USERS_FILE = 'enrolled_users.json'

def load_users():
    if os.path.exists(USERS_FILE):
        with open(USERS_FILE, 'r') as f:
            return json.load(f)
    return []

def save_users(users):
    with open(USERS_FILE, 'w') as f:
        json.dump(users, f, indent=2)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@enrollment_routes.route('/enroll-new-user', methods=['POST'])
def enroll_new_user():
    """
    Enroll a new user with face capture
    Expects: name, email, phone, unit, proof_type, face_image (file)
    """
    try:
        if 'face_image' not in request.files:
            return jsonify({'success': False, 'error': 'No face image provided'}), 400

        file = request.files['face_image']
        if file.filename == '':
            return jsonify({'success': False, 'error': 'No file selected'}), 400

        if not allowed_file(file.filename):
            return jsonify({'success': False, 'error': 'Invalid file type. Use PNG, JPG, JPEG, or GIF'}), 400

        # Get form data
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        phone = request.form.get('phone', '').strip()
        unit = request.form.get('unit', '').strip()
        proof_type = request.form.get('proof_type', '').lower()

        if not all([name, email, phone, unit, proof_type]):
            return jsonify({'success': False, 'error': 'Missing required fields'}), 400

        # Check if user already exists
        users = load_users()
        if any(u['email'] == email for u in users):
            return jsonify({'success': False, 'error': 'Email already registered'}), 409

        # Save temp file and extract face embedding
        temp_dir = tempfile.gettempdir()
        temp_path = os.path.join(temp_dir, secure_filename(file.filename))
        file.save(temp_path)

        try:
            embedding = extract_face_embedding(temp_path)
            if embedding is None:
                return jsonify({'success': False, 'error': 'No face detected in image'}), 400

            # Create new user (simple JSON storage)
            user_id = len(users) + 1
            new_user = {
                'id': user_id,
                'name': name,
                'email': email,
                'phone': phone,
                'unit': unit,
                'proof_type': proof_type,
                'face_embedding': embedding.tolist(),
                'enrollment_date': datetime.now().isoformat(),
                'status': 'active'
            }
            
            users.append(new_user)
            save_users(users)
            print(f'✅ User enrolled successfully: {name}')

            return jsonify({
                'success': True,
                'message': f'Successfully enrolled {name}!',
                'user_id': user_id,
                'user': {
                    'id': user_id,
                    'name': name,
                    'email': email
                }
            }), 201

        finally:
            # Clean up temp file
            if os.path.exists(temp_path):
                os.remove(temp_path)

    except Exception as e:
        print(f'❌ Enrollment error: {str(e)}')
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500

@enrollment_routes.route('/verify-user', methods=['POST'])
def verify_user():
    """
    Verify a user's face during access attempt
    Expects: user_id, face_image (file)
    """
    try:
        if 'face_image' not in request.files:
            return jsonify({'success': False, 'error': 'No face image provided'}), 400

        file = request.files['face_image']
        user_id = request.form.get('user_id')

        if not user_id:
            return jsonify({'success': False, 'error': 'User ID required'}), 400

        # Get user from MongoDB
        user = User.get_by_id(user_id)
        if not user:
            return jsonify({'success': False, 'error': 'User not found'}), 404

        # Save temp file and extract face embedding
        temp_dir = tempfile.gettempdir()
        temp_path = os.path.join(temp_dir, secure_filename(file.filename))
        file.save(temp_path)

        try:
            # Extract embedding from verification image
            verification_embedding = extract_face_embedding(temp_path)
            if verification_embedding is None:
                return jsonify({'success': False, 'error': 'No face detected in image'}), 400

            # Compare faces
            stored_embedding = user['face_embedding']
            match, confidence = compare_faces(verification_embedding, stored_embedding)

            # Log verification attempt
            verification = Verification.log(
                user_id=user_id,
                match=match,
                confidence=float(confidence),
                status='pending'
            )

            return jsonify({
                'success': True,
                'match': match,
                'confidence': float(confidence),
                'verification_id': str(verification['_id']),
                'user': {
                    'id': str(user['_id']),
                    'name': user['name'],
                    'email': user['email']
                }
            }), 200

        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@enrollment_routes.route('/search-users', methods=['GET'])
def search_users():
    """
    Search for users by name or email
    Query params: query
    """
    try:
        query = request.args.get('query', '').strip()
        if not query:
            return jsonify({'success': False, 'error': 'Search query required'}), 400

        users = User.search(query)
        return jsonify({
            'success': True,
            'users': [
                {
                    '_id': str(user['_id']),
                    'name': user['name'],
                    'email': user['email'],
                    'phone': user['phone'],
                    'unit': user['unit'],
                    'proof_type': user['proof_type'],
                    'status': user.get('status', 'active'),
                    'enrollment_date': user['enrollment_date'].isoformat() if 'enrollment_date' in user else None
                }
                for user in users
            ]
        }), 200

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@enrollment_routes.route('/verify-access', methods=['POST'])
def verify_access():
    """
    Verify a face against ALL enrolled users (camera-only verification)
    Expects: face_image (file)
    Returns: best match if found, or no match
    """
    try:
        print('🔍 Starting face verification against all users...')
        
        if 'face_image' not in request.files:
            return jsonify({'success': False, 'message': 'No face image provided'}), 400

        file = request.files['face_image']
        
        # Save temp file and extract face embedding
        temp_dir = tempfile.gettempdir()
        temp_path = os.path.join(temp_dir, secure_filename(file.filename or 'verify.jpg'))
        file.save(temp_path)

        try:
            # Extract embedding from verification image
            print('📸 Extracting face embedding from verification image...')
            verification_embedding = extract_face_embedding(temp_path)
            if verification_embedding is None:
                print('❌ No face detected in verification image')
                return jsonify({
                    'success': True,
                    'match': False,
                    'confidence': 0.0,
                    'message': 'No face detected in image'
                }), 200

            # Load all enrolled users
            users = load_users()
            print(f'📊 Loaded {len(users)} enrolled users')

            if len(users) == 0:
                return jsonify({
                    'success': True,
                    'match': False,
                    'confidence': 0.0,
                    'message': 'No users enrolled in system'
                }), 200

            # Compare with all users and find best match
            best_match = None
            best_confidence = 0.0

            for user in users:
                if 'face_embedding' not in user:
                    continue
                    
                stored_embedding = np.array(user['face_embedding'])
                is_match, confidence = compare_faces(verification_embedding, stored_embedding)
                
                print(f'  👤 {user["name"]}: {confidence:.2f} (match: {is_match})')
                
                if confidence > best_confidence:
                    best_confidence = confidence
                    best_match = user

            # Threshold for match (0.55 is defined in face_recognition_service)
            MATCH_THRESHOLD = 0.55
            
            if best_match and best_confidence >= MATCH_THRESHOLD:
                print(f'✅ Match found: {best_match["name"]} with {best_confidence:.2f} confidence')
                return jsonify({
                    'success': True,
                    'match': True,
                    'confidence': float(best_confidence),
                    'user': {
                        'id': best_match['id'],
                        'name': best_match['name'],
                        'email': best_match['email'],
                        'unit': best_match.get('unit', 'N/A')
                    },
                    'message': f'Face matched with {best_match["name"]}'
                }), 200
            else:
                print(f'❌ No match found (best: {best_confidence:.2f})')
                return jsonify({
                    'success': True,
                    'match': False,
                    'confidence': float(best_confidence),
                    'message': 'Face not recognized in system'
                }), 200

        finally:
            # Clean up temp file
            if os.path.exists(temp_path):
                os.remove(temp_path)

    except Exception as e:
        print(f'❌ Verification error: {str(e)}')
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 500

@enrollment_routes.route('/grant-access', methods=['POST'])
def grant_access():
    """
    Grant access to a verified user
    Expects: user_id, user_name, confidence, notes
    """
    try:
        data = request.get_json()
        user_id = data.get('user_id')
        user_name = data.get('user_name', 'Unknown')
        confidence = data.get('confidence', 0.0)
        notes = data.get('notes', 'Approved by security')

        print(f'✅ Access GRANTED to {user_name} (ID: {user_id}, Confidence: {confidence:.2f})')
        
        # TODO: Log to access_logs.json if needed
        
        return jsonify({
            'success': True,
            'message': f'Access granted to {user_name}'
        }), 200

    except Exception as e:
        print(f'❌ Grant access error: {str(e)}')
        return jsonify({'success': False, 'error': str(e)}), 500

@enrollment_routes.route('/deny-access', methods=['POST'])
def deny_access():
    """
    Deny access to a user
    Expects: user_id, user_name, confidence, notes
    """
    try:
        data = request.get_json()
        user_id = data.get('user_id')
        user_name = data.get('user_name', 'Unknown')
        confidence = data.get('confidence', 0.0)
        notes = data.get('notes', 'Denied by security')

        print(f'⛔ Access DENIED to {user_name} (ID: {user_id}, Confidence: {confidence:.2f})')
        
        # TODO: Log to access_logs.json if needed

        return jsonify({
            'success': True,
            'message': f'Access denied to {user_name}'
        }), 200

    except Exception as e:
        print(f'❌ Deny access error: {str(e)}')
        return jsonify({'success': False, 'error': str(e)}), 500

@enrollment_routes.route('/user-history/<user_id>', methods=['GET'])
def get_user_history(user_id):
    """
    Get verification history for a user
    """
    try:
        history = Verification.get_user_history(user_id)
        return jsonify({
            'success': True,
            'user_id': user_id,
            'history': [
                {
                    'id': str(v['_id']),
                    'timestamp': v['timestamp'].isoformat(),
                    'match': v['match'],
                    'confidence': v['confidence'],
                    'status': v['status'],
                    'notes': v.get('notes', '')
                }
                for v in history
            ]
        }), 200

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
