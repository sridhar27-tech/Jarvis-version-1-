from functools import lru_cache
import hashlib
import json

class CacheManager:
    def __init__(self, max_size=128):
        self.max_size = max_size
        self.cache = {}
    
    def get_key(self, data: dict) -> str:
        json_str = json.dumps(data, sort_keys=True)
        return hashlib.md5(json_str.encode()).hexdigest()
    
    def get(self, key: str):
        return self.cache.get(key)
    
    def set(self, key: str, value):
        if len(self.cache) >= self.max_size:
            # Remove oldest entry
            self.cache.pop(next(iter(self.cache)))
        self.cache[key] = value
