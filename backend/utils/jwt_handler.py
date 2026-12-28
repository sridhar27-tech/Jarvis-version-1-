import jwt
from datetime import datetime, timedelta
from typing import Dict

class JWTHandler:
    def __init__(self, secret_key: str, algorithm='HS256'):
        self.secret_key = secret_key
        self.algorithm = algorithm
    
    def create_token(self, payload: Dict, expires_in_minutes=60) -> str:
        expiration = datetime.utcnow() + timedelta(minutes=expires_in_minutes)
        payload['exp'] = expiration
        return jwt.encode(payload, self.secret_key, algorithm=self.algorithm)
    
    def verify_token(self, token: str) -> Dict:
        try:
            return jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
        except jwt.ExpiredSignatureError:
            raise Exception('Token has expired')
        except jwt.InvalidTokenError:
            raise Exception('Invalid token')
