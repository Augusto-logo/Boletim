"""Password hashing and short-lived bearer token helpers."""

import os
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


def create_access_token(user_id: int) -> str:
    secret_key = get_token_secret()
    expires_at = datetime.now(UTC) + timedelta(minutes=TOKEN_LIFETIME_MINUTES)
    return jwt.encode(
        {"sub": str(user_id), "exp": expires_at}, secret_key, algorithm=TOKEN_ALGORITHM
    )


def decode_access_token(token: str) -> int | None:
    try:
        payload = jwt.decode(token, get_token_secret(), algorithms=[TOKEN_ALGORITHM])
        subject = payload.get("sub")
        return int(subject) if isinstance(subject, str) else None
    except (jwt.InvalidTokenError, RuntimeError, ValueError):
        return None


def get_token_secret() -> str:
    secret = os.getenv("JWT_SECRET_KEY")
    if not secret:
        raise RuntimeError("JWT_SECRET_KEY must be configured")
    if len(secret.encode()) < 32:
        raise RuntimeError("JWT_SECRET_KEY must be at least 32 bytes long")
    return secret
