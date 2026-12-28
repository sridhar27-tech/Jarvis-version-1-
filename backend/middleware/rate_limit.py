from functools import wraps
from flask import request, jsonify
from backend.utils.token_bucket import TokenBucket

rate_limiters = {}

def rate_limit(requests_per_minute=60):
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            client_ip = request.remote_addr
            if client_ip not in rate_limiters:
                rate_limiters[client_ip] = TokenBucket(
                    capacity=requests_per_minute,
                    refill_rate=requests_per_minute / 60.0
                )
            
            if not rate_limiters[client_ip].consume():
                return jsonify({'error': 'Rate limit exceeded'}), 429
            
            return f(*args, **kwargs)
        return wrapped
    return decorator
