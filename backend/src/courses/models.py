"""Persistence model for the canonical course catalog."""

from sqlalchemy import String, UniqueConstraint
from sqlmodel import Field, SQLModel


class Course(SQLModel, table=True):
    """A canonical academic course used to associate report-card batches."""

    __tablename__ = "courses"
    __table_args__ = (UniqueConstraint("normalized_name"),)

    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(sa_type=String(255), min_length=1, max_length=255)
    normalized_name: str = Field(sa_type=String(255), max_length=255)
