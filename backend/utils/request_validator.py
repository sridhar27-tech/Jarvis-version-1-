from typing import Dict, Any, List

class RequestValidator:
    @staticmethod
    def validate_required_fields(data: Dict, required_fields: List[str]) -> Dict[str, Any]:
        missing = [field for field in required_fields if field not in data]
        return {
            'valid': len(missing) == 0,
            'missing_fields': missing
        }
    
    @staticmethod
    def validate_types(data: Dict, type_map: Dict[str, type]) -> bool:
        for field, expected_type in type_map.items():
            if field in data and not isinstance(data[field], expected_type):
                return False
        return True
