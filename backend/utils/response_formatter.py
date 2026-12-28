from typing import Dict, Any

class ResponseFormatter:
    @staticmethod
    def success(data: Any, message: str = 'Success') -> Dict:
        return {
            'status': 'success',
            'message': message,
            'data': data
        }
    
    @staticmethod
    def error(message: str, code: int = 400) -> Dict:
        return {
            'status': 'error',
            'message': message,
            'code': code
        }
