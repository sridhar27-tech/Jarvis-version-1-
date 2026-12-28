from cryptography.fernet import Fernet
import os

class Encryptor:
    def __init__(self):
        key = os.getenv('ENCRYPTION_KEY', Fernet.generate_key())
        self.cipher = Fernet(key)
    
    def encrypt(self, data: str) -> bytes:
        return self.cipher.encrypt(data.encode())
    
    def decrypt(self, encrypted_data: bytes) -> str:
        return self.cipher.decrypt(encrypted_data).decode()
