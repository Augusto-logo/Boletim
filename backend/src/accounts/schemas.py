"""HTTP request and response schemas for accounts."""

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from accounts.models import AccountRole


class UserCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=1024)
    role: AccountRole

    @field_validator("username")
    @classmethod
    def normalize_username(cls, username: str) -> str:
        normalized = username.strip()
        if not normalized:
            raise ValueError("Username cannot be blank")
        return normalized


class UserUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username: str | None = Field(default=None, min_length=1, max_length=100)
    password: str | None = Field(default=None, min_length=1, max_length=1024)
    role: AccountRole | None = None

    @field_validator("username")
    @classmethod
    def normalize_username(cls, username: str | None) -> str | None:
        if username is None:
            return None
        normalized = username.strip()
        if not normalized:
            raise ValueError("Username cannot be blank")
        return normalized

    @model_validator(mode="after")
    def require_update_field(self) -> "UserUpdate":
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided")
        if any(getattr(self, field) is None for field in self.model_fields_set):
            raise ValueError("Update fields cannot be null")
        return self


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    role: AccountRole
    is_super_user: bool
    is_deleted: bool


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
