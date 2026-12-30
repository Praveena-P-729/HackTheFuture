"""REST API endpoints for email/password auth, role selection, and Google Sign-In."""

from typing import Optional

from fastapi import APIRouter, Header, HTTPException, status

from app.config import get_settings
from app.schemas.auth import (
    AuthConfigData,
    AuthConfigResponse,
    AuthResponse,
    GoogleAuthPayload,
    LoginPayload,
    RegisterPayload,
    UserResponse,
)
from app.services.auth_service import (
    authenticate_or_create_firebase_user,
    authenticate_or_create_google_user,
    authenticate_user,
    get_user_from_auth_header,
    register_user,
)

router = APIRouter()


@router.get(
    "/config",
    response_model=AuthConfigResponse,
    summary="Return non-secret auth configuration (e.g. whether Google Sign-In is enabled)",
)
def auth_config() -> AuthConfigResponse:
    settings = get_settings()
    client_id = settings.google_client_id.strip()
    firebase_key = settings.firebase_web_api_key.strip()
    return AuthConfigResponse(
        data=AuthConfigData(
            google_enabled=bool(client_id),
            google_client_id=client_id,
            firebase_google_enabled=bool(firebase_key),
        )
    )


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new account with email, password, and role (owner or viewer)",
)
def register(payload: RegisterPayload) -> AuthResponse:
    auth_data = register_user(
        email=payload.email,
        password=payload.password,
        full_name=payload.full_name,
        role=payload.role,
    )
    return AuthResponse(
        message="Account created successfully.",
        data=auth_data,
    )


@router.post(
    "/login",
    response_model=AuthResponse,
    summary="Sign in with email and password",
)
def login(payload: LoginPayload) -> AuthResponse:
    auth_data = authenticate_user(email=payload.email, password=payload.password)
    return AuthResponse(
        message="Signed in successfully.",
        data=auth_data,
    )


@router.post(
    "/google",
    response_model=AuthResponse,
    summary="Sign in or register with a verified Google ID token",
)
def google_sign_in(payload: GoogleAuthPayload) -> AuthResponse:
    auth_data = authenticate_or_create_google_user(
        id_token=payload.id_token,
        role=payload.role,
    )
    return AuthResponse(
        message="Signed in with Google successfully.",
        data=auth_data,
    )


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Return the currently authenticated user profile",
)
def read_me(authorization: Optional[str] = Header(default=None)) -> UserResponse:
    user = get_user_from_auth_header(authorization)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )
    return UserResponse(message="Authenticated user loaded.", data=user)


@router.post(
    "/firebase-google",
    response_model=AuthResponse,
    summary="Sign in or register with a verified Firebase Auth Google ID token",
)
def firebase_google_sign_in(payload: GoogleAuthPayload) -> AuthResponse:
    auth_data = authenticate_or_create_firebase_user(
        id_token=payload.id_token,
        role=payload.role,
    )
    return AuthResponse(
        message="Signed in with Google (Firebase) successfully.",
        data=auth_data,
    )
