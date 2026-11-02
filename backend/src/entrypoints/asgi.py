"""ASGI entrypoint exported to the server."""

from api.v1.app import application

__all__ = ["application"]
