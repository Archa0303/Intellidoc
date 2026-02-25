"""
IntelliDoc - Updated Tampering Detection Service
Hybrid Model: Error Level Analysis (ELA) + CNN
Standardized for Scoring Service compatibility.
"""
import os
import sys
import io
import numpy as np
from PIL import Image, ImageChops, ImageEnhance
import cv2
import tensorflow as tf
from tensorflow.keras.models import load_model
from pdf2image import convert_from_path

# --- PATH & CONFIG FIX ---
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.append(BASE_DIR)

try:
    import config
except ImportError:
    class config:
        TAMPERING_THRESHOLD = 0.4
        UPLOAD_FOLDER = os.path.join(os.getcwd(), "uploads")

# --- MODEL LOADING ---
MODEL_PATH = os.path.join(BASE_DIR, 'ml_models', 'saved_models', 'tamper_detector_cnn.h5')

try:
    # Disable GPU if not needed to prevent memory crashes on small servers
    os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2' 
    cnn_model = load_model(MODEL_PATH)
    print(f"✅ Loaded CNN model: {MODEL_PATH}")
except Exception as e:
    print(f"⚠️ Warning: CNN model not found at {MODEL_PATH}. Using fallback scoring.")
    cnn_model = None

# --- CORE LOGIC FUNCTIONS ---

def perform_ela(image_path, quality=95):
    """Perform Error Level Analysis to find compression inconsistencies."""
    original = Image.open(image_path).convert('RGB')
    temp_buffer = io.BytesIO()
    original.save(temp_buffer, 'JPEG', quality=quality)
    temp_buffer.seek(0)
    resaved = Image.open(temp_buffer)
    
    ela_image = ImageChops.difference(original, resaved)
    extrema = ela_image.getextrema()
    max_diff = max([ex[1] for ex in extrema])
    if max_diff == 0: max_diff = 1
    scale = 255.0 / max_diff
    return ImageEnhance.Brightness(ela_image).enhance(scale)



def analyze_ela_statistics(ela_image):
    """Convert ELA visual noise into a numerical score (0 to 1)."""
    ela_array = np.array(ela_image)
    ela_gray = cv2.cvtColor(ela_array, cv2.COLOR_RGB2GRAY)
    std_val = np.std(ela_gray)
    return float(min(std_val / 50.0, 1.0))

def get_cnn_prediction(image_path):
    """Use Deep Learning to detect tampering patterns."""
    if cnn_model is None: return 0.2 # Fallback neutral score
    
    img = Image.open(image_path).convert('RGB')
    img = img.resize((128, 128), Image.Resampling.LANCZOS)
    img_array = np.array(img, dtype=np.float32) / 255.0
    img_array = np.expand_dims(img_array, axis=0)
    
    prediction = cnn_model.predict(img_array, verbose=0)[0][0]
    return float(prediction)



def check_metadata(image_path):
    """Check if file was saved by editing software like Photoshop."""
    try:
        img = Image.open(image_path)
        software = str(img.info.get('software', 'None')).lower()
        tools = ['photoshop', 'gimp', 'adobe', 'canvas', 'pixlr']
        is_suspicious = any(tool in software for tool in tools)
        return {"software": software, "suspicious": is_suspicious}
    except:
        return {"software": "Unknown", "suspicious": False}

# --- MAIN SERVICE FUNCTION ---

def detect_tampering(file_path):
    """Hybrid detection: ELA + CNN + Metadata."""
    temp_image_created = False
    working_path = file_path

    try:
        # 1. Handle PDF (Aadhaar/ID often uploaded as PDF)
        if file_path.lower().endswith('.pdf'):
            images = convert_from_path(file_path, dpi=200) # Lower DPI for speed
            working_path = file_path.replace(".pdf", "_temp_conv.jpg")
            images[0].save(working_path, 'JPEG')
            temp_image_created = True

        # 2. Run Analysis
        ela_img = perform_ela(working_path)
        ela_score = analyze_ela_statistics(ela_img)
        cnn_score = get_cnn_prediction(working_path)
        meta = check_metadata(working_path)

        # Save ELA image for dashboard preview
        base_name = os.path.basename(file_path)
        ela_filename = f"ela_{base_name}.png"
        upload_dir = getattr(config, 'UPLOAD_FOLDER', os.path.join(BASE_DIR, 'uploads'))
        ela_img.save(os.path.join(upload_dir, ela_filename))

        # 3. Decision Fusion (Weighted Scoring)
        final_probability = float((cnn_score * 0.6) + (ela_score * 0.4))
        if meta['suspicious']:
            final_probability = min(final_probability + 0.2, 1.0)

        # Status Mapping
        if final_probability > 0.65: status = "Tampered"
        elif final_probability > 0.40: status = "Suspicious"
        else: status = "Authentic"

        # 4. Cleanup
        if temp_image_created and os.path.exists(working_path):
            os.remove(working_path)

        # IMPORTANT: Return keys must match Scoring Service expectations
        return {
            "tampering_status": status,
            "tampering_score": round(final_probability, 4),
            "status": status,                # Original key for redundancy
            "final_score": round(final_probability, 4), # Original key for redundancy
            "cnn_confidence": round(cnn_score, 4),
            "ela_noise_score": round(ela_score, 4),
            "ela_visual_path": ela_filename,
            "metadata_report": meta,
            "file_type": "PDF-Converted" if temp_image_created else "Image"
        }

    except Exception as e:
        if temp_image_created and os.path.exists(working_path):
            os.remove(working_path)
        print(f"Tampering Service Error: {str(e)}")
        return {
            "tampering_status": "Error",
            "tampering_score": 0.0,
            "message": str(e)
        }