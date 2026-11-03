"""HTTP request and response schemas for courses."""

from pydantic import BaseModel, ConfigDict, Field, field_validator


def normalize_course_name(name: str) -> str:
    """Normalize spacing and case for matching course names from PDFs."""
    normalized = " ".join(name.split()).casefold()
    if not normalized:
        raise ValueError("Course name cannot be blank")
    return normalized


def clean_course_name(name: str) -> str:
    """Trim and collapse whitespace while preserving the chosen display case."""
    cleaned = " ".join(name.split())
    if not cleaned:
        raise ValueError("Course name cannot be blank")
    return cleaned


class CourseCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=255)

    @field_validator("name")
    @classmethod
    def clean_name(cls, name: str) -> str:
        return clean_course_name(name)


class CourseUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=255)

    @field_validator("name")
    @classmethod
    def clean_name(cls, name: str) -> str:
        return clean_course_name(name)


class CourseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
