"""
Deepfake Detection Service
Detects AI-generated or manipulated faces using multiple techniques:
1. Frequency domain analysis (FFT)
2. Face texture analysis
3. Artifact detection
4. Consistency checks
"""
import cv2
import numpy as np
from PIL import Image
import os
import config


def analyze_frequency_domain(face_image):
    """
    Analyze frequency domain characteristics using FFT
    Deepfakes often have distinctive frequency patterns
    """
    try:
        # Convert to grayscale if needed
        if len(face_image.shape) == 3:
            gray = cv2.cvtColor(face_image, cv2.COLOR_BGR2GRAY)
        else:
            gray = face_image
        
        # Resize for consistent analysis
        gray = cv2.resize(gray, (128, 128))
        
        # Apply FFT
        f_transform = np.fft.fft2(gray)
        f_shift = np.fft.fftshift(f_transform)
        magnitude_spectrum = np.abs(f_shift)
        
        # Analyze frequency distribution
        # Deepfakes often have unusual high-frequency patterns
        h, w = magnitude_spectrum.shape
        center_h, center_w = h // 2, w // 2
        
        # Low frequency region (center)
        low_freq_region = magnitude_spectrum[center_h-16:center_h+16, center_w-16:center_w+16]
        low_freq_energy = np.sum(low_freq_region)
        
        # High frequency region (edges)
        high_freq_energy = np.sum(magnitude_spectrum) - low_freq_energy
        
        # Ratio analysis
        total_energy = np.sum(magnitude_spectrum)
        if total_energy > 0:
            high_freq_ratio = high_freq_energy / total_energy
        else:
            high_freq_ratio = 0
        
        # Deepfakes often have lower high-frequency content
        # or unusual patterns in high-frequency regions
        suspicion_score = 0
        
        # Check for unusual frequency distribution
        if high_freq_ratio < 0.3:
            suspicion_score += 0.3  # Too smooth, possibly generated
        elif high_freq_ratio > 0.9:
            suspicion_score += 0.2  # Too noisy, possibly manipulated
        
        return {
            'high_freq_ratio': round(high_freq_ratio, 4),
            'low_freq_energy': round(float(low_freq_energy), 2),
            'suspicion_score': round(suspicion_score, 2)
        }
        
    except Exception as e:
        return {
            'error': str(e),
            'suspicion_score': 0
        }


def analyze_face_texture(face_image):
    """
    Analyze face texture for artifacts and inconsistencies
    Deepfakes often have texture anomalies
    """
    try:
        if len(face_image.shape) == 3:
            gray = cv2.cvtColor(face_image, cv2.COLOR_BGR2GRAY)
        else:
            gray = face_image
        
        # Resize for consistent analysis
        gray = cv2.resize(gray, (128, 128))
        
        # Calculate texture features using Local Binary Patterns (simplified)
        # Compute gradients
        gradient_x = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
        gradient_y = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
        
        # Gradient magnitude
        gradient_mag = np.sqrt(gradient_x**2 + gradient_y**2)
        
        # Texture statistics
        texture_mean = np.mean(gradient_mag)
        texture_std = np.std(gradient_mag)
        texture_uniformity = texture_std / (texture_mean + 1e-6)
        
        # Laplacian for blur detection
        laplacian = cv2.Laplacian(gray, cv2.CV_64F)
        laplacian_var = laplacian.var()
        
        suspicion_score = 0
        
        # Very uniform texture can indicate synthetic generation
        if texture_uniformity < 0.3:
            suspicion_score += 0.25
        
        # Very blurry faces are suspicious
        if laplacian_var < 100:
            suspicion_score += 0.2
        
        # Check for unusual smoothness
        if texture_std < 10:
            suspicion_score += 0.15
        
        return {
            'texture_uniformity': round(texture_uniformity, 4),
            'texture_std': round(texture_std, 2),
            'blur_score': round(laplacian_var, 2),
            'suspicion_score': round(suspicion_score, 2)
        }
        
    except Exception as e:
        return {
            'error': str(e),
            'suspicion_score': 0
        }


