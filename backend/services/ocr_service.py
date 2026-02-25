"""
OCR Service
Handles text extraction using Tesseract OCR
"""
import pytesseract
from PIL import Image
import cv2
import os
import config
from services.preprocessing_service import preprocess_image, load_image


def extract_text(image_path, preprocess=True):
    """
    Extract text from image using Tesseract OCR
    Returns: (text, average_confidence)
    """
    try:
        if preprocess:
            # Use preprocessed image
            processed_image = preprocess_image(image_path)
        else:
            # Load original image
            processed_image = load_image(image_path)
            if len(processed_image.shape) == 3:
                processed_image = cv2.cvtColor(processed_image, cv2.COLOR_BGR2GRAY)
        
        # Convert to PIL Image for pytesseract
        pil_image = Image.fromarray(processed_image)
        
        # Extract text with custom config
        text = pytesseract.image_to_string(
            pil_image,
            lang='eng',
            config=config.TESSERACT_CONFIG
        )
        
        # Get confidence data
        data = pytesseract.image_to_data(
            pil_image,
            lang='eng',
            config=config.TESSERACT_CONFIG,
            output_type=pytesseract.Output.DICT
        )
        
        # Calculate average confidence
        confidences = [int(c) for c in data['conf'] if int(c) > 0]
        avg_confidence = sum(confidences) / len(confidences) if confidences else 0
        
        return text.strip(), avg_confidence / 100  # Normalize to 0-1
        
    except Exception as e:
        raise Exception(f"OCR extraction failed: {str(e)}")


def extract_text_with_boxes(image_path, preprocess=True):
    """
    Extract text with bounding box information
    Returns: list of {text, confidence, box} dictionaries
    """
    try:
        if preprocess:
            processed_image = preprocess_image(image_path)
        else:
            processed_image = load_image(image_path)
            if len(processed_image.shape) == 3:
                processed_image = cv2.cvtColor(processed_image, cv2.COLOR_BGR2GRAY)
        
        pil_image = Image.fromarray(processed_image)
        
        # Get detailed OCR data
        data = pytesseract.image_to_data(
            pil_image,
            lang='eng',
            config=config.TESSERACT_CONFIG,
            output_type=pytesseract.Output.DICT
        )
        
        results = []
        n_boxes = len(data['text'])
        
        for i in range(n_boxes):
            text = data['text'][i].strip()
            conf = int(data['conf'][i])
            
            if text and conf > 0:
                results.append({
                    'text': text,
                    'confidence': conf / 100,
                    'box': {
                        'x': data['left'][i],
                        'y': data['top'][i],
                        'width': data['width'][i],
                        'height': data['height'][i]
                    },
                    'level': data['level'][i],
                    'word_num': data['word_num'][i],
                    'line_num': data['line_num'][i]
                })
        
        return results
        
    except Exception as e:
        raise Exception(f"OCR extraction with boxes failed: {str(e)}")


def extract_text_by_region(image_path, x, y, width, height):
    """
    Extract text from a specific region of the image
    """
    try:
        image = load_image(image_path)
        
        # Crop region
        region = image[y:y+height, x:x+width]
        
        # Convert to grayscale
        if len(region.shape) == 3:
            region = cv2.cvtColor(region, cv2.COLOR_BGR2GRAY)
        
        # Convert to PIL
        pil_image = Image.fromarray(region)
        
        # Extract text
        text = pytesseract.image_to_string(
            pil_image,
            lang='eng',
            config=config.TESSERACT_CONFIG
        )
        
        return text.strip()
        
    except Exception as e:
        return ""


def extract_from_pdf(pdf_path):
    """
    Extract text from PDF by converting pages to images
    Returns: combined text from all pages
    """
    try:
        from pdf2image import convert_from_path
        import platform
        
        # Set poppler path for Windows
        poppler_path = None
        if platform.system() == 'Windows':
            # Common poppler installation paths on Windows
            possible_paths = [
                r'C:\poppler\poppler-24.08.0\Library\bin',
                r'C:\poppler\Library\bin',
                r'C:\Program Files\poppler\Library\bin',
                r'C:\Program Files (x86)\poppler\Library\bin',
            ]
            for path in possible_paths:
                if os.path.exists(path):
                    poppler_path = path
                    break
        
        # Convert PDF to images
        if poppler_path:
            images = convert_from_path(pdf_path, dpi=200, poppler_path=poppler_path)
        else:
            images = convert_from_path(pdf_path, dpi=200)
        
        all_text = []
        total_confidence = 0
        
        for i, image in enumerate(images):
            # Save temporary image
            temp_path = os.path.join(config.UPLOAD_FOLDER, f"temp_page_{i}.png")
            image.save(temp_path, 'PNG')
            
            # Extract text
            text, confidence = extract_text(temp_path)
            all_text.append(text)
            total_confidence += confidence
            
            # Clean up
            os.remove(temp_path)
        
        combined_text = '\n\n'.join(all_text)
        avg_confidence = total_confidence / len(images) if images else 0
        
        return combined_text, avg_confidence
        
    except ImportError:
        raise Exception("pdf2image is required for PDF processing. Please install it with: pip install pdf2image")
    except Exception as e:
        raise Exception(f"PDF extraction failed: {str(e)}")


def get_ocr_languages():
    """Get list of available Tesseract languages"""
    try:
        languages = pytesseract.get_languages()
        return languages
    except:
        return ['eng']


def check_tesseract_installation():
    """Check if Tesseract is properly installed"""
    try:
        version = pytesseract.get_tesseract_version()
        return True, f"Tesseract version: {version}"
    except Exception as e:
        return False, f"Tesseract not found: {str(e)}"
