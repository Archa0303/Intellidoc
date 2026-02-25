"""
Face Detection Service
Extracts passport photos from ID cards using OpenCV Haar Cascades
Supports both images and PDFs
"""
import cv2
import numpy as np
import os
import config
import tempfile


def get_poppler_path():
    """Get poppler path for Windows"""
    if os.name == 'nt':
        possible_paths = [
            r'C:\poppler\poppler-24.08.0\Library\bin',
            r'C:\poppler\Library\bin',
            r'C:\Program Files\poppler\Library\bin',
            r'C:\Program Files (x86)\poppler\Library\bin',
            r'C:\poppler\bin',
        ]
        for path in possible_paths:
            if os.path.exists(path):
                return path
    return None


def convert_pdf_to_image(pdf_path):
    """
    Convert first page of PDF to image for face detection
    Returns: numpy array (image) or None if failed
    """
    try:
        from pdf2image import convert_from_path
        
        poppler_path = get_poppler_path()
        
        if poppler_path:
            images = convert_from_path(pdf_path, dpi=200, poppler_path=poppler_path, first_page=1, last_page=1)
        else:
            images = convert_from_path(pdf_path, dpi=200, first_page=1, last_page=1)
        
        if images:
            # Convert PIL Image to numpy array (BGR for OpenCV)
            pil_image = images[0]
            numpy_image = np.array(pil_image)
            # Convert RGB to BGR
            if len(numpy_image.shape) == 3 and numpy_image.shape[2] == 3:
                numpy_image = cv2.cvtColor(numpy_image, cv2.COLOR_RGB2BGR)
            return numpy_image
        return None
    except Exception as e:
        print(f"PDF conversion error: {e}")
        return None


def is_pdf(file_path):
    """Check if file is a PDF"""
    return file_path.lower().endswith('.pdf')


def load_image_or_pdf(file_path):
    """
    Load image from file path, converting PDF if necessary
    Returns: numpy array (BGR image) or None
    """
    if is_pdf(file_path):
        return convert_pdf_to_image(file_path)
    else:
        return cv2.imread(file_path)


def load_face_cascade():
    """
    Load the Haar Cascade classifier for face detection
    """
    # Try to load from OpenCV's data directory
    cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
    
    if not os.path.exists(cascade_path):
        raise FileNotFoundError("Haar Cascade file not found. Please ensure OpenCV is properly installed.")
    
    return cv2.CascadeClassifier(cascade_path)


def detect_faces(image_path):
    """
    Detect faces in an image or PDF
    Returns: list of face locations and metadata
    """
    try:
        # Load image (handles both images and PDFs)
        image = load_image_or_pdf(image_path)
        if image is None:
            return {
                'detected': False,
                'error': 'Could not load image or PDF',
                'faces': []
            }
        
        # Convert to grayscale
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # Enhance for better detection
        gray = cv2.equalizeHist(gray)
        
        # Load cascade
        face_cascade = load_face_cascade()
        
        # Try multiple detection attempts with different parameters
        faces = []
        detection_params = [
            # Standard parameters
            {'scaleFactor': config.FACE_SCALE_FACTOR, 'minNeighbors': config.FACE_MIN_NEIGHBORS, 'minSize': config.FACE_MIN_SIZE},
            # More sensitive parameters for smaller faces
            {'scaleFactor': 1.05, 'minNeighbors': 3, 'minSize': (30, 30)},
            # Even more sensitive for very small faces
            {'scaleFactor': 1.03, 'minNeighbors': 2, 'minSize': (20, 20)},
            # Less sensitive but more accurate for larger faces
            {'scaleFactor': 1.2, 'minNeighbors': 6, 'minSize': (60, 60)},
        ]
        
        for params in detection_params:
            faces = face_cascade.detectMultiScale(
                gray,
                scaleFactor=params['scaleFactor'],
                minNeighbors=params['minNeighbors'],
                minSize=params['minSize'],
                flags=cv2.CASCADE_SCALE_IMAGE
            )
            if len(faces) > 0:
                break
        
        if len(faces) == 0:
            return {
                'detected': False,
                'message': 'No faces detected in the image',
                'faces': []
            }
        
        # Process detected faces
        face_list = []
        image_height, image_width = image.shape[:2]
        
        for i, (x, y, w, h) in enumerate(faces):
            # Calculate face area as percentage of image
            face_area = (w * h) / (image_width * image_height) * 100
            
            # Calculate quality score
            face_region = gray[y:y+h, x:x+w]
            quality_score = calculate_face_quality(face_region)
            
            face_list.append({
                'index': i,
                'x': int(x),
                'y': int(y),
                'width': int(w),
                'height': int(h),
                'area_percentage': round(face_area, 2),
                'quality_score': quality_score
            })
        
        # Sort by area (largest first - likely the main ID photo)
        face_list.sort(key=lambda f: f['width'] * f['height'], reverse=True)
        
        return {
            'detected': True,
            'count': len(face_list),
            'faces': face_list
        }
        
    except Exception as e:
        return {
            'detected': False,
            'error': str(e),
            'faces': []
        }


