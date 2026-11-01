import os
import sys
from pathlib import Path

from asgiref.sync import sync_to_async
from fastapi import FastAPI, Request
from fastapi.openapi.docs import get_swagger_ui_html
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import HTMLResponse, JSONResponse

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.config.settings")

import django

django.setup()

from django.conf import settings  # noqa: E402
from django.contrib.sessions.backends.db import SessionStore  # noqa: E402
from django.db import connection  # noqa: E402
from django.middleware.csrf import (  # noqa: E402
    _does_token_match,
    _get_new_csrf_string,
)

from api.v1.admin.endpoints import router as admin_router  # noqa: E402
from api.v1.auth.endpoints import router as auth_router  # noqa: E402

app = FastAPI(
    title="Boletim API",
    version="1.0.0",
    docs_url=None,
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)
app.include_router(auth_router, prefix="/api/v1")
app.include_router(admin_router, prefix="/api/v1")


class DjangoSessionMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        session_key = request.cookies.get(settings.SESSION_COOKIE_NAME)
        session = await sync_to_async(SessionStore, thread_sensitive=True)(session_key=session_key)
        request.scope["session"] = session

        if request.method in {"POST", "PUT", "PATCH", "DELETE"} and request.url.path.startswith(
            "/api/"
        ):
            cookie_token = request.cookies.get(settings.CSRF_COOKIE_NAME, "")
            header_token = request.headers.get("x-csrftoken", "")
            if (
                not cookie_token
                or not header_token
                or not _does_token_match(header_token, cookie_token)
            ):
                return JSONResponse({"detail": "Token CSRF inválido ou ausente."}, status_code=403)

        response = await call_next(request)
        if session.modified:
            if session.session_key:
                await sync_to_async(session.save, thread_sensitive=True)()
                response.set_cookie(
                    settings.SESSION_COOKIE_NAME,
                    session.session_key,
                    max_age=settings.SESSION_COOKIE_AGE,
                    httponly=True,
                    secure=settings.SESSION_COOKIE_SECURE,
                    samesite=settings.SESSION_COOKIE_SAMESITE,
                    path=settings.SESSION_COOKIE_PATH,
                )
            else:
                response.delete_cookie(
                    settings.SESSION_COOKIE_NAME,
                    path=settings.SESSION_COOKIE_PATH,
                )
        return response


app.add_middleware(DjangoSessionMiddleware)


@app.get("/api/docs", include_in_schema=False)
def swagger_docs():
    response = get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title=f"{app.title} - Swagger UI",
    )
    html = response.body.decode("utf-8")
    csrf_interceptor = """requestInterceptor: async (request) => {
        if (["POST", "PUT", "PATCH", "DELETE"].includes(request.method?.toUpperCase())) {
            const response = await fetch("/api/v1/auth/csrf", { credentials: "same-origin" });
            if (!response.ok) throw new Error("Não foi possível obter o token CSRF.");
            const { csrfToken } = await response.json();
            request.headers = request.headers || {};
            request.headers["X-CSRFToken"] = csrfToken;
        }
        return request;
    },
    withCredentials: true,"""
    html = html.replace("SwaggerUIBundle({", f"SwaggerUIBundle({{\n    {csrf_interceptor}", 1)
    return HTMLResponse(html)


@app.get("/health/", tags=["health"])
def health():
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except Exception:
        return JSONResponse(
            {"status": "error", "service": "api", "database": "unavailable"},
            status_code=503,
        )
    return {"status": "ok", "service": "api", "database": "ok"}


@app.get("/api/v1/auth/csrf", tags=["authentication"])
def csrf_token():
    token = _get_new_csrf_string()
    from django.middleware.csrf import _mask_cipher_secret

    masked_token = _mask_cipher_secret(token)
    response = JSONResponse({"csrfToken": masked_token})
    response.set_cookie(
        settings.CSRF_COOKIE_NAME,
        token,
        httponly=True,
        secure=settings.CSRF_COOKIE_SECURE,
        samesite=settings.CSRF_COOKIE_SAMESITE,
        path=settings.CSRF_COOKIE_PATH,
    )
    return response
