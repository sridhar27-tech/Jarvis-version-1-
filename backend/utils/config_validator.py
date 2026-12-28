import os
from typing import Dict, List

class ConfigValidator:
    REQUIRED_VARS = [
        'OPENAI_API_KEY',
        'DATABASE_URL',
        'SECRET_KEY'
    ]
    
    @classmethod
    def validate(cls) -> Dict[str, List[str]]:
        missing = []
        for var in cls.REQUIRED_VARS:
            if not os.getenv(var):
                missing.append(var)
        
        return {
            'valid': len(missing) == 0,
            'missing': missing
        }
