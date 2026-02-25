"""
Face Matching Service
Biometric face comparison using DeepFace for cross-document validation
"""
import os
import cv2
import numpy as np
from typing import List, Dict, Tuple, Optional
import config

# Try to import DeepFace, fallback to basic comparison if not available
try:
    from deepface import DeepFace
    DEEPFACE_AVAILABLE = True
except ImportError:
    DEEPFACE_AVAILABLE = False


class FaceMatchingService:
    """Service for comparing faces across documents"""
    
    def __init__(self, model_name='Facenet'):
        """
        Initialize face matching service
        
        Args:
            model_name: DeepFace model to use ('Facenet', 'VGG-Face', 'ArcFace', 'OpenFace')
        """
        self.model_name = model_name
        self.distance_metric = 'cosine'
        
        # Thresholds for different models (cosine distance)
        self.thresholds = {
            'VGG-Face': 0.40,
            'Facenet': 0.40,
            'ArcFace': 0.68,
            'OpenFace': 0.10,
            'default': 0.40
        }
    
    def compare_faces(self, face1_path: str, face2_path: str) -> Dict:
        """
        Compare two face images
        
        Args:
            face1_path: Path to first face image
            face2_path: Path to second face image
            
        Returns:
            dict with verification result, distance, and similarity percentage
        """
        if not os.path.exists(face1_path) or not os.path.exists(face2_path):
            return {
                'verified': False,
                'error': 'One or both face images not found',
                'similarity': 0.0
            }
        
        if DEEPFACE_AVAILABLE:
            return self._compare_with_deepface(face1_path, face2_path)
        else:
            return self._compare_with_histogram(face1_path, face2_path)
    
    def _compare_with_deepface(self, face1_path: str, face2_path: str) -> Dict:
        """Compare faces using DeepFace library"""
        try:
            result = DeepFace.verify(
                img1_path=face1_path,
                img2_path=face2_path,
                model_name=self.model_name,
                distance_metric=self.distance_metric,
                enforce_detection=False  # Don't fail if face detection fails
            )
            
            # Calculate similarity percentage
            threshold = self.thresholds.get(self.model_name, self.thresholds['default'])
            distance = result.get('distance', 1.0)
            
            # Convert distance to similarity (0-100%)
            similarity = max(0, (1 - distance / threshold) * 100)
            similarity = min(100, similarity)
            
            return {
                'verified': result.get('verified', False),
                'distance': distance,
                'similarity': round(similarity, 2),
                'threshold': threshold,
                'model': self.model_name,
                'method': 'deepface'
            }
            
        except Exception as e:
            # Fallback to histogram comparison
            return self._compare_with_histogram(face1_path, face2_path)
    
    def _compare_with_histogram(self, face1_path: str, face2_path: str) -> Dict:
        """Fallback face comparison using histogram correlation"""
        try:
            # Load images
            img1 = cv2.imread(face1_path)
            img2 = cv2.imread(face2_path)
            
            if img1 is None or img2 is None:
                return {
                    'verified': False,
                    'error': 'Could not load images',
                    'similarity': 0.0
                }
            
            # Resize to same dimensions
            size = (128, 128)
            img1 = cv2.resize(img1, size)
            img2 = cv2.resize(img2, size)
            
            # Convert to HSV
            hsv1 = cv2.cvtColor(img1, cv2.COLOR_BGR2HSV)
            hsv2 = cv2.cvtColor(img2, cv2.COLOR_BGR2HSV)
            
            # Calculate histograms
            h_bins, s_bins = 50, 60
            histSize = [h_bins, s_bins]
            h_ranges = [0, 180]
            s_ranges = [0, 256]
            ranges = h_ranges + s_ranges
            channels = [0, 1]
            
            hist1 = cv2.calcHist([hsv1], channels, None, histSize, ranges, accumulate=False)
            hist2 = cv2.calcHist([hsv2], channels, None, histSize, ranges, accumulate=False)
            
            cv2.normalize(hist1, hist1, alpha=0, beta=1, norm_type=cv2.NORM_MINMAX)
            cv2.normalize(hist2, hist2, alpha=0, beta=1, norm_type=cv2.NORM_MINMAX)
            
            # Compare histograms using correlation
            correlation = cv2.compareHist(hist1, hist2, cv2.HISTCMP_CORREL)
            
            # Convert to percentage (correlation ranges from -1 to 1)
            similarity = max(0, (correlation + 1) / 2 * 100)
            
            # Threshold for histogram comparison
            threshold = 60.0
            verified = similarity >= threshold
            
            return {
                'verified': verified,
                'similarity': round(similarity, 2),
                'threshold': threshold,
                'method': 'histogram',
                'note': 'Using basic histogram comparison (install deepface for better accuracy)'
            }
            
        except Exception as e:
            return {
                'verified': False,
                'error': str(e),
                'similarity': 0.0
            }
    
    def compare_multiple_faces(self, face_paths: List[str]) -> Dict:
        """
        Compare multiple faces to check if they belong to the same person
        
        Args:
            face_paths: List of paths to face images
            
        Returns:
            dict with overall match result and pairwise comparisons
        """
        if len(face_paths) < 2:
            return {
                'verified': True if len(face_paths) == 1 else False,
                'message': 'Need at least 2 faces to compare',
                'comparisons': []
            }
        
        comparisons = []
        all_verified = True
        total_similarity = 0
        comparison_count = 0
        
        # Compare each pair
        for i in range(len(face_paths)):
            for j in range(i + 1, len(face_paths)):
                result = self.compare_faces(face_paths[i], face_paths[j])
                
                comparison = {
                    'face1': os.path.basename(face_paths[i]),
                    'face2': os.path.basename(face_paths[j]),
                    'verified': result.get('verified', False),
                    'similarity': result.get('similarity', 0.0)
                }
                comparisons.append(comparison)
                
                if not result.get('verified', False):
                    all_verified = False
                
                total_similarity += result.get('similarity', 0.0)
                comparison_count += 1
        
        # Calculate average similarity
        avg_similarity = total_similarity / comparison_count if comparison_count > 0 else 0
        
        return {
            'verified': all_verified,
            'average_similarity': round(avg_similarity, 2),
            'total_comparisons': comparison_count,
            'comparisons': comparisons,
            'verdict': 'SAME PERSON' if all_verified else 'DIFFERENT PERSONS'
        }


