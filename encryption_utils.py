"""
Encryption utilities for message encryption/decryption using EncryptKey
This module handles the encryption layer before steganography
"""

import hashlib
import base64
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import os


class MessageEncryption:
    """
    Message encryption/decryption using EncryptKey
    This provides the encryption layer before applying steganography
    """
    
    def __init__(self):
        pass
    
    def _derive_key_from_encrypt_key(self, encrypt_key: str, salt: bytes = None) -> tuple[bytes, bytes]:
        """
        Derive a Fernet-compatible key from EncryptKey using PBKDF2
        
        Args:
            encrypt_key: The user-provided encryption key
            salt: Salt for key derivation (generated if None)
            
        Returns:
            Tuple of (derived_key, salt)
        """
        if salt is None:
            salt = os.urandom(16)  # 16 bytes salt
        
        # Use PBKDF2 with SHA256 to derive key
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,  # 32 bytes for Fernet
            salt=salt,
            iterations=100000,  # 100k iterations for security
        )
        
        key = base64.urlsafe_b64encode(kdf.derive(encrypt_key.encode()))
        return key, salt
    
    def encrypt_message(self, message: str, encrypt_key: str) -> str:
        """
        Encrypt a message using EncryptKey
        
        Args:
            message: Plain text message to encrypt
            encrypt_key: User-provided encryption key
            
        Returns:
            Base64-encoded encrypted message with embedded salt
        """
        if not encrypt_key.strip():
            return message  # No encryption if no key provided
        
        try:
            # Generate salt and derive key
            fernet_key, salt = self._derive_key_from_encrypt_key(encrypt_key)
            
            # Create Fernet cipher
            fernet = Fernet(fernet_key)
            
            # Encrypt the message
            encrypted_bytes = fernet.encrypt(message.encode('utf-8'))
            
            # Combine salt + encrypted data
            combined = salt + encrypted_bytes
            
            # Return as base64 string
            return base64.urlsafe_b64encode(combined).decode('ascii')
            
        except Exception as e:
            raise ValueError(f"Encryption failed: {str(e)}")
    
    def decrypt_message(self, encrypted_data: str, encrypt_key: str) -> str:
        """
        Decrypt a message using EncryptKey
        
        Args:
            encrypted_data: Base64-encoded encrypted message with embedded salt
            encrypt_key: User-provided encryption key (must match encryption key)
            
        Returns:
            Decrypted plain text message
        """
        if not encrypt_key.strip():
            return encrypted_data  # No decryption if no key provided
        
        try:
            # Decode from base64
            combined = base64.urlsafe_b64decode(encrypted_data.encode('ascii'))
            
            # Extract salt (first 16 bytes) and encrypted data
            salt = combined[:16]
            encrypted_bytes = combined[16:]
            
            # Derive key using the same salt
            fernet_key, _ = self._derive_key_from_encrypt_key(encrypt_key, salt)
            
            # Create Fernet cipher
            fernet = Fernet(fernet_key)
            
            # Decrypt the message
            decrypted_bytes = fernet.decrypt(encrypted_bytes)
            
            # Return as string
            return decrypted_bytes.decode('utf-8')
            
        except Exception as e:
            raise ValueError(f"Decryption failed - incorrect EncryptKey or corrupted data: {str(e)}")
    
    def is_encrypted_data(self, data: str) -> bool:
        """
        Check if data appears to be encrypted (base64 format with sufficient length)
        
        Args:
            data: String to check
            
        Returns:
            True if data appears to be encrypted
        """
        try:
            # Try to decode as base64
            decoded = base64.urlsafe_b64decode(data.encode('ascii'))
            # Encrypted data should be at least 16 (salt) + 44 (min Fernet) = 60 bytes
            return len(decoded) >= 60
        except:
            return False


# Global instance for easy import
message_encryption = MessageEncryption()
