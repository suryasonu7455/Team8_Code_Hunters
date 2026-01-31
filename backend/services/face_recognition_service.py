"""Face Recognition Service - Core ML Module.

This project originally referenced DeepFace, but that dependency is not guaranteed
to be installed in demo environments. To keep the system demo-proof, this module
implements a lightweight OpenCV-based embedding + cosine similarity comparison.
"""

import logging
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def _cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    if denom <= 0:
        return 0.0
    return float(np.dot(a, b) / denom)


# ============================================================================
# STANDALONE FUNCTIONS FOR ENROLLMENT/VERIFICATION WORKFLOW
# ============================================================================

def extract_face_embedding(image_path: str) -> Optional[np.ndarray]:
    """Extract a simple face embedding using OpenCV Haar Cascade.

    Returns a normalized vector of shape (128,) or None if no face is detected.
    """
    try:
        image = cv2.imread(image_path)
        if image is None:
            logger.warning(f"❌ Failed to load image: {image_path}")
            return None

        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        )
        faces = face_cascade.detectMultiScale(
            gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30)
        )

        if len(faces) == 0:
            return None

        (x, y, w, h) = max(faces, key=lambda f: f[2] * f[3])
        face_roi = image[y:y + h, x:x + w]

        face_resized = cv2.resize(face_roi, (128, 128))
        face_gray = cv2.cvtColor(face_resized, cv2.COLOR_BGR2GRAY)

        embedding = cv2.calcHist([face_gray], [0], None, [128], [0, 256]).flatten()
        norm = np.linalg.norm(embedding)
        if norm > 0:
            embedding = embedding / norm

        return embedding.astype(np.float32)
    except Exception as e:
        logger.error(f"Error extracting face embedding: {str(e)}")
        return None


def compare_faces(embedding1, embedding2, threshold: float = 0.55) -> Tuple[bool, float]:
    """Compare two embeddings and return (match, confidence).

    Confidence is normalized to [0, 1] from cosine similarity.
    """
    try:
        emb1 = np.array(embedding1, dtype=np.float32).flatten()
        emb2 = np.array(embedding2, dtype=np.float32).flatten()

        if emb1.shape != emb2.shape:
            min_size = min(emb1.shape[0], emb2.shape[0])
            emb1 = emb1[:min_size]
            emb2 = emb2[:min_size]

        similarity = _cosine_similarity(emb1, emb2)
        confidence = (similarity + 1.0) / 2.0
        match = confidence >= threshold
        return bool(match), float(confidence)
    except Exception as e:
        logger.error(f"Error comparing faces: {str(e)}")
        return False, 0.0

