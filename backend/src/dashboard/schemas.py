"""HTTP response schemas for the Superusuário dashboard."""

from pydantic import BaseModel


class DashboardSummary(BaseModel):
    """Read-only summary displayed on the Superusuário dashboard."""

    user_count: int
