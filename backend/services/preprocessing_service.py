"""
Image Preprocessing Service
Handles image enhancement using OpenCV for better OCR accuracy
"""
import cv2
import numpy as np
from PIL import Image
import os


def load_image(image_path):
    """Load image from file path"""
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Image not found: {image_path}")
    
    image = cv2.imread(image_path)
    if image is None:
        raise ValueError(f"Could not read image: {image_path}")
    
    return image


def convert_to_grayscale(image):
    """Convert image to grayscale"""
    if len(image.shape) == 3:
        return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    return image


def denoise_image(image):
    """Remove noise from image using bilateral filter"""
    # Bilateral filter preserves edges while removing noise
    return cv2.bilateralFilter(image, 9, 75, 75)


def enhance_contrast(image):
    """Enhance contrast using CLAHE (Contrast Limited Adaptive Histogram Equalization)"""
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    return clahe.apply(image)


def binarize_image(image):
    """Convert to binary using Otsu's thresholding"""
    _, binary = cv2.threshold(image, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return binary


def deskew_image(image):
    """Detect and correct image skew"""
    # Find all non-zero points
    coords = np.column_stack(np.where(image > 0))
    
    if len(coords) < 10:
        return image
    
    # Get the minimum area rectangle
    try:
        angle = cv2.minAreaRect(coords)[-1]
        
        # Adjust angle
        if angle < -45:
            angle = 90 + angle
        elif angle > 45:
            angle = angle - 90
        
        # Only deskew if angle is significant
        if abs(angle) > 0.5:
            (h, w) = image.shape[:2]
            center = (w // 2, h // 2)
            M = cv2.getRotationMatrix2D(center, angle, 1.0)
            rotated = cv2.warpAffine(image, M, (w, h), 
                                      flags=cv2.INTER_CUBIC, 
                                      borderMode=cv2.BORDER_REPLICATE)
            return rotated
    except:
        pass
    
    return image


def remove_borders(image, border_size=10):
    """Remove black borders from image"""
    # Find non-zero region
    coords = cv2.findNonZero(image)
    if coords is not None:
        x, y, w, h = cv2.boundingRect(coords)
        # Add small padding
        x = max(0, x - border_size)
        y = max(0, y - border_size)
        w = min(image.shape[1] - x, w + 2 * border_size)
        h = min(image.shape[0] - y, h + 2 * border_size)
        return image[y:y+h, x:x+w]
    return image


def resize_image(image, max_dimension=2000):
    """Resize image if too large"""
    height, width = image.shape[:2]
    
    if max(height, width) > max_dimension:
        scale = max_dimension / max(height, width)
        new_width = int(width * scale)
        new_height = int(height * scale)
        return cv2.resize(image, (new_width, new_height), interpolation=cv2.INTER_AREA)
    
    return image


def sharpen_image(image):
    """Sharpen image for better text clarity"""
    kernel = np.array([[-1, -1, -1],
                       [-1,  9, -1],
                       [-1, -1, -1]])
    return cv2.filter2D(image, -1, kernel)


def preprocess_image(image_path, save_debug=False):
    """
    Main preprocessing pipeline
    Returns preprocessed image ready for OCR
    """
    # Load image
    original = load_image(image_path)
    
    # Resize if too large
    resized = resize_image(original)
    
    # Convert to grayscale
    gray = convert_to_grayscale(resized)
    
    # Denoise
    denoised = denoise_image(gray)
    
    # Enhance contrast
    enhanced = enhance_contrast(denoised)
    
    # Deskew
    deskewed = deskew_image(enhanced)
    
    # Binarize
    binary = binarize_image(deskewed)
    
    # Remove borders
    final = remove_borders(binary)
    
    # Optionally save debug images
    if save_debug:
        debug_dir = os.path.dirname(image_path)
        base_name = os.path.splitext(os.path.basename(image_path))[0]
        cv2.imwrite(os.path.join(debug_dir, f"{base_name}_preprocessed.png"), final)
    
    return final


def preprocess_for_face_detection(image_path):
    """Preprocess image specifically for face detection"""
    image = load_image(image_path)
    
    # Resize if needed
    image = resize_image(image, max_dimension=1500)
    
    # Convert to grayscale for face detection
    gray = convert_to_grayscale(image)
    
    # Equalize histogram
    gray = cv2.equalizeHist(gray)
    
    return image, gray


def get_image_quality_score(image):
    """
    Calculate image quality score based on various factors
    Returns score from 0.0 to 1.0
    """
    if len(image.shape) == 3:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    else:
        gray = image
    
    # Calculate Laplacian variance (blur detection)
    laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
    blur_score = min(laplacian_var / 500, 1.0)  # Normalize
    
    # Calculate contrast
    contrast = gray.std()
    contrast_score = min(contrast / 80, 1.0)  # Normalize
    
    # Calculate brightness
    brightness = gray.mean()
    # Optimal brightness is around 127
    brightness_score = 1.0 - abs(brightness - 127) / 127
    
    # Weighted average
    quality_score = (
        blur_score * 0.4 +
        contrast_score * 0.3 +
        brightness_score * 0.3
    )
    
    return round(quality_score, 2)
