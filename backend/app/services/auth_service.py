"""Authentication service: scrypt password hashing, HS256 JWT, and Google ID token verification.

Uses Python standard library crypto primitives (hashlib.scrypt, hmac, base64)
and existing httpx dependency — zero new third-party packages required.
"""

import base64
import hashlib
import hmac
import json
import secrets
import time
import uuid
from datetime import datetime, timezone
from typing import Optional

import httpx
from fastapi import HTTPException, status

from app.config import get_settings
from app.db import get_connection
from app.schemas.auth import AuthData, UserInfo


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(text: str) -> bytes:
    padding = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + padding)


def hash_password(password: str) -> str:
    """Hash a password using salted scrypt."""
    salt = secrets.token_hex(16)
    derived = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt.encode("utf-8"),
        n=2**14,
        r=8,
        p=1,
    )
    return f"{salt}${_b64url_encode(derived)}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a password against a stored salted scrypt hash in constant time."""
    if not stored_hash or "$" not in stored_hash:
        return False
    salt, expected_b64 = stored_hash.split("$", 1)
    try:
        derived = hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt.encode("utf-8"),
            n=2**14,
            r=8,
            p=1,
        )
        return hmac.compare_digest(_b64url_encode(derived), expected_b64)
    except Exception:
        return False


def create_access_token(user: UserInfo) -> str:
    """Issue a signed HS256 JWT containing sub, email, role, and expiry."""
    settings = get_settings()
    now = int(time.time())
    exp = now + max(1, int(settings.jwt_expire_hours)) * 3600
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role,
        "auth_provider": user.auth_provider,
        "iat": now,
        "exp": exp,
    }
    header_b64 = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    payload_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    sig = hmac.new(
        settings.jwt_secret.encode("utf-8"),
        signing_input,
        hashlib.sha256,
    ).digest()
    return f"{header_b64}.{payload_b64}.{_b64url_encode(sig)}"


def decode_access_token(token: str) -> dict:
    """Verify signature and expiry of an HS256 JWT."""
    settings = get_settings()
    parts = token.split(".")
    if len(parts) != 3:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
        )
    header_b64, payload_b64, sig_b64 = parts
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    expected_sig = _b64url_encode(
        hmac.new(
            settings.jwt_secret.encode("utf-8"),
            signing_input,
            hashlib.sha256,
        ).digest()
    )
    if not hmac.compare_digest(sig_b64, expected_sig):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token signature.",
        )
    try:
        payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Malformed authentication token.",
        ) from exc

    if int(payload.get("exp", 0)) < int(time.time()):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token has expired. Please sign in again.",
        )
    return payload


def _row_to_user(row) -> UserInfo:
    return UserInfo(
        id=row["id"],
        email=row["email"],
        full_name=row["full_name"],
        role=row["role"],
        auth_provider=row["auth_provider"],
        created_at=row["created_at"],
    )


def get_user_by_id(user_id: str) -> Optional[UserInfo]:
    conn = get_connection()
    try:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return _row_to_user(row) if row else None
    finally:
        conn.close()


def get_user_from_auth_header(authorization: Optional[str]) -> Optional[UserInfo]:
    """Extract and verify bearer token if provided; return None when header is absent."""
    if not authorization:
        return None
    parts = authorization.strip().split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Authorization header format.",
        )
    payload = decode_access_token(parts[1].strip())
    user = get_user_by_id(str(payload.get("sub", "")))
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not found.",
        )
    return user


