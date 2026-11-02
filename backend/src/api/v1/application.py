"""Composition root for the versioned API application."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from accounts.security import get_token_secret
from api.v1.routes import router
from core.database import initialize_database, shutdown_database


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    get_token_secret()
    application.state.database_engine = await initialize_database()
    application.state.session_factory = async_sessionmaker(
        application.state.database_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    try:
        yield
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
    application.include_router(router)
    return application
