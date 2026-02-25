"""
Encryption Service
AES-256-GCM encryption for sensitive document data
"""
import os
import base64
import hashlib
import secrets
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from datetime import datetime, timedelta


# Sensitive fields that should be encrypted
SENSITIVE_FIELDS = [
    'aadhaar_number',
    'pan_number',
    'passport_number',
    'dl_number',
    'voter_id',
    'phone',
    'email',
    'address',
    'account_number',
    'ifsc_code'
]


class EncryptionService:
    """AES-256-GCM encryption service for sensitive data"""
    
    def __init__(self, master_key=None):
        """
        Initialize encryption service
        master_key: Base64 encoded master key or None to use env variable
        """
        if master_key:
            self.master_key = base64.b64decode(master_key)
        else:
            # Get from environment or generate new one
            env_key = os.environ.get('INTELLIDOC_MASTER_KEY')
            if env_key:
                self.master_key = base64.b64decode(env_key)
            else:
                # Generate a new key for development (should be set in production)
                self.master_key = secrets.token_bytes(32)
    
    def _derive_key(self, salt):
        """Derive a key from master key using PBKDF2"""
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        return kdf.derive(self.master_key)
    
    def encrypt(self, plaintext, document_id=None):
        """
        Encrypt plaintext data
        
        Args:
            plaintext: String to encrypt
            document_id: Optional document ID for key derivation
            
        Returns:
            dict with encrypted data, salt, and nonce (all base64 encoded)
        """
        if not plaintext:
            return None
        
        # Generate random salt and nonce
        salt = secrets.token_bytes(16)
        nonce = secrets.token_bytes(12)  # 96-bit nonce for GCM
        
        # Add document_id to salt if provided for document-specific encryption
        if document_id:
            salt = hashlib.sha256(salt + str(document_id).encode()).digest()[:16]
        
        # Derive key
        key = self._derive_key(salt)
        
        # Encrypt using AES-GCM
        aesgcm = AESGCM(key)
        ciphertext = aesgcm.encrypt(nonce, plaintext.encode('utf-8'), None)
        
        return {
            'ciphertext': base64.b64encode(ciphertext).decode('utf-8'),
            'salt': base64.b64encode(salt).decode('utf-8'),
            'nonce': base64.b64encode(nonce).decode('utf-8')
        }
    
    def decrypt(self, encrypted_data, document_id=None):
        """
        Decrypt encrypted data
        
        Args:
            encrypted_data: dict with ciphertext, salt, nonce
            document_id: Optional document ID used during encryption
            
        Returns:
            Decrypted plaintext string
        """
        if not encrypted_data or 'ciphertext' not in encrypted_data:
            return None
        
        try:
            # Decode base64
            ciphertext = base64.b64decode(encrypted_data['ciphertext'])
            salt = base64.b64decode(encrypted_data['salt'])
            nonce = base64.b64decode(encrypted_data['nonce'])
            
            # Derive key
            key = self._derive_key(salt)
            
            # Decrypt
            aesgcm = AESGCM(key)
            plaintext = aesgcm.decrypt(nonce, ciphertext, None)
            
            return plaintext.decode('utf-8')
        except Exception as e:
            return None
    
    def mask_value(self, value, field_type=None):
        """
        Mask sensitive value for display
        
        Args:
            value: The value to mask
            field_type: Type of field for smart masking
            
        Returns:
            Masked string (e.g., "XXXX XXXX 9012")
        """
        if not value:
            return None
        
        value_str = str(value)
        
        # Different masking strategies based on field type
        if field_type == 'aadhaar_number':
            # Show last 4 digits: XXXX XXXX 9012
            clean = value_str.replace(' ', '').replace('-', '')
            if len(clean) >= 4:
                return f"XXXX XXXX {clean[-4:]}"
        
        elif field_type == 'pan_number':
            # Show first 2 and last 2: AB****12X
            if len(value_str) >= 4:
                return f"{value_str[:2]}****{value_str[-2:]}"
        
        elif field_type == 'passport_number':
            # Show first letter and last 2: A*****67
            if len(value_str) >= 3:
                return f"{value_str[0]}*****{value_str[-2:]}"
        
        elif field_type in ['phone', 'mobile']:
            # Show last 4 digits: ******6789
            clean = ''.join(filter(str.isdigit, value_str))
            if len(clean) >= 4:
                return f"******{clean[-4:]}"
        
        elif field_type == 'email':
            # Show first 2 chars and domain: ab***@example.com
            if '@' in value_str:
                parts = value_str.split('@')
                if len(parts[0]) >= 2:
                    return f"{parts[0][:2]}***@{parts[1]}"
        
        elif field_type == 'address':
            # Show only city/state (last part)
            parts = value_str.split(',')
            if len(parts) > 1:
                return f"***, {parts[-1].strip()}"
        
        # Default masking: show first and last char
        if len(value_str) > 4:
            return f"{value_str[0]}{'*' * (len(value_str) - 2)}{value_str[-1]}"
        
        return '*' * len(value_str)


