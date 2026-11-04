"""HTTP helpers for the browser authentication cookie and request checks."""

from datetime import UTC, datetime
from urllib.parse import urlparse

from fastapi import HTTPException, Request, Response

from accounts.config import (
    REFRESH_COOKIE_NAME,
    REFRESH_COOKIE_PATH,
    SESSION_MAX_AGE_SECONDS,
)


def set_refresh_cookie(
    response: Response,
    token: str,
    remember_me: bool,
    secure: bool,
    expires_at: datetime | None,
) -> None:
    """Set the HttpOnly refresh cookie, persistent only when requested."""
    if expires_at is not None:
        expires_at = _as_utc(expires_at)
    max_age = None
    if remember_me and expires_at is not None:
        max_age = max(0, int((expires_at - datetime.now(UTC)).total_seconds()))
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=token,
        max_age=min(max_age, SESSION_MAX_AGE_SECONDS) if max_age is not None else None,
        expires=_as_utc(expires_at) if remember_me and expires_at is not None else None,
        httponly=True,
        secure=secure,
        samesite="lax",
        path=REFRESH_COOKIE_PATH,
    )


def clear_refresh_cookie(response: Response, secure: bool) -> None:
    """Remove the refresh cookie using the same scope and security flags."""
    response.delete_cookie(
        key=REFRESH_COOKIE_NAME,
        httponly=True,
        secure=secure,
        samesite="lax",
        path=REFRESH_COOKIE_PATH,
    )


def require_same_origin(request: Request, *, required: bool = False) -> None:
    """Reject cross-origin requests that could operate on the auth cookie."""
    origin = request.headers.get("origin")
    if origin is None:
        if required:
            raise HTTPException(
                status_code=403, detail="A origem da solicitação não foi informada."
            )
        return
    parsed_origin = urlparse(origin)
    request_scheme = request.headers.get("x-forwarded-proto", request.url.scheme)
    if (
        parsed_origin.netloc != request.headers.get("host")
        or parsed_origin.scheme != request_scheme
    ):
        raise HTTPException(
            status_code=403, detail="Solicitação de outra origem não permitida."
        )


def is_secure_request(request: Request) -> bool:
    """Respect HTTPS directly or as forwarded by the trusted proxy."""
    return (
        request.url.scheme == "https"
        or request.headers.get("x-forwarded-proto") == "https"
    )


def _as_utc(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value
