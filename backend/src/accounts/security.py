"""Password hashing, access tokens, and refresh-token helpers."""

import hashlib
import os
import secrets
from datetime import UTC, datetime, timedelta

import jwt
from pwdlib import PasswordHash

TOKEN_ALGORITHM = "HS256"
TOKEN_LIFETIME_MINUTES = 15
password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    return password_hash.verify(password, hashed_password)


def create_access_token(user_id: int, session_id: str) -> str:
    secret_key = get_token_secret()
    expires_at = datetime.now(UTC) + timedelta(minutes=TOKEN_LIFETIME_MINUTES)
    return jwt.encode(
        {
            "sub": str(user_id),
            "sid": session_id,
            "exp": expires_at,
        },
        secret_key,
        algorithm=TOKEN_ALGORITHM,
    )


def decode_access_token(token: str) -> tuple[int, str] | None:
    try:
        payload = jwt.decode(token, get_token_secret(), algorithms=[TOKEN_ALGORITHM])
        subject = payload.get("sub")
        session_id = payload.get("sid")
        if isinstance(subject, str) and isinstance(session_id, str):
            return int(subject), session_id
        return None
    except (jwt.InvalidTokenError, RuntimeError, ValueError):
        return None


def create_refresh_token() -> str:
    return secrets.token_urlsafe(48)


def hash_refresh_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def get_token_secret() -> str:
    secret = os.getenv("JWT_SECRET_KEY")
    if not secret:
        raise RuntimeError("JWT_SECRET_KEY must be configured")
    if len(secret.encode()) < 32:
        raise RuntimeError("JWT_SECRET_KEY must be at least 32 bytes long")
    return secret