def extract_and_compare_faces(documents: List[Dict]) -> Dict:
    """
    Extract faces from multiple documents and compare them
    
    Args:
        documents: List of document dicts with 'face_image' path
        
    Returns:
        Face matching results
    """
    from services.face_service import extract_face
    
    face_paths = []
    doc_face_map = []
    
    for doc in documents:
        image_path = doc.get('image_path') or doc.get('file_path')
        if not image_path:
            continue
        
        # Extract face from document
        result = extract_face(image_path)
        if result.get('success') and result.get('path'):
            face_paths.append(result['path'])
            doc_face_map.append({
                'document_id': doc.get('id'),
                'document_type': doc.get('type'),
                'face_path': result['path'],
                'quality_score': result.get('quality_score', 0)
            })
    
    if len(face_paths) < 2:
        return {
            'verified': len(face_paths) == 1,
            'message': f'Found {len(face_paths)} face(s). Need at least 2 for comparison.',
            'faces_extracted': doc_face_map,
            'comparisons': []
        }
    
    # Compare faces
    service = FaceMatchingService()
    match_result = service.compare_multiple_faces(face_paths)
    
    return {
        **match_result,
        'faces_extracted': doc_face_map
    }


def get_face_embedding(face_path: str) -> Optional[List[float]]:
    """
    Get face embedding vector for a face image
    
    Args:
        face_path: Path to face image
        
    Returns:
        List of floats representing face embedding, or None
    """
    if not DEEPFACE_AVAILABLE:
        return None
    
    try:
        embedding = DeepFace.represent(
            img_path=face_path,
            model_name='Facenet',
            enforce_detection=False
        )
        
        if embedding and len(embedding) > 0:
            return embedding[0].get('embedding')
        
        return None
    except Exception:
        return None


# Singleton instance
_face_matching_service = None


def get_face_matching_service() -> FaceMatchingService:
    """Get or create face matching service singleton"""
    global _face_matching_service
    if _face_matching_service is None:
        _face_matching_service = FaceMatchingService()
    return _face_matching_service
