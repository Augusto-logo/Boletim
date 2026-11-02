"""Public application object for ASGI servers and tests."""

from api.v1.application import create_application

application = create_application()

__all__ = ["application"]