def calculate_face_quality(face_region):
    """
    Calculate a quality score for the detected face
    Based on blur, contrast, and brightness
    """
    # Blur detection using Laplacian variance
    laplacian_var = cv2.Laplacian(face_region, cv2.CV_64F).var()
    blur_score = min(laplacian_var / 500, 1.0)
    
    # Contrast score
    contrast = face_region.std()
    contrast_score = min(contrast / 70, 1.0)
    
    # Brightness score (optimal is around 127)
    brightness = face_region.mean()
    brightness_score = 1.0 - abs(brightness - 127) / 127
    
    # Combined score
    quality = (blur_score * 0.4 + contrast_score * 0.3 + brightness_score * 0.3)
    
    return round(quality * 100, 1)


def extract_face(image_path, face_index=0, padding_ratio=0.2):
    """
    Extract a face from the image/PDF and save it
    Returns: path to the extracted face image
    """
    try:
        # Detect faces
        result = detect_faces(image_path)
        
        if not result['detected'] or len(result['faces']) == 0:
            return {
                'success': False,
                'error': 'No face detected to extract',
                'path': None
            }
        
        # Get the specified face (default is largest/first)
        if face_index >= len(result['faces']):
            face_index = 0
        
        face = result['faces'][face_index]
        
        # Load image (handles both images and PDFs)
        image = load_image_or_pdf(image_path)
        if image is None:
            return {
                'success': False,
                'error': 'Could not load image',
                'path': None
            }
        
        height, width = image.shape[:2]
        
        # Calculate padded region
        x, y, w, h = face['x'], face['y'], face['width'], face['height']
        
        # Add padding
        pad_w = int(w * padding_ratio)
        pad_h = int(h * padding_ratio)
        
        x1 = max(0, x - pad_w)
        y1 = max(0, y - pad_h)
        x2 = min(width, x + w + pad_w)
        y2 = min(height, y + h + pad_h)
        
        # Extract face region
        face_image = image[y1:y2, x1:x2]
        
        # Generate output filename
        base_name = os.path.splitext(os.path.basename(image_path))[0]
        face_filename = f"{base_name}_face.png"
        face_path = os.path.join(config.UPLOAD_FOLDER, face_filename)
        
        # Save face image
        cv2.imwrite(face_path, face_image)
        
        return {
            'success': True,
            'filename': face_filename,
            'path': face_path,
            'dimensions': {
                'width': x2 - x1,
                'height': y2 - y1
            },
            'quality_score': face['quality_score'],
            'original_location': {
                'x': face['x'],
                'y': face['y'],
                'width': face['width'],
                'height': face['height']
            }
        }
        
    except Exception as e:
        return {
            'success': False,
            'error': str(e),
            'path': None
        }


def draw_face_boxes(image_path, output_path=None):
    """
    Draw bounding boxes around detected faces
    Returns: path to annotated image
    """
    try:
        # Detect faces
        result = detect_faces(image_path)
        
        if not result['detected']:
            return {
                'success': False,
                'error': 'No faces detected',
                'path': None
            }
        
        # Load image (handles both images and PDFs)
        image = load_image_or_pdf(image_path)
        if image is None:
            return {
                'success': False,
                'error': 'Could not load image',
                'path': None
            }
        
        # Draw boxes
        for face in result['faces']:
            x, y, w, h = face['x'], face['y'], face['width'], face['height']
            
            # Draw rectangle
            cv2.rectangle(image, (x, y), (x + w, y + h), (0, 255, 0), 2)
            
            # Add label
            label = f"Face {face['index'] + 1} ({face['quality_score']}%)"
            cv2.putText(image, label, (x, y - 10), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
        
        # Generate output path
        if output_path is None:
            base_name = os.path.splitext(os.path.basename(image_path))[0]
            output_filename = f"{base_name}_faces_annotated.png"
            output_path = os.path.join(config.UPLOAD_FOLDER, output_filename)
        
        # Save annotated image
        cv2.imwrite(output_path, image)
        
        return {
            'success': True,
            'path': output_path,
            'filename': os.path.basename(output_path),
            'face_count': len(result['faces'])
        }
        
    except Exception as e:
        return {
            'success': False,
            'error': str(e),
            'path': None
        }


def get_face_extraction_result(image_path):
    """
    Complete face extraction pipeline for API response
    """
    # Detect faces
    detection_result = detect_faces(image_path)
    
    if not detection_result['detected']:
        return {
            'face_detected': False,
            'message': detection_result.get('error') or detection_result.get('message', 'No face found'),
            'face_image': None,
            'face_data': None
        }
    
    # Extract the primary face
    extraction_result = extract_face(image_path)
    
    if not extraction_result['success']:
        return {
            'face_detected': True,
            'message': f"Face detected but extraction failed: {extraction_result.get('error')}",
            'face_image': None,
            'face_data': detection_result['faces'][0] if detection_result['faces'] else None
        }
    
    return {
        'face_detected': True,
        'face_count': detection_result['count'],
        'face_image': extraction_result['filename'],
        'face_data': {
            'dimensions': extraction_result['dimensions'],
            'quality_score': extraction_result['quality_score'],
            'location': extraction_result['original_location']
        },
        'message': f"Successfully extracted face (Quality: {extraction_result['quality_score']}%)"
    }
