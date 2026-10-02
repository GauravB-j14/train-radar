"""Password hashing and JWT tokens."""

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

import jwt

from app.config import get_settings

# Passwords are stored like:  pbkdf2_sha256$<rounds>$<salt>$<hash>
# PBKDF2 is a standard, secure password hashing method built into Python.
_SCHEME = "pbkdf2_sha256"


def hash_password(password: str) -> str:
    """Turn a plain password into a salted hash. The plain password is never stored."""
    iterations = get_settings().password_hash_iterations
    salt = secrets.token_bytes(16)  # random salt: same password -> different hash
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return f"{_SCHEME}${iterations}${salt.hex()}${digest.hex()}"


def verify_password(plain_password: str, stored_hash: str) -> bool:
    """Check a password against a stored hash."""
    try:
        scheme, iterations_text, salt_hex, digest_hex = stored_hash.split("$")
        if scheme != _SCHEME:
            return False
        iterations = int(iterations_text)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
    except ValueError:
        return False

    actual = hashlib.pbkdf2_hmac(
        "sha256", plain_password.encode("utf-8"), salt, iterations, dklen=len(expected)
    )
    # compare_digest avoids timing attacks.
    return hmac.compare_digest(actual, expected)


def create_access_token(user_id: int, expires_delta: timedelta | None = None) -> str:
    """Create a signed JWT. "sub" (subject) holds the user's id."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expires = now + (expires_delta or timedelta(minutes=settings.access_token_expire_minutes))
    payload = {"sub": str(user_id), "iat": now, "exp": expires}
    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> int | None:
    """Return the user id inside a valid token, or None if the token is bad/expired."""
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.jwt_algorithm],
            options={"require": ["exp", "sub"]},
        )
        return int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        return None
