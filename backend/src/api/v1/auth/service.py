import hashlib
import re

from django.conf import settings
from django.contrib.auth import (
    BACKEND_SESSION_KEY,
    HASH_SESSION_KEY,
    SESSION_KEY,
    authenticate,
)
from django.contrib.auth.password_validation import validate_password
from django.core.cache import cache
from django.core.exceptions import ValidationError
from fastapi import HTTPException, Request

from core.accounts.models import User


def _throttle_key(request: Request, username: str) -> str:
    remote_addr = request.client.host if request.client else "unknown"
    digest = hashlib.sha256(f"{username.strip().lower()}:{remote_addr}".encode()).hexdigest()
    return f"accounts:login:{digest}"


def login_user(request: Request, username: str, password: str) -> User:
    key = _throttle_key(request, username)
    attempts = cache.get(key, 0)
    if settings.ACCOUNTS_LOGIN_MAX_ATTEMPTS and attempts >= settings.ACCOUNTS_LOGIN_MAX_ATTEMPTS:
        raise HTTPException(status_code=429, detail="Muitas tentativas de acesso. Aguarde.")

    user = authenticate(None, username=username.strip().lower(), password=password)
    if not user or user.role not in {User.Role.ADMINISTRATOR, User.Role.PROFESSOR}:
        cache.set(key, attempts + 1, settings.ACCOUNTS_LOGIN_COOLDOWN_SECONDS)
        raise HTTPException(status_code=401, detail="Usuário ou senha inválidos.")

    cache.delete(key)
    session = request.session
    session.cycle_key()
    session[SESSION_KEY] = str(user.pk)
    session[BACKEND_SESSION_KEY] = settings.AUTHENTICATION_BACKENDS[0]
    session[HASH_SESSION_KEY] = user.get_session_auth_hash()
    session.set_expiry(settings.SESSION_COOKIE_AGE)
    session.modified = True
    return user


def logout_user(request: Request) -> None:
    request.session.flush()


def change_password(request: Request, user: User, new_password: str) -> None:
    if user.role == User.Role.PROFESSOR and not user.must_change_password:
        raise HTTPException(
            status_code=403,
            detail="Professores não podem alterar a própria senha.",
        )
    try:
        if user.role == User.Role.ADMINISTRATOR:
            if len(new_password) < 4:
                raise ValidationError("A senha deve ter pelo menos 4 caracteres.")
        else:
            validate_password(new_password, user)
    except ValidationError as error:
        raise HTTPException(status_code=422, detail=list(error.messages)) from error

    user.set_password(new_password)
    user.must_change_password = False
    user.save(update_fields=["password", "must_change_password"])
    session = request.session
    session[HASH_SESSION_KEY] = user.get_session_auth_hash()
    session.modified = True


def update_admin_profile(user: User, display_name: str, whatsapp_number: str) -> User:
    number = whatsapp_number.strip()
    if number and not re.fullmatch(r"\+\d{8,15}", number):
        raise HTTPException(
            status_code=422,
            detail="Informe o número em formato E.164, começando por +.",
        )
    user.display_name = display_name.strip()
    user.whatsapp_number = number
    try:
        user.full_clean(exclude={"password", "last_login"})
        user.save(update_fields=["display_name", "whatsapp_number"])
    except ValidationError as error:
        raise HTTPException(status_code=422, detail=list(error.messages)) from error
    return user
