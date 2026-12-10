from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import get_settings
from app.database import close_mongo_connection, connect_to_mongo, ensure_indexes
from app.routes import attendance, auth, grace, health, subjects


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Manage startup and shutdown lifecycle events."""
    await connect_to_mongo()
    await ensure_indexes()
    yield
    await close_mongo_connection()


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()

    application = FastAPI(
        title="Personal Attendance Tracker API",
        version="0.2.0",
        lifespan=lifespan,
    )

    cors_origins = settings.cors_origins_list
    application.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_credentials="*" not in cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(health.router)
    application.include_router(auth.router)
    application.include_router(subjects.router)
    application.include_router(attendance.router)
    application.include_router(attendance.logs_alias_router)
    application.include_router(grace.router)
    return application


app = create_app()
