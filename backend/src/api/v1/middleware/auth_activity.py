"""Track successful authenticated product activity for browser sessions."""

import logging

from fastapi import Request, Response
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from starlette.middleware.base import RequestResponseEndpoint

from accounts.services import record_auth_session_activity

logger = logging.getLogger(__name__)


async def record_authenticated_activity(
    request: Request, call_next: RequestResponseEndpoint
) -> Response:
    """Advance a session after its authenticated product request succeeds."""
    response = await call_next(request)
    session_id = getattr(request.state, "auth_session_id", None)
    if session_id is None or not 200 <= response.status_code < 300:
        return response
    try:
        session_factory = getattr(request.app.state, "session_factory", None)
        if session_factory is None:
            bind = getattr(request.state, "auth_activity_bind", None)
            if bind is None:
                return response
            session_factory = async_sessionmaker(
                bind=bind,
                class_=AsyncSession,
                expire_on_commit=False,
            )
        async with session_factory() as session:
            await record_auth_session_activity(session, session_id)
    except Exception:
        logger.exception("Could not update authentication session activity")
    return response
