"""
QR Code Service - Optimized for Aadhaar
Handles detection from Images/PDFs with auto-scaling for high density codes.
"""
import cv2
import numpy as np
import xml.etree.ElementTree as ET
import zlib
import base64
from pyzbar import pyzbar
from services.face_service import load_image_or_pdf

def detect_qr_codes(image):
    """
    Detects QR codes using pyzbar with multiple preprocessing attempts.
    Crucial for high-density Aadhaar codes.
    """
    # Ensure image is in BGR format for processing
    if len(image.shape) == 2:
        image = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)

    # Attempt 1: Standard Grayscale
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    decoded = pyzbar.decode(gray)
    
    # Attempt 2: High-contrast thresholding if Attempt 1 fails
    if not decoded:
        _, thresh = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY)
        decoded = pyzbar.decode(thresh)
        
    # Attempt 3: Upscale (Critical for small, high-density Aadhaar QRs)
    if not decoded:
        upscaled = cv2.resize(gray, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_CUBIC)
        decoded = pyzbar.decode(upscaled)
        
    return decoded

def parse_aadhaar_data(raw_data):
    """
    Parses Aadhaar data from XML, Compressed, or Plain formats.
    Supports both legacy XML and newer Secure QR formats.
    """
    try:
        # Format 1: XML based (Legacy/Old Aadhaar cards)
        if '<PrintLetterBarcodeData' in raw_data:
            root = ET.fromstring(raw_data)
            return {
                'name': root.get('name'),
                'dob': root.get('dob'),
                'gender': root.get('gender'),
                'address': f"{root.get('house', '')} {root.get('loc', '')} {root.get('dist', '')}".strip(),
                'pincode': root.get('pc'),
                'format': 'Legacy XML'
            }
        
        # Format 2: Secure QR (Large integer string)
        # Note: This usually requires UIDAI public key for full extraction
        if raw_data.isdigit():
            return {
                'type': 'Secure Aadhaar QR',
                'status': 'Extraction requires UIDAI Secure Decompression',
                'raw_length': len(raw_data),
                'format': 'Secure V2/V3'
            }

        # Format 3: General Text/JSON
        return {"raw_content": raw_data, "format": "Generic"}

    except Exception:
        pass
    return None

def extract_qr_data(file_path):
    """
    Main entry point: Loads PDF/Image and extracts QR information.
    """
    try:
        # Load file (automatically handles PDF to Image conversion)
        image = load_image_or_pdf(file_path)
        if image is None: 
            return {'qr_detected': False, 'message': 'Failed to load file'}

        decoded_objects = detect_qr_codes(image)
        if not decoded_objects: 
            return {'qr_detected': False, 'message': 'No QR code found'}

        results = []
        for obj in decoded_objects:
            try:
                raw_text = obj.data.decode('utf-8', errors='ignore')
            except UnicodeDecodeError:
                # Fallback for binary data in Secure QR codes
                raw_text = str(obj.data)

            aadhaar_info = parse_aadhaar_data(raw_text)
            
            results.append({
                'is_aadhaar': aadhaar_info is not None and aadhaar_info.get('format') != "Generic",
                'raw_data': raw_text,
                'parsed_data': aadhaar_info,
                'type': obj.type
            })

        # Return the best match (Aadhaar takes priority)
        primary = next((r for r in results if r['is_aadhaar']), results[0])
        
        return {
            'qr_detected': True,
            'is_aadhaar_qr': primary['is_aadhaar'],
            'data': primary['parsed_data'],
            'raw_data_preview': primary['raw_data'][:100],
            'message': 'Successfully decoded QR'
        }

    except Exception as e:
        return {'qr_detected': False, 'error': str(e)}

# --- SYSTEM HEALTH STATUS FUNCTION ---
def get_qr_service_status():
    """
    Verifies that the pyzbar engine and underlying DLLs (libzbar) 
    are correctly initialized.
    """
    try:
        # Try a test decode to ensure DLLs are linked
        test_img = np.zeros((100, 100), dtype=np.uint8)
        pyzbar.decode(test_img)
        return {
            "status": "active", 
            "engine": "pyzbar (libzbar)",
            "aadhaar_optimized": True
        }
    except Exception as e:
        return {
            "status": "error", 
            "message": str(e),
            "hint": "Ensure Visual C++ Redistributable 2013 is installed."
        }