def detect_compression_artifacts(face_image):
    """
    Detect compression artifacts that may indicate manipulation
    """
    try:
        if len(face_image.shape) == 3:
            gray = cv2.cvtColor(face_image, cv2.COLOR_BGR2GRAY)
        else:
            gray = face_image
        
        # Resize for consistent analysis
        gray = cv2.resize(gray, (128, 128))
        
        # Look for blocking artifacts (8x8 JPEG blocks)
        h, w = gray.shape
        block_differences = []
        
        for i in range(0, h - 8, 8):
            for j in range(0, w - 8, 8):
                block = gray[i:i+8, j:j+8]
                if i + 16 <= h:
                    next_block = gray[i+8:i+16, j:j+8]
                    diff = np.abs(np.mean(block) - np.mean(next_block))
                    block_differences.append(diff)
        
        if block_differences:
            blocking_score = np.std(block_differences)
        else:
            blocking_score = 0
        
        suspicion_score = 0
        
        # Very regular blocking suggests manipulation
        if blocking_score < 5:
            suspicion_score += 0.15
        elif blocking_score > 30:
            suspicion_score += 0.1
        
        return {
            'blocking_score': round(blocking_score, 2),
            'suspicion_score': round(suspicion_score, 2)
        }
        
    except Exception as e:
        return {
            'error': str(e),
            'suspicion_score': 0
        }


def analyze_color_consistency(face_image):
    """
    Check for color inconsistencies that may indicate face swapping
    """
    try:
        if len(face_image.shape) != 3:
            return {'suspicion_score': 0, 'error': 'Grayscale image'}
        
        # Convert to different color spaces
        hsv = cv2.cvtColor(face_image, cv2.COLOR_BGR2HSV)
        lab = cv2.cvtColor(face_image, cv2.COLOR_BGR2LAB)
        
        # Resize for consistent analysis
        hsv = cv2.resize(hsv, (128, 128))
        lab = cv2.resize(lab, (128, 128))
        
        # Analyze skin tone consistency
        h, s, v = cv2.split(hsv)
        l, a, b = cv2.split(lab)
        
        # Check for unusual color distribution
        hue_std = np.std(h)
        saturation_std = np.std(s)
        
        # In real faces, skin tones are relatively consistent
        # Deepfakes may have inconsistent coloring
        suspicion_score = 0
        
        if hue_std > 40:
            suspicion_score += 0.15  # Unusual hue variation
        
        if saturation_std > 60:
            suspicion_score += 0.1  # Unusual saturation variation
        
        # Check for color banding (common in generated images)
        unique_hues = len(np.unique(h))
        if unique_hues < 50:
            suspicion_score += 0.1  # Limited color palette
        
        return {
            'hue_std': round(float(hue_std), 2),
            'saturation_std': round(float(saturation_std), 2),
            'unique_hues': int(unique_hues),
            'suspicion_score': round(suspicion_score, 2)
        }
        
    except Exception as e:
        return {
            'error': str(e),
            'suspicion_score': 0
        }


