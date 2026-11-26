from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core import models as _models  # noqa: F401
from app.core.config import get_settings
from app.core.database import close_db, init_db
from app.features.auth.routers import router as auth_router
from app.features.health.routers import router as health_router
from app.features.stories.routers import router as stories_router
from app.features.tests.routers import router as tests_router
from app.features.users.routers import router as users_router


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Manage application startup and shutdown lifecycle."""
    settings = get_settings()
    if settings.auto_create_tables:
        await init_db()
    yield
    await close_db()


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()
    prefix = settings.api_v1_prefix

    application = FastAPI(
        title=settings.app_name,
        debug=settings.debug,
        lifespan=lifespan,
    )

    # --- Health (no prefix) ---
    application.include_router(health_router)

    # --- Versioned feature routers ---
    for feature_router in (
        auth_router,
        users_router,
        stories_router,
        tests_router,
    ):
        application.include_router(feature_router, prefix=prefix)

    return application


app = create_app()
