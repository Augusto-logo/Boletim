"""HTTP request and response schemas for accounts."""

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from accounts.models import AccountRole
from core.phone_numbers import normalize_brazilian_phone


class UserCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=1024)
    role: AccountRole
    phone_number: str | None = Field(default=None, min_length=12, max_length=13)

    @field_validator("phone_number")
    @classmethod
    def validate_phone_number(cls, phone_number: str | None) -> str | None:
        if phone_number is None:
            return None
        return normalize_brazilian_phone(phone_number)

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
    phone_number: str | None = Field(default=None, min_length=12, max_length=13)

    @field_validator("username")
    @classmethod
    def normalize_username(cls, username: str | None) -> str | None:
        if username is None:
            return None
        normalized = username.strip()
        if not normalized:
            raise ValueError("Username cannot be blank")
        return normalized

    @field_validator("phone_number")
    @classmethod
    def validate_phone_number(cls, phone_number: str | None) -> str | None:
        if phone_number is None:
            return None
        return normalize_brazilian_phone(phone_number)

    @model_validator(mode="after")
    def require_update_field(self) -> "UserUpdate":
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided")
        nullable_fields = {"phone_number"}
        for field in self.model_fields_set:
            if field in nullable_fields:
                continue
            if getattr(self, field) is None:
                raise ValueError("Update fields cannot be null")
        return self


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    role: AccountRole
    phone_number: str | None
    is_super_user: bool
    is_deleted: bool


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