def analyze_edge_consistency(face_image):
    """
    Analyze edge consistency around face boundaries
    Deepfakes often have inconsistent edges where face is blended
    """
    try:
        if len(face_image.shape) == 3:
            gray = cv2.cvtColor(face_image, cv2.COLOR_BGR2GRAY)
        else:
            gray = face_image
        
        # Resize for consistent analysis
        gray = cv2.resize(gray, (128, 128))
        
        # Detect edges
        edges = cv2.Canny(gray, 50, 150)
        
        # Analyze edge distribution in different regions
        h, w = edges.shape
        
        # Center region (face)
        center_edges = edges[h//4:3*h//4, w//4:3*w//4]
        center_edge_density = np.sum(center_edges > 0) / center_edges.size
        
        # Border region (blending area)
        border_mask = np.ones_like(edges, dtype=bool)
        border_mask[h//4:3*h//4, w//4:3*w//4] = False
        border_edges = edges[border_mask]
        border_edge_density = np.sum(border_edges > 0) / border_edges.size
        
        # Check for edge discontinuities
        edge_ratio = center_edge_density / (border_edge_density + 1e-6)
        
        suspicion_score = 0
        
        # Unusual edge distribution can indicate face swapping
        if edge_ratio > 5:
            suspicion_score += 0.2
        elif edge_ratio < 0.2:
            suspicion_score += 0.15
        
        return {
            'center_edge_density': round(center_edge_density, 4),
            'border_edge_density': round(border_edge_density, 4),
            'edge_ratio': round(edge_ratio, 2),
            'suspicion_score': round(suspicion_score, 2)
        }
        
    except Exception as e:
        return {
            'error': str(e),
            'suspicion_score': 0
        }


def detect_deepfake(image_path, face_region=None):
    """
    Main deepfake detection function
    Combines multiple analysis techniques
    
    Args:
        image_path: Path to the image file
        face_region: Optional dict with x, y, width, height of face region
    
    Returns:
        Detection results with confidence scores
    """
    try:
        # Load image
        image = cv2.imread(image_path)
        if image is None:
            return {
                'deepfake_detected': False,
                'error': 'Could not load image',
                'confidence': 0
            }
        
        # Extract face region if specified, otherwise use whole image
        if face_region:
            x = face_region.get('x', 0)
            y = face_region.get('y', 0)
            w = face_region.get('width', image.shape[1])
            h = face_region.get('height', image.shape[0])
            face_image = image[y:y+h, x:x+w]
        else:
            # Try to detect face automatically
            from services.face_service import detect_faces
            face_result = detect_faces(image_path)
            
            if face_result.get('detected') and face_result['faces']:
                face = face_result['faces'][0]
                x, y = face['x'], face['y']
                w, h = face['width'], face['height']
                face_image = image[y:y+h, x:x+w]
            else:
                # Use center region as approximation
                h, w = image.shape[:2]
                face_image = image[h//4:3*h//4, w//4:3*w//4]
        
        # Check if face region is valid
        if face_image.size == 0 or face_image.shape[0] < 32 or face_image.shape[1] < 32:
            return {
                'deepfake_detected': False,
                'error': 'Face region too small for analysis',
                'confidence': 0
            }
        
        # Run all analysis techniques
        freq_analysis = analyze_frequency_domain(face_image)
        texture_analysis = analyze_face_texture(face_image)
        artifact_analysis = detect_compression_artifacts(face_image)
        color_analysis = analyze_color_consistency(face_image)
        edge_analysis = analyze_edge_consistency(face_image)
        
        # Combine suspicion scores with weights
        weights = {
            'frequency': 0.25,
            'texture': 0.25,
            'artifacts': 0.15,
            'color': 0.15,
            'edges': 0.20
        }
        
        total_suspicion = (
            freq_analysis.get('suspicion_score', 0) * weights['frequency'] +
            texture_analysis.get('suspicion_score', 0) * weights['texture'] +
            artifact_analysis.get('suspicion_score', 0) * weights['artifacts'] +
            color_analysis.get('suspicion_score', 0) * weights['color'] +
            edge_analysis.get('suspicion_score', 0) * weights['edges']
        )
        
        # Normalize to 0-1 range
        total_suspicion = min(max(total_suspicion, 0), 1)
        
        # Determine status
        if total_suspicion < 0.2:
            status = 'authentic'
            message = 'No significant deepfake indicators detected'
        elif total_suspicion < 0.4:
            status = 'low_risk'
            message = 'Minor anomalies detected, likely authentic'
        elif total_suspicion < 0.6:
            status = 'suspicious'
            message = 'Some deepfake indicators present - manual review recommended'
        elif total_suspicion < 0.8:
            status = 'high_risk'
            message = 'Multiple deepfake indicators detected'
        else:
            status = 'likely_deepfake'
            message = 'Strong evidence of AI-generated or manipulated face'
        
        return {
            'deepfake_detected': total_suspicion >= 0.5,
            'deepfake_probability': round(total_suspicion * 100, 1),
            'status': status,
            'message': message,
            'analysis_details': {
                'frequency_analysis': freq_analysis,
                'texture_analysis': texture_analysis,
                'artifact_analysis': artifact_analysis,
                'color_analysis': color_analysis,
                'edge_analysis': edge_analysis
            },
            'recommendation': get_deepfake_recommendation(total_suspicion)
        }
        
    except Exception as e:
        return {
            'deepfake_detected': False,
            'error': str(e),
            'confidence': 0,
            'status': 'error',
            'message': f'Analysis failed: {str(e)}'
        }


def get_deepfake_recommendation(suspicion_score):
    """
    Get recommendation based on deepfake suspicion score
    """
    if suspicion_score < 0.2:
        return "Face appears authentic - proceed with confidence"
    elif suspicion_score < 0.4:
        return "Face appears authentic with minor anomalies - acceptable"
    elif suspicion_score < 0.6:
        return "Some anomalies detected - recommend additional verification"
    elif suspicion_score < 0.8:
        return "High risk of manipulation - require live verification or original photo"
    else:
        return "Likely AI-generated or manipulated - reject and request original document"


def get_deepfake_service_status():
    """
    Check deepfake detection service availability
    """
    return {
        'available': True,
        'methods': [
            'frequency_domain_analysis',
            'texture_analysis',
            'compression_artifact_detection',
            'color_consistency_check',
            'edge_consistency_analysis'
        ],
        'description': 'Statistical and frequency-based deepfake detection'
    }
