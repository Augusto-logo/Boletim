"""HTTP response schemas for administrative features."""

from pydantic import BaseModel


class DashboardSummary(BaseModel):
    """Read-only summary displayed on the administrator dashboard."""

    professor_count: int
