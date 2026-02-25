"""
File Handler Utilities
Handles file upload, validation, and management
"""
import os
import uuid
from werkzeug.utils import secure_filename
import config


def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in config.ALLOWED_EXTENSIONS


def generate_unique_filename(original_filename):
    """Generate a unique filename while preserving extension"""
    ext = original_filename.rsplit('.', 1)[1].lower() if '.' in original_filename else ''
    unique_name = f"{uuid.uuid4().hex}.{ext}" if ext else uuid.uuid4().hex
    return unique_name


def save_uploaded_file(file):
    """
    Save uploaded file to uploads directory
    Returns: tuple (success, filename/error_message, file_path)
    """
    if not file:
        return False, "No file provided", None
    
    if file.filename == '':
        return False, "No file selected", None
    
    if not allowed_file(file.filename):
        return False, f"File type not allowed. Allowed types: {', '.join(config.ALLOWED_EXTENSIONS)}", None
    
    original_filename = secure_filename(file.filename)
    unique_filename = generate_unique_filename(original_filename)
    file_path = os.path.join(config.UPLOAD_FOLDER, unique_filename)
    
    try:
        file.save(file_path)
        file_size = os.path.getsize(file_path)
        return True, {
            'filename': unique_filename,
            'original_filename': original_filename,
            'file_path': file_path,
            'file_size': file_size,
            'file_type': get_file_type(original_filename)
        }, file_path
    except Exception as e:
        return False, str(e), None


def get_file_type(filename):
    """Get MIME type based on file extension"""
    ext = filename.rsplit('.', 1)[1].lower() if '.' in filename else ''
    mime_types = {
        'jpg': 'image/jpeg',
        'jpeg': 'image/jpeg',
        'png': 'image/png',
        'pdf': 'application/pdf',
        'webp': 'image/webp'
    }
    return mime_types.get(ext, 'application/octet-stream')


def delete_file(file_path):
    """Delete a file from the filesystem"""
    try:
        if os.path.exists(file_path):
            os.remove(file_path)
            return True
        return False
    except Exception:
        return False


def get_file_path(filename):
    """Get full file path for a filename"""
    return os.path.join(config.UPLOAD_FOLDER, filename)


def file_exists(filename):
    """Check if file exists in uploads directory"""
    return os.path.exists(get_file_path(filename))