def register_user(email: str, password: str, full_name: str, role: str) -> AuthData:
    """Register a new local user account with hashed password and selected role."""
    now = _utcnow()
    user_id = str(uuid.uuid4())
    pw_hash = hash_password(password)
    conn = get_connection()
    try:
        existing = conn.execute(
            "SELECT id FROM users WHERE email = ? COLLATE NOCASE", (email,)
        ).fetchone()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists. Please sign in instead.",
            )
        conn.execute(
            """
            INSERT INTO users (
                id, email, full_name, role, auth_provider, google_sub,
                password_hash, created_at, updated_at
            ) VALUES (?, ?, ?, ?, 'local', '', ?, ?, ?)
            """,
            (user_id, email, full_name, role, pw_hash, now, now),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        user = _row_to_user(row)
    finally:
        conn.close()

    return AuthData(access_token=create_access_token(user), user=user)


def authenticate_user(email: str, password: str) -> AuthData:
    """Authenticate an existing local user by email and password."""
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM users WHERE email = ? COLLATE NOCASE", (email,)
        ).fetchone()
    finally:
        conn.close()

    if not row:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if row["auth_provider"] == "google" and not row["password_hash"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This account uses Google Sign-In. Please continue with Google.",
        )
    if not verify_password(password, row["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    user = _row_to_user(row)
    return AuthData(access_token=create_access_token(user), user=user)


def verify_google_id_token(id_token: str) -> dict:
    """Verify a Google Identity Services ID token server-side against Google's tokeninfo."""
    settings = get_settings()
    client_id = settings.google_client_id.strip()
    if not client_id:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Google Sign-In is not configured on the server. "
                "Set GOOGLE_CLIENT_ID in backend/.env and VITE_GOOGLE_CLIENT_ID in frontend/.env."
            ),
        )

    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.get(
                "https://oauth2.googleapis.com/tokeninfo",
                params={"id_token": id_token},
            )
    except httpx.RequestError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to reach Google authentication service.",
        ) from exc

    if resp.status_code != 200:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired Google ID token.",
        )

    info = resp.json()
    if info.get("aud") != client_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google token audience does not match this application.",
        )
    if str(info.get("email_verified", "")).lower() not in ("true", "1"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google account email is not verified.",
        )
    if not info.get("email"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google token did not include an email address.",
        )
    return info


def authenticate_or_create_google_user(id_token: str, role: str) -> AuthData:
    """Verify Google token and sign in or create the corresponding user record."""
    info = verify_google_id_token(id_token)
    email = str(info["email"]).strip().lower()
    sub = str(info.get("sub", ""))
    full_name = str(info.get("name") or email.split("@")[0]).strip()
    now = _utcnow()

    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM users WHERE email = ? COLLATE NOCASE", (email,)
        ).fetchone()
        if row:
            user = _row_to_user(row)
        else:
            user_id = str(uuid.uuid4())
            conn.execute(
                """
                INSERT INTO users (
                    id, email, full_name, role, auth_provider, google_sub,
                    password_hash, created_at, updated_at
                ) VALUES (?, ?, ?, ?, 'google', ?, '', ?, ?)
                """,
                (user_id, email, full_name, role, sub, now, now),
            )
            conn.commit()
            created = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
            user = _row_to_user(created)
    finally:
        conn.close()

    return AuthData(access_token=create_access_token(user), user=user)


def verify_firebase_id_token(id_token: str) -> dict:
    """Verify a Firebase Auth ID token server-side via Google Identity Toolkit."""
    settings = get_settings()
    api_key = settings.firebase_web_api_key.strip()
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Firebase Google Sign-In is not configured on the server. "
                "Set FIREBASE_WEB_API_KEY in backend/.env and the VITE_FIREBASE_* keys in frontend/.env."
            ),
        )

    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(
                f"https://identitytoolkit.googleapis.com/v1/accounts:lookup?key={api_key}",
                json={"idToken": id_token},
            )
    except httpx.RequestError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to reach Firebase authentication service.",
        ) from exc

    if resp.status_code != 200:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired Firebase ID token.",
        )

    users = resp.json().get("users") or []
    if not users:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Firebase token did not resolve to a user account.",
        )

    info = users[0]
    email = str(info.get("email") or "").strip().lower()
    if not email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Firebase account did not include an email address.",
        )
    if not info.get("emailVerified", False):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google account email is not verified.",
        )
    return {
        "email": email,
        "sub": str(info.get("localId") or ""),
        "name": str(info.get("displayName") or email.split("@")[0]).strip(),
    }


def authenticate_or_create_firebase_user(id_token: str, role: str) -> AuthData:
    """Verify a Firebase ID token and sign in or create the corresponding user record."""
    info = verify_firebase_id_token(id_token)
    email = info["email"]
    sub = info["sub"]
    full_name = info["name"]
    now = _utcnow()

    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM users WHERE email = ? COLLATE NOCASE", (email,)
        ).fetchone()
        if row:
            user = _row_to_user(row)
        else:
            user_id = str(uuid.uuid4())
            conn.execute(
                """
                INSERT INTO users (
                    id, email, full_name, role, auth_provider, google_sub,
                    password_hash, created_at, updated_at
                ) VALUES (?, ?, ?, ?, 'google', ?, '', ?, ?)
                """,
                (user_id, email, full_name, role, sub, now, now),
            )
            conn.commit()
            created = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
            user = _row_to_user(created)
    finally:
        conn.close()

    return AuthData(access_token=create_access_token(user), user=user)