class FaceRecognitionService:
    """Service for face recognition and verification"""
    
    def __init__(self, model_name: str = 'opencv_hist_128', threshold: float = 0.55):
        """
        Initialize face recognition service
        
        Args:
            model_name: Face embedding model to use
            threshold: Similarity threshold for face matching (0-1)
        """
        self.model_name = model_name
        self.threshold = threshold
        self.detector_backend = 'opencv'
        logger.info(f"🔍 Face Recognition Service initialized with {model_name}")
    
    def extract_face_embedding(self, image_path: str) -> Optional[Dict]:
        """
        Extract face embedding from image
        
        Args:
            image_path: Path to image file
            
        Returns:
            Dictionary with embedding and metadata, or None if no face detected
        """
        embedding = extract_face_embedding(image_path)
        if embedding is None:
            return None

        return {
            'embedding': embedding.tolist(),
            'model': self.model_name,
            'detector': self.detector_backend,
            'method': 'haar_hist',
            'success': True,
        }
    
    def compare_faces(self, image1_path: str, image2_path: str) -> Tuple[float, bool]:
        """
        Compare two face images and calculate similarity
        
        Args:
            image1_path: Path to first image
            image2_path: Path to second image (typically credential)
            
        Returns:
            Tuple of (similarity_score, is_match)
        """
        emb1 = extract_face_embedding(image1_path)
        emb2 = extract_face_embedding(image2_path)
        if emb1 is None or emb2 is None:
            return 1.0, False

        is_match, confidence = compare_faces(emb1, emb2, threshold=self.threshold)
        similarity = (confidence * 2.0) - 1.0
        distance = float(max(0.0, 1.0 - similarity))
        return distance, bool(is_match)

    def compare_embeddings(self, embedding1, embedding2) -> Dict:
        """Compare embeddings and return a structured result."""
        is_match, confidence = compare_faces(embedding1, embedding2, threshold=self.threshold)
        similarity = (confidence * 2.0) - 1.0
        distance = float(max(0.0, 1.0 - similarity))
        return {
            'verified': bool(is_match),
            'confidence': float(confidence),
            'distance': float(distance),
            'threshold': float(self.threshold),
            'model': self.model_name,
            'method': 'haar_hist',
        }
    
    def verify_identity(self, live_image_path: str, credential_image_path: str) -> Dict:
        """
        Verify if live face matches credential image
        
        Args:
            live_image_path: Path to live capture image
            credential_image_path: Path to credential photo
            
        Returns:
            Dictionary with verification results
        """
        distance, is_match = self.compare_faces(live_image_path, credential_image_path)
        confidence = 1 - distance if distance < 1 else 0
        return {
            'verified': bool(is_match),
            'confidence': float(confidence),
            'distance': float(distance),
            'threshold': float(self.threshold),
            'match_status': 'MATCH' if is_match else 'MISMATCH',
            'risk_level': self._assess_risk_level(confidence, bool(is_match)),
            'model': self.model_name,
            'method': 'haar_hist',
        }
    
    def _assess_risk_level(self, confidence: float, is_match: bool) -> str:
        """
        Assess risk level based on match results
        
        Args:
            confidence: Confidence score (0-1)
            is_match: Whether faces matched
            
        Returns:
            Risk level: LOW, MEDIUM, HIGH, CRITICAL
        """
        if not is_match:
            return 'CRITICAL'  # Face doesn't match credential
        
        if confidence >= 0.95:
            return 'LOW'
        elif confidence >= 0.85:
            return 'MEDIUM'
        elif confidence >= 0.70:
            return 'HIGH'
        else:
            return 'CRITICAL'
    
    def detect_face_spoofing(self, image_path: str) -> Dict:
        """
        Detect potential face spoofing (photo, video, mask)
        
        Args:
            image_path: Path to image
            
        Returns:
            Dictionary with spoofing analysis
        """
        try:
            img = cv2.imread(image_path)
            if img is None:
                return {'is_spoofed': True, 'confidence': 0.0, 'reason': 'Invalid image'}
            
            # Analyze image for spoofing indicators.
            # NOTE: This is a lightweight heuristic, not a perfect liveness model.
            analysis = {
                'is_spoofed': False,
                'confidence': 0.0,
                'indicators': [],
                'details': {}
            }
            
            # Check for Laplacian variance (blurry images often indicate spoofing)
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
            
            analysis['details']['laplacian_variance'] = float(laplacian_var)
            if laplacian_var < 60:
                analysis['indicators'].append('very_low_image_sharpness')
                analysis['confidence'] += 0.55
            elif laplacian_var < 110:
                analysis['indicators'].append('low_image_sharpness')
                analysis['confidence'] += 0.25

            mean_brightness = float(np.mean(gray))
            analysis['details']['mean_brightness'] = mean_brightness
            if mean_brightness < 35:
                analysis['indicators'].append('too_dark')
                analysis['confidence'] += 0.25
            elif mean_brightness > 220:
                analysis['indicators'].append('too_bright')
                analysis['confidence'] += 0.25

            analysis['confidence'] = float(min(1.0, analysis['confidence']))
            analysis['is_spoofed'] = bool(analysis['confidence'] >= 0.7)
            
            # Additional spoofing checks could be added here
            
            return analysis
        except Exception as e:
            logger.error(f"❌ Spoofing detection failed: {str(e)}")
            return {'is_spoofed': True, 'confidence': 0.0, 'reason': str(e)}

    def _detect_face_box(self, image_bgr: np.ndarray) -> Optional[Tuple[int, int, int, int]]:
        gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
        face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(50, 50))
        if len(faces) == 0:
            return None
        (x, y, w, h) = max(faces, key=lambda f: f[2] * f[3])
        return int(x), int(y), int(w), int(h)

    def _laplacian_variance(self, gray: np.ndarray) -> float:
        return float(cv2.Laplacian(gray, cv2.CV_64F).var())

    def pick_best_frame(self, image_paths: List[str]) -> Optional[str]:
        """Pick the sharpest frame (highest Laplacian variance)."""
        best_path = None
        best_score = -1.0
        for p in image_paths:
            img = cv2.imread(p)
            if img is None:
                continue
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            score = self._laplacian_variance(gray)
            if score > best_score:
                best_score = score
                best_path = p
        return best_path

    def detect_liveness_from_frames(self, image_paths: List[str]) -> Dict:
        """Lightweight liveness checks using multiple frames.

        This is NOT a perfect spoof detector. It is a practical demo-friendly
        defense to reduce obvious replay attacks (single photo/screen stills).

        Returns:
          {
            "is_live": bool,
            "score": float (0..1),
            "reasons": [...],
            "details": {...}
          }
        """
        reasons: List[str] = []
        details: Dict = {}

        if len(image_paths) < 3:
            return {
                'is_live': False,
                'score': 0.0,
                'reasons': ['INSUFFICIENT_FRAMES'],
                'details': {'frames': len(image_paths)}
            }

        frames_gray = []
        boxes = []
        sharpness = []

        for p in image_paths:
            img = cv2.imread(p)
            if img is None:
                continue
            box = self._detect_face_box(img)
            if box is None:
                boxes.append(None)
                frames_gray.append(None)
                sharpness.append(0.0)
                continue
            x, y, w, h = box
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            roi = gray[y:y + h, x:x + w]
            frames_gray.append(roi)
            boxes.append(box)
            sharpness.append(self._laplacian_variance(roi))

        valid_idxs = [i for i, b in enumerate(boxes) if b is not None and frames_gray[i] is not None]
        if len(valid_idxs) < 2:
            return {
                'is_live': False,
                'score': 0.0,
                'reasons': ['NO_FACE_DETECTED_IN_FRAMES'],
                'details': {'frames': len(image_paths), 'valid_faces': len(valid_idxs)}
            }

        # Bounding box motion + scale changes
        centers = []
        areas = []
        for i in valid_idxs:
            x, y, w, h = boxes[i]
            centers.append((x + w / 2.0, y + h / 2.0))
            areas.append(float(w * h))

        center_motion = 0.0
        for i in range(1, len(centers)):
            dx = centers[i][0] - centers[i - 1][0]
            dy = centers[i][1] - centers[i - 1][1]
            center_motion += float(np.sqrt(dx * dx + dy * dy))
        center_motion = center_motion / max(1, (len(centers) - 1))

        area_change = 0.0
        for i in range(1, len(areas)):
            prev = areas[i - 1]
            cur = areas[i]
            if prev > 0:
                area_change += abs(cur - prev) / prev
        area_change = area_change / max(1, (len(areas) - 1))

        # Optical flow motion inside the face ROI (captures subtle live motion)
        flow_motion = 0.0
        flow_pairs = 0
        for j in range(1, len(valid_idxs)):
            a = frames_gray[valid_idxs[j - 1]]
            b = frames_gray[valid_idxs[j]]
            if a is None or b is None:
                continue
            a2 = cv2.resize(a, (160, 160))
            b2 = cv2.resize(b, (160, 160))
            flow = cv2.calcOpticalFlowFarneback(a2, b2, None, 0.5, 2, 15, 3, 5, 1.1, 0)
            mag, _ang = cv2.cartToPolar(flow[..., 0], flow[..., 1])
            flow_motion += float(np.mean(mag))
            flow_pairs += 1
        flow_motion = flow_motion / max(1, flow_pairs)

        # Quality gates
        median_sharp = float(np.median([sharpness[i] for i in valid_idxs]))

        details.update({
            'center_motion_px': float(center_motion),
            'area_change_ratio': float(area_change),
            'flow_motion': float(flow_motion),
            'median_face_sharpness': float(median_sharp),
            'valid_faces': int(len(valid_idxs)),
            'frames': int(len(image_paths)),
        })

        # Heuristic thresholds tuned for webcam-style captures.
        # These reduce obvious replay (still photo) but are not foolproof.
        if median_sharp < 25:
            reasons.append('LOW_FACE_SHARPNESS')

        # Block only when motion is consistently very low.
        if flow_motion < 0.25 and center_motion < 1.2 and area_change < 0.015:
            reasons.append('LOW_MOTION_SUSPECTED_REPLAY')

        # Compute a simple score
        score = 1.0
        if 'LOW_FACE_SHARPNESS' in reasons:
            score -= 0.35
        if 'LOW_MOTION_SUSPECTED_REPLAY' in reasons:
            score -= 0.65
        score = float(max(0.0, min(1.0, score)))

        is_live = len(reasons) == 0
        return {
            'is_live': bool(is_live),
            'score': float(score),
            'reasons': reasons,
            'details': details,
        }
    
    def extract_and_store_embedding(self, image_path: str, user_id: int) -> bool:
        """
        Extract embedding and store in database
        
        Args:
            image_path: Path to image
            user_id: User ID to store embedding for
            
        Returns:
            Success status
        """
        embedding_data = self.extract_face_embedding(image_path)
        
        if embedding_data:
            # In real implementation, store this in database
            # For now, return success
            return True
        return False
