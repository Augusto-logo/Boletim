"""Composition root for the versioned API application."""

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from starlette.exceptions import HTTPException as StarletteHTTPException

from accounts.security import get_token_secret
from api.v1.middleware.auth_activity import record_authenticated_activity
from api.v1.problems import (
    http_exception_handler,
    request_validation_exception_handler,
    unhandled_exception_handler,
)
from api.v1.routes import router
from core.database import initialize_database, shutdown_database
from integrations.neonize.client import NeonizeClient
from whatsapp.services import WHATSAPP_SESSION_DIR, WhatsAppClient, WhatsAppService


def create_whatsapp_client(session_dir: Path) -> WhatsAppClient:
    """Build the production adapter; integration entrypoints may override this."""
    return NeonizeClient(session_dir)


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    get_token_secret()
    application.state.database_engine = await initialize_database()
    application.state.session_factory = async_sessionmaker(
        application.state.database_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    # Cria o serviço singleton e restaura a sessão persistente na inicialização.
    whatsapp_dir = Path(os.getenv("WHATSAPP_SESSION_DIR", str(WHATSAPP_SESSION_DIR)))
    whatsapp_service = WhatsAppService(
        create_whatsapp_client(whatsapp_dir / "session"),
        whatsapp_dir / "account.json",
    )
    application.state.whatsapp_service = whatsapp_service
    try:
        await whatsapp_service.restore()
        yield
    finally:
        try:
            await whatsapp_service.close()
        finally:
            await shutdown_database(application.state.database_engine)


def create_application() -> FastAPI:
    application = FastAPI(
        title="Boletim API",
        version="0.1.0",
        docs_url="/api/docs",
        openapi_url="/api/openapi",
        redoc_url=None,
        lifespan=lifespan,
    )

    application.middleware("http")(record_authenticated_activity)

    application.add_exception_handler(
        RequestValidationError,
        request_validation_exception_handler,  # type: ignore[arg-type]
    )
    application.add_exception_handler(
        StarletteHTTPException,
        http_exception_handler,  # type: ignore[arg-type]
    )
    application.add_exception_handler(
        Exception,
        unhandled_exception_handler,
    )
    application.include_router(router)
    return application
