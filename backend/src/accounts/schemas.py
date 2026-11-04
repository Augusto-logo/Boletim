"""HTTP request and response schemas for accounts."""

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationInfo,
    field_validator,
    model_validator,
)

from accounts.models import AccountRole
from core.phone_numbers import normalize_brazilian_phone


class UserCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, max_length=255)
    username: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=1024)
    role: AccountRole
    phone_number: str | None = Field(default=None, min_length=12, max_length=13)
    course_ids: list[int] = Field(default_factory=list)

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

    @field_validator("name")
    @classmethod
    def normalize_name(cls, name: str | None) -> str | None:
        if name is None:
            return None
        return name.strip() or None


class UserUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, max_length=255)
    username: str | None = Field(default=None, min_length=1, max_length=100)
    password: str | None = Field(default=None, min_length=1, max_length=1024)
    role: AccountRole | None = None
    phone_number: str | None = Field(default=None, min_length=12, max_length=13)
    course_ids: list[int] | None = None

    @field_validator("username")
    @classmethod
    def normalize_username(cls, username: str | None) -> str | None:
        if username is None:
            return None
        normalized = username.strip()
        if not normalized:
            raise ValueError("Username cannot be blank")
        return normalized

    @field_validator("name")
    @classmethod
    def normalize_name(cls, name: str | None) -> str | None:
        if name is None:
            return None
        return name.strip() or None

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
        nullable_fields = {"phone_number", "name"}
        for field in self.model_fields_set:
            if field in nullable_fields:
                continue
            if getattr(self, field) is None:
                raise ValueError("Update fields cannot be null")
        return self


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str | None
    username: str
    role: AccountRole
    phone_number: str | None
    is_super_user: bool
    must_change_password: bool
    is_deleted: bool
    course_ids: list[int] = Field(default_factory=list)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class InitialPasswordSet(BaseModel):
    model_config = ConfigDict(extra="forbid")

    password: str = Field(min_length=9, max_length=1024)
    confirmation: str = Field(min_length=1, max_length=1024)

    @field_validator("confirmation")
    @classmethod
    def validate_confirmation(cls, confirmation: str, info: ValidationInfo) -> str:
        password = info.data.get("password")
        if password is not None and password != confirmation:
            raise ValueError("Password confirmation does not match")
        return confirmation


class ProfileUpdate(BaseModel):
    """Fields a signed-in user can update on their own profile."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, max_length=255)
    username: str | None = Field(default=None, min_length=1, max_length=100)
    phone_number: str | None = Field(default=None, min_length=10, max_length=13)

    @field_validator("username")
    @classmethod
    def normalize_username(cls, username: str | None) -> str | None:
        if username is None:
            return None
        normalized = username.strip()
        if not normalized:
            raise ValueError("Username cannot be blank")
        return normalized

    @field_validator("name")
    @classmethod
    def normalize_name(cls, name: str | None) -> str | None:
        if name is None:
            return None
        return name.strip() or None

    @field_validator("phone_number")
    @classmethod
    def validate_phone_number(cls, phone_number: str | None) -> str | None:
        if phone_number is None:
            return None
        digits = phone_number.removeprefix("+")
        if len(digits) in {10, 11}:
            digits = f"55{digits}"
        return normalize_brazilian_phone(digits)

    @model_validator(mode="after")
    def require_update_field(self) -> "ProfileUpdate":
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided")
        for field in self.model_fields_set:
            if field in {"phone_number", "name"}:
                continue
            if getattr(self, field) is None:
                raise ValueError("Update fields cannot be null")
        return self


class PasswordChange(BaseModel):
    """Credentials required to change the signed-in user's password."""

    model_config = ConfigDict(extra="forbid")

    current_password: str = Field(min_length=1, max_length=1024)
    new_password: str = Field(min_length=9, max_length=1024)
    confirmation: str = Field(min_length=1, max_length=1024)

    @field_validator("confirmation")
    @classmethod
    def validate_confirmation(cls, confirmation: str, info: ValidationInfo) -> str:
        new_password = info.data.get("new_password")
        if new_password is not None and new_password != confirmation:
            raise ValueError("Password confirmation does not match")
        return confirmation
