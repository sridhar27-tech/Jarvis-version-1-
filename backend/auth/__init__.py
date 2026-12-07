"""
JARVIS Authentication Module
JWT-based authentication for JARVIS v2.0
"""

from .jwt_handler import (
    create_access_token,
    create_refresh_token,
    verify_token,
    decode_token,
    get_current_user
)

from .password import (
    hash_password,
    verify_password
)

__all__ = [
    "create_access_token",
    "create_refresh_token",
    "verify_token",
    "decode_token",
    "get_current_user",
    "hash_password",
    "verify_password"
]
