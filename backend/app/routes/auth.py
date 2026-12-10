from fastapi import APIRouter, Depends, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.database import get_database
from app.models.user import AuthResponse, UserLogin, UserOut, UserRegister
from app.services.auth_service import authenticate_user, get_current_user, register_user

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def register(
    payload: UserRegister,
    db: AsyncIOMotorDatabase = Depends(get_database),
) -> AuthResponse:
    """Create a new user account and return an access token."""
    return await register_user(db, payload)


@router.post("/login", response_model=AuthResponse)
async def login(
    payload: UserLogin,
    db: AsyncIOMotorDatabase = Depends(get_database),
) -> AuthResponse:
    """Authenticate an existing user and return an access token."""
    return await authenticate_user(db, payload)


@router.get("/me", response_model=UserOut)
async def read_current_user(current_user: UserOut = Depends(get_current_user)) -> UserOut:
    """Return the authenticated user's profile and preferences."""
    return current_user
