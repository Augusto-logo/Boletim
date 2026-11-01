from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=150)
    password: str = Field(min_length=1, max_length=256)


class PasswordChangeRequest(BaseModel):
    new_password: str = Field(min_length=4, max_length=256)


class ProfileUpdateRequest(BaseModel):
    display_name: str = Field(min_length=1, max_length=200)
    whatsapp_number: str = Field(default="", max_length=16)


class UserResponse(BaseModel):
    id: int
    username: str
    display_name: str
    role: str
    must_change_password: bool
    is_active: bool


class ProfessorResponse(BaseModel):
    id: int
    username: str
    display_name: str
    whatsapp_number: str
    is_active: bool


class ProfessorCreateRequest(BaseModel):
    username: str = Field(min_length=1, max_length=150)
    display_name: str = Field(min_length=1, max_length=200)
    whatsapp_number: str = Field(min_length=10, max_length=11, pattern=r"^[0-9]{10,11}$")
    password: str = Field(min_length=4, max_length=256)


class ProfessorUpdateRequest(BaseModel):
    username: str = Field(min_length=1, max_length=150)
    display_name: str = Field(min_length=1, max_length=200)
    whatsapp_number: str = Field(min_length=10, max_length=11, pattern=r"^[0-9]{10,11}$")
    is_active: bool


class ProfessorPasswordResetRequest(BaseModel):
    password: str = Field(min_length=4, max_length=256)
