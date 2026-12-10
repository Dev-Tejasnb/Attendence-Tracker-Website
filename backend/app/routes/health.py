from fastapi import APIRouter
from app.database import ping_database

router = APIRouter(tags=["health"])


@router.get("/health")
async def health_check() -> dict[str, str]:
    """Return service and database health status."""
    db_status = await ping_database()
    return {
        "status": "ok",
        "database": db_status,
    }
