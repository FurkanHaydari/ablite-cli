import os
import base64
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

# The key to be kept in memory (Deleted when the server is closed or logged out)
_session_key = None

def derive_key(password: str, salt: bytes) -> bytes:
    """Derives a secure AES/Fernet key from the user password using PBKDF2."""
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=480000,
    )
    key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
    return key

def init_session(password: str, salt_hex: str):
    """Generates the key and saves it to RAM when logging into the system."""
    global _session_key
    salt = bytes.fromhex(salt_hex)
    _session_key = derive_key(password, salt)

def wipe_session():
    """Deletes the key from RAM in case of emergency or logout."""
    global _session_key
    _session_key = None

def is_unlocked() -> bool:
    return _session_key is not None

def encrypt_data(data: str) -> str:
    """Encrypts text (Before writing to the database)"""
    if not is_unlocked():
        raise Exception("System is locked, encryption cannot be performed!")
    f = Fernet(_session_key)
    return f.encrypt(data.encode('utf-8')).decode('utf-8')

def decrypt_data(token: str) -> str:
    """Decrypts encrypted text (When reading from the database)"""
    if not is_unlocked():
        raise Exception("System is locked, decryption cannot be performed!")
    f = Fernet(_session_key)
    return f.decrypt(token.encode('utf-8')).decode('utf-8')
