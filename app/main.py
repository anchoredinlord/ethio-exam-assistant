"""
FastAPI application entry point.

This file:
1. Creates the FastAPI app.
2. Registers all API routers.
3. Handles startup and shutdown lifecycle events.
4. Sets up structured logging.

We use the lifespan context manager (the modern FastAPI approach) rather
than the deprecated @app.on_event decorators.
"""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.logging import get_logger, setup_logging
from app.api.health import router as health_router

# Initialise logging before anything else
setup_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Application lifecycle manager.

    Code before 'yield' runs at startup.
    Code after 'yield' runs at shutdown.
    """
    # ── Startup ──────────────────────────────────────────────
    logger.info(
        "application_starting",
        app=settings.app_name,
        environment=settings.app_env,
        debug=settings.debug,
    )

    # Verify database connectivity at startup
    from app.database.connection import check_database_connection
    db_ok = await check_database_connection()
    if not db_ok:
        logger.warning("database_not_reachable_at_startup")
    else:
        logger.info("database_connected")

    logger.info("application_ready", port=settings.api_port)

    yield  # Application is now running and serving requests

    # ── Shutdown ─────────────────────────────────────────────
    logger.info("application_shutting_down")

    # Dispose of the database connection pool cleanly
    from app.database.connection import engine
    await engine.dispose()
    logger.info("database_pool_closed")


def create_app() -> FastAPI:
    """
    Create and configure the FastAPI application.

    Using a factory function (instead of a module-level app) makes it
    easier to create test instances with different configurations.
    """
    app = FastAPI(
        title=settings.app_name,
        description=(
            "AI-powered Ethiopian university entrance examination "
            "preparation platform via Telegram."
        ),
        version="1.0.0",
        docs_url="/docs" if settings.is_development else None,  # Hide in production
        redoc_url="/redoc" if settings.is_development else None,
        lifespan=lifespan,
    )

    # CORS — only needed if we add a web frontend later
    # For now, allows all origins (fine for a Telegram bot backend)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )

    # ── Register routers ──────────────────────────────────────
    app.include_router(health_router)

    # Telegram webhook router will be added in Phase 2
    # app.include_router(webhook_router)

    return app


# The app instance that uvicorn imports
app = create_app()
