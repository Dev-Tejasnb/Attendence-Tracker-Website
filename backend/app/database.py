import logging
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import ASCENDING
from app.config import get_settings

logger = logging.getLogger(__name__)

_client: AsyncIOMotorClient | None = None


async def connect_to_mongo() -> None:
    """Initialize the Motor MongoDB client on application startup."""
    global _client
    settings = get_settings()
    _client = AsyncIOMotorClient(
        settings.mongodb_uri,
        serverSelectionTimeoutMS=5000,
    )
    logger.info("MongoDB client initialized.")


async def ensure_indexes(db: AsyncIOMotorDatabase | None = None) -> None:
    """Create required unique and compound indexes if MongoDB is reachable."""
    target_db = db or get_database()
    try:
        await target_db["users"].create_index([("email", ASCENDING)], unique=True)
        await target_db["subjects"].create_index([("user_id", ASCENDING), ("name", ASCENDING)])
        await target_db["subjects"].create_index([("user_id", ASCENDING), ("code", ASCENDING)])
        await target_db["attendance_logs"].create_index(
            [("user_id", ASCENDING), ("subject_id", ASCENDING)]
        )
        await target_db["attendance_logs"].create_index(
            [("user_id", ASCENDING), ("date", ASCENDING)]
        )
        await target_db["grace_attendance"].create_index(
            [("user_id", ASCENDING), ("subject_id", ASCENDING)]
        )
        await target_db["grace_attendance"].create_index(
            [("user_id", ASCENDING), ("date", ASCENDING)]
        )
        logger.info("MongoDB indexes ensured.")
    except Exception as exc:
        logger.warning("Could not ensure MongoDB indexes on startup: %s", exc)


async def close_mongo_connection() -> None:
    """Close the Motor MongoDB client on application shutdown."""
    global _client
    if _client is not None:
        _client.close()
        _client = None
        logger.info("MongoDB client closed.")


def get_database() -> AsyncIOMotorDatabase:
    """Return the configured MongoDB database instance."""
    if _client is None:
        raise RuntimeError("MongoDB client is not initialized.")
    settings = get_settings()
    return _client[settings.mongodb_db_name]


async def ping_database() -> str:
    """Ping MongoDB and return connection status ('connected' or 'disconnected')."""
    if _client is None:
        return "disconnected"
    try:
        await _client.admin.command("ping")
        return "connected"
    except Exception as exc:
        logger.warning("MongoDB ping failed: %s", exc)
        return "disconnected"
