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
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
INSTANCE_DIR = os.path.join(BASE_DIR, 'instance')
USERS_FILE = os.path.join(INSTANCE_DIR, 'enrolled_users.json')
LEGACY_USERS_FILE = os.path.join(BASE_DIR, 'enrolled_users.json')

def load_users():
    # Prefer instance/ storage; fall back to legacy path for existing setups.
    for path in (USERS_FILE, LEGACY_USERS_FILE):
        if os.path.exists(path):
            with open(path, 'r') as f:
                return json.load(f)
    return []

def save_users(users):
    os.makedirs(INSTANCE_DIR, exist_ok=True)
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
    Verify a user's face against their enrolled embedding
    Expects: user_id, face_image (file)
    """
    try:
        if 'face_image' not in request.files:
            return jsonify({'success': False, 'error': 'No face image provided'}), 400

        file = request.files['face_image']
        user_id = request.form.get('user_id')

        if not user_id:
            return jsonify({'success': False, 'error': 'User ID required'}), 400

        users = load_users()
        try:
            user_id_int = int(user_id)
        except Exception:
            return jsonify({'success': False, 'error': 'Invalid user_id'}), 400

        user = next((u for u in users if int(u.get('id', -1)) == user_id_int), None)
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

            stored_embedding = user.get('face_embedding')
            if stored_embedding is None:
                return jsonify({'success': False, 'error': 'User has no enrolled face'}), 400

            match, confidence = compare_faces(verification_embedding, np.array(stored_embedding))

            return jsonify({
                'success': True,
                'match': match,
                'confidence': float(confidence),
                'user': {
                    'id': user.get('id'),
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

        users = load_users()
        query_lower = query.lower()
        matched = [
            u for u in users
            if query_lower in str(u.get('name', '')).lower() or query_lower in str(u.get('email', '')).lower()
        ]
        return jsonify({
            'success': True,
            'users': [
                {
                    'id': user.get('id'),
                    'name': user.get('name'),
                    'email': user.get('email'),
                    'phone': user.get('phone'),
                    'unit': user.get('unit'),
                    'proof_type': user.get('proof_type'),
                    'status': user.get('status', 'active'),
                    'enrollment_date': user.get('enrollment_date')
                }
                for user in matched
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
        # This demo build does not persist verification history.
        return jsonify({
            'success': True,
            'user_id': user_id,
            'history': []
        }), 200

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
