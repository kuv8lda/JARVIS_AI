from cryptography.fernet import Fernet, InvalidToken
import base64
import os
from loguru import logger

class SecurityManager:
    @staticmethod
    def generate_key(salt: str) -> bytes:
        try:
            if not salt or len(salt) < 8:
                raise ValueError("Salt must be at least 8 characters long")
            return base64.urlsafe_b64encode(salt.encode().ljust(32, b'0'))
        except Exception as e:
            logger.error(f"Key generation failed: {e}")
            raise

    @staticmethod
    def encrypt(data: str, salt: str) -> str:
        try:
            if not data:
                raise ValueError("Data cannot be empty")
            key = SecurityManager.generate_key(salt)
            f = Fernet(key)
            return f.encrypt(data.encode()).decode()
        except Exception as e:
            logger.error(f"Encryption failed: {e}")
            raise

    @staticmethod
    def decrypt(token: str, salt: str) -> str:
        try:
            if not token:
                raise ValueError("Token cannot be empty")
            key = SecurityManager.generate_key(salt)
            f = Fernet(key)
            return f.decrypt(token.encode()).decode()
        except InvalidToken:
            logger.error("Invalid token or salt for decryption")
            raise ValueError("Invalid token or salt")
        except Exception as e:
            logger.error(f"Decryption failed: {e}")
            raise
