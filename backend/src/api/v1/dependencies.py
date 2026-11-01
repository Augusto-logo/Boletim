from django.conf import settings
from django.utils.crypto import constant_time_compare
from fastapi import HTTPException, Request
from starlette.status import HTTP_401_UNAUTHORIZED

from core.accounts.models import User


def current_user(request: Request) -> User:
    session = request.session
    user_id = session.get("_auth_user_id")
    backend = session.get("_auth_user_backend")
    session_hash = session.get("_auth_user_hash")
    if not user_id or backend not in settings.AUTHENTICATION_BACKENDS or not session_hash:
        raise HTTPException(HTTP_401_UNAUTHORIZED, "Autenticação necessária.")

    try:
        user = User.objects.get(pk=user_id, is_active=True)
    except User.DoesNotExist as error:
        raise HTTPException(HTTP_401_UNAUTHORIZED, "Sessão inválida.") from error

    if not constant_time_compare(session_hash, user.get_session_auth_hash()):
        session.flush()
        raise HTTPException(HTTP_401_UNAUTHORIZED, "Sessão expirada.")

    if user.role not in {User.Role.ADMINISTRATOR, User.Role.PROFESSOR}:
        raise HTTPException(HTTP_401_UNAUTHORIZED, "Conta não autorizada.")
    password_change_paths = {
        "/api/v1/auth/password",
        "/api/v1/auth/logout",
    }
    if user.must_change_password and request.url.path not in password_change_paths:
        raise HTTPException(403, "É necessário alterar a senha antes de continuar.")
    if request.session.session_key:
        from core.accounts.models import UserSession

        UserSession.objects.update_or_create(
            session_key=request.session.session_key,
            defaults={"user": user},
        )
    request.session.set_expiry(settings.SESSION_COOKIE_AGE)
    request.session.modified = True
    return user
