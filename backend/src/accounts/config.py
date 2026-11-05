"""Authentication settings and protocol constants."""

import os

REFRESH_COOKIE_NAME = "boletim_refresh"
REFRESH_COOKIE_PATH = "/api/v1/auth"
SESSION_MAX_AGE_SECONDS = 24 * 60 * 60


def _positive_setting(name: str, default: int) -> int:
    value = int(os.getenv(name, str(default)))
    if value <= 0:
        raise RuntimeError(f"{name} must be a positive integer")
    return value


SESSION_IDLE_TIMEOUT_SECONDS = _positive_setting(
    "SESSION_IDLE_TIMEOUT_SECONDS", 30 * 60
)
LOGIN_MAX_FAILED_ATTEMPTS = _positive_setting("LOGIN_MAX_FAILED_ATTEMPTS", 5)
LOGIN_ATTEMPT_WINDOW_SECONDS = _positive_setting(
    "LOGIN_ATTEMPT_WINDOW_SECONDS", 15 * 60
)
LOGIN_LOCKOUT_SECONDS = _positive_setting("LOGIN_LOCKOUT_SECONDS", 15 * 60)
