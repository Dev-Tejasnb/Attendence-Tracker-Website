from datetime import datetime, timedelta, timezone
import secrets
from typing import Any
from bson import ObjectId
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt
from motor.motor_asyncio import AsyncIOMotorDatabase
from pwdlib import PasswordHash
from pymongo.errors import DuplicateKeyError

from app.config import get_settings
from app.database import get_database
from app.models.user import AuthResponse, UserLogin, UserOut, UserRegister

password_hash = PasswordHash.recommended()
bearer_scheme = HTTPBearer(auto_error=False)


def _require_jwt_secret() -> str:
    """Return configured JWT secret or raise if missing."""
    secret = get_settings().jwt_secret
    if not secret:
        raise RuntimeError("JWT_SECRET is not configured.")
    return secret


def hash_password(password: str) -> str:
    """Hash a plaintext password using Argon2."""
    return password_hash.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a stored hash."""
    return password_hash.verify(plain_password, hashed_password)


def create_access_token(user_id: str) -> str:
    """Create a signed JWT access token for the given user_id."""
    settings = get_settings()
    secret = _require_jwt_secret()
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "iat": now,
        "exp": now + timedelta(minutes=settings.jwt_expire_minutes),
    }
    return jwt.encode(payload, secret, algorithm=settings.jwt_algorithm)


def _serialize_user(doc: dict[str, Any]) -> UserOut:
    """Convert a MongoDB user document into a UserOut schema."""
    return UserOut(
        id=str(doc["_id"]),
        email=doc["email"],
        target_percentage=doc.get("target_percentage", 75.0),
        timezone=doc.get("timezone", "UTC"),
        created_at=doc["created_at"],
    )


async def register_user(db: AsyncIOMotorDatabase, payload: UserRegister) -> AuthResponse:
    """Register a new user after verifying the admin registration password."""
    expected_admin_pw = get_settings().admin_register_password
    if not expected_admin_pw or not secrets.compare_digest(
        payload.admin_register_password, expected_admin_pw
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid admin registration password.",
        )

    normalized_email = payload.email.strip().lower()
    now = datetime.now(timezone.utc)
    user_doc = {
        "email": normalized_email,
        "password_hash": hash_password(payload.password),
        "target_percentage": payload.target_percentage,
        "timezone": payload.timezone.strip(),
        "created_at": now,
    }

    try:
        result = await db["users"].insert_one(user_doc)
    except DuplicateKeyError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        ) from exc

    user_doc["_id"] = result.inserted_id
    user_out = _serialize_user(user_doc)
    token = create_access_token(user_out.id)
    return AuthResponse(access_token=token, user=user_out)


async def authenticate_user(db: AsyncIOMotorDatabase, payload: UserLogin) -> AuthResponse:
    """Verify user credentials and return a signed bearer token."""
    normalized_email = payload.email.strip().lower()
    user_doc = await db["users"].find_one({"email": normalized_email})
    if not user_doc or not verify_password(payload.password, user_doc["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_out = _serialize_user(user_doc)
    token = create_access_token(user_out.id)
    return AuthResponse(access_token=token, user=user_out)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncIOMotorDatabase = Depends(get_database),
) -> UserOut:
    """Validate the Bearer JWT and return the authenticated user."""
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise unauthorized

    settings = get_settings()
    try:
        secret = _require_jwt_secret()
        payload = jwt.decode(
            credentials.credentials,
            secret,
            algorithms=[settings.jwt_algorithm],
        )
        user_id = payload.get("sub")
        if not user_id or not ObjectId.is_valid(user_id):
            raise unauthorized
    except jwt.PyJWTError as exc:
        raise unauthorized from exc

    user_doc = await db["users"].find_one({"_id": ObjectId(user_id)})
    if not user_doc:
        raise unauthorized

    return _serialize_user(user_doc)
