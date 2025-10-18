"""
Password Hashing Utilities
Using bcrypt for secure password hashing
"""

from passlib.context import CryptContext
import hashlib
from app.config.settings import settings

# Create password context with bcrypt
pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    bcrypt__rounds=settings.BCRYPT_ROUNDS
)


def hash_password(password: str) -> str:
    """
    Hash a password using bcrypt with SHA256 pre-hashing for long passwords
    
    bcrypt has a 72-byte limit. For passwords that might exceed this,
    we first hash them with SHA256 to ensure they fit within the limit.
    
    Args:
        password: Plain text password
        
    Returns:
        Hashed password
    """
    # Pre-hash with SHA256 to handle long passwords and ensure consistent length
    # This also provides defense in depth
    password_bytes = password.encode('utf-8')
    
    # If password is longer than 72 bytes, pre-hash it with SHA256
    if len(password_bytes) > 72:
        # SHA256 produces a 64-character hex string (32 bytes * 2)
        password = hashlib.sha256(password_bytes).hexdigest()
    
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a password against its hash
    
    Applies the same pre-hashing logic as hash_password to ensure
    passwords longer than 72 bytes are handled correctly.
    
    Args:
        plain_password: Plain text password
        hashed_password: Hashed password from database
        
    Returns:
        True if password matches, False otherwise
    """
    # Apply same pre-hashing logic as hash_password
    password_bytes = plain_password.encode('utf-8')
    
    # If password is longer than 72 bytes, pre-hash it with SHA256
    if len(password_bytes) > 72:
        plain_password = hashlib.sha256(password_bytes).hexdigest()
    return pwd_context.verify(plain_password, hashed_password)


def needs_update(hashed_password: str) -> bool:
    """
    Check if password hash needs to be updated
    (e.g., if bcrypt rounds have been increased)
    
    Args:
        hashed_password: Hashed password from database
        
    Returns:
        True if needs update, False otherwise
    """
    return pwd_context.needs_update(hashed_password)
