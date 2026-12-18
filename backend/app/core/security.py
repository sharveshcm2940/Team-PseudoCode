"""
Password hashing and signed access tokens using only the standard library.

- Passwords: scrypt with a per-user random salt, compared in constant time.
- Tokens: `base64url(payload).base64url(HMAC-SHA256)` with an expiry. Not JWT, but equivalent for this use.
  Set AUTH_SECRET in production; if empty, a random secret is generated at startup (tokens then die on restart).
"""

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from typing import Optional, Tuple

from app.core.config import settings
from app.core.logging import logger

_generated_secret: Optional[bytes] = None


def _secret() -> bytes:
    global _generated_secret
    if settings.AUTH_SECRET:
        return settings.AUTH_SECRET.encode()
    if _generated_secret is None:
        _generated_secret = secrets.token_bytes(32)
        logger.warning("AUTH_SECRET is not set: using a random per-process secret. Tokens expire on restart.")
    return _generated_secret


def hash_password(password: str, salt: Optional[bytes] = None) -> Tuple[str, str]:
    salt = salt or os.urandom(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return digest.hex(), salt.hex()


def verify_password(password: str, password_hash: str, salt_hex: str) -> bool:
    digest, _ = hash_password(password, bytes.fromhex(salt_hex))
    return hmac.compare_digest(digest, password_hash)


def _b64(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def _unb64(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def create_token(student_id: int, minutes: Optional[int] = None) -> str:
    exp = int(time.time()) + 60 * (minutes if minutes is not None else settings.AUTH_TOKEN_MINUTES)
    body = _b64(json.dumps({"sub": student_id, "exp": exp}, separators=(",", ":")).encode())
    sig = _b64(hmac.new(_secret(), body.encode(), hashlib.sha256).digest())
    return f"{body}.{sig}"


def read_token(token: str) -> Optional[int]:
    """Returns the student id, or None for malformed, tampered or expired tokens."""
    try:
        body, sig = token.split(".", 1)
        expected = _b64(hmac.new(_secret(), body.encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(sig, expected):
            return None
        data = json.loads(_unb64(body))
        if int(data["exp"]) < time.time():
            return None
        return int(data["sub"])
    except Exception:
        return None