class AccessCodeManager:
    """Manages access codes for revealing sensitive data"""
    
    def __init__(self):
        self._codes = {}  # session_id -> {code, expiry, document_ids}
    
    def generate_code(self, session_id, document_ids=None, expiry_hours=24):
        """
        Generate a 6-digit access code for a session
        
        Args:
            session_id: Unique session identifier
            document_ids: List of document IDs this code grants access to
            expiry_hours: Hours until code expires
            
        Returns:
            6-digit access code string
        """
        code = ''.join([str(secrets.randbelow(10)) for _ in range(6)])
        expiry = datetime.now() + timedelta(hours=expiry_hours)
        
        self._codes[session_id] = {
            'code': code,
            'expiry': expiry,
            'document_ids': document_ids or [],
            'created_at': datetime.now()
        }
        
        return code
    
    def verify_code(self, session_id, code, document_id=None):
        """
        Verify an access code
        
        Args:
            session_id: Session identifier
            code: The code to verify
            document_id: Optional document ID to check access for
            
        Returns:
            bool: True if code is valid
        """
        if session_id not in self._codes:
            return False
        
        stored = self._codes[session_id]
        
        # Check expiry
        if datetime.now() > stored['expiry']:
            del self._codes[session_id]
            return False
        
        # Check code match
        if stored['code'] != code:
            return False
        
        # Check document access if specified
        if document_id and stored['document_ids']:
            if document_id not in stored['document_ids']:
                return False
        
        return True
    
    def revoke_code(self, session_id):
        """Revoke an access code"""
        if session_id in self._codes:
            del self._codes[session_id]
    
    def cleanup_expired(self):
        """Remove all expired codes"""
        now = datetime.now()
        expired = [sid for sid, data in self._codes.items() if now > data['expiry']]
        for sid in expired:
            del self._codes[sid]


def encrypt_sensitive_fields(extracted_data, document_id=None):
    """
    Encrypt all sensitive fields in extracted data
    
    Args:
        extracted_data: dict of extracted fields
        document_id: Optional document ID for encryption
        
    Returns:
        dict with sensitive fields encrypted
    """
    service = EncryptionService()
    result = {}
    
    for field_name, field_data in extracted_data.items():
        if field_name in SENSITIVE_FIELDS:
            value = field_data.get('value') if isinstance(field_data, dict) else field_data
            
            if value:
                encrypted = service.encrypt(str(value), document_id)
                masked = service.mask_value(value, field_name)
                
                result[field_name] = {
                    'encrypted': encrypted,
                    'masked': masked,
                    'confidence': field_data.get('confidence', 0) if isinstance(field_data, dict) else 0,
                    'method': field_data.get('method', 'unknown') if isinstance(field_data, dict) else 'unknown',
                    'is_sensitive': True
                }
            else:
                result[field_name] = field_data
        else:
            result[field_name] = field_data
    
    return result


def decrypt_sensitive_fields(encrypted_data, document_id=None):
    """
    Decrypt all sensitive fields in encrypted data
    
    Args:
        encrypted_data: dict with encrypted fields
        document_id: Optional document ID used during encryption
        
    Returns:
        dict with sensitive fields decrypted
    """
    service = EncryptionService()
    result = {}
    
    for field_name, field_data in encrypted_data.items():
        if isinstance(field_data, dict) and field_data.get('is_sensitive'):
            encrypted = field_data.get('encrypted')
            if encrypted:
                decrypted = service.decrypt(encrypted, document_id)
                result[field_name] = {
                    'value': decrypted,
                    'confidence': field_data.get('confidence', 0),
                    'method': field_data.get('method', 'unknown'),
                    'is_sensitive': True
                }
            else:
                result[field_name] = field_data
        else:
            result[field_name] = field_data
    
    return result


# Singleton instances
_encryption_service = None
_access_code_manager = None


def get_encryption_service():
    """Get or create encryption service singleton"""
    global _encryption_service
    if _encryption_service is None:
        _encryption_service = EncryptionService()
    return _encryption_service


def get_access_code_manager():
    """Get or create access code manager singleton"""
    global _access_code_manager
    if _access_code_manager is None:
        _access_code_manager = AccessCodeManager()
    return _access_code_manager
