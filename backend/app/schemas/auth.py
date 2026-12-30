"""Pydantic schemas for authentication, role selection, and Google Sign-In."""

from typing import Literal

from pydantic import BaseModel, Field, StrictStr, field_validator

UserRole = Literal["owner", "viewer"]


class RegisterPayload(BaseModel):
    """Create a new local account with a chosen workspace role."""

    email: StrictStr = Field(..., min_length=5, max_length=254)
    password: StrictStr = Field(..., min_length=6, max_length=128)
    full_name: StrictStr = Field(..., min_length=2, max_length=120)
    role: UserRole = Field(default="owner")

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        trimmed = value.strip().lower()
        if "@" not in trimmed or "." not in trimmed.split("@")[-1]:
            raise ValueError("Please enter a valid email address.")
        return trimmed

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value: str) -> str:
        trimmed = value.strip()
        if len(trimmed) < 2:
            raise ValueError("Full name must be at least 2 characters.")
        return trimmed


class LoginPayload(BaseModel):
    """Sign in using email and password."""

    email: StrictStr = Field(..., min_length=5, max_length=254)
    password: StrictStr = Field(..., min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class GoogleAuthPayload(BaseModel):
    """Sign in or register using a Google Identity Services ID token."""

    id_token: StrictStr = Field(..., min_length=20)
    role: UserRole = Field(
        default="owner",
        description="Role assigned if creating a new account via Google Sign-In.",
    )


class UserInfo(BaseModel):
    """Safe public representation of an authenticated user (never includes password hash)."""

    id: str
    email: str
    full_name: str
    role: UserRole
    auth_provider: Literal["local", "google"]
    created_at: str


class AuthData(BaseModel):
    """Returned after successful login, registration, or Google Sign-In."""

    access_token: str
    token_type: str = "bearer"
    user: UserInfo


class AuthResponse(BaseModel):
    success: bool = True
    message: str
    data: AuthData


class UserResponse(BaseModel):
    success: bool = True
    message: str
    data: UserInfo


class AuthConfigData(BaseModel):
    google_enabled: bool = False
    google_client_id: str = ""
    firebase_google_enabled: bool = False


class AuthConfigResponse(BaseModel):
    success: bool = True
    data: AuthConfigData
