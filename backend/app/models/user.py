from datetime import datetime
from pydantic import BaseModel, EmailStr, Field


class UserRegister(BaseModel):
    """Request schema for admin-gated user registration."""

    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    admin_register_password: str = Field(min_length=1, max_length=128)
    target_percentage: float = Field(default=75.0, gt=0.0, le=100.0)
    timezone: str = Field(default="UTC", min_length=1, max_length=64)


class UserLogin(BaseModel):
    """Request schema for user login."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserOut(BaseModel):
    """Public user representation returned by API endpoints."""

    id: str
    email: EmailStr
    target_percentage: float
    timezone: str
    created_at: datetime


class AuthResponse(BaseModel):
    """Authentication response containing JWT bearer token and user info."""

    access_token: str
    token_type: str = "bearer"
    user: UserOut
