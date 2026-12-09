"""
FastAPI application entry point.

Startup sequence:
1. Logging is configured.
2. FastAPI app is created.
3. On lifespan start:
   a. Database connectivity is verified.
   b. The Telegram bot Application is created and stored on app.state.
   c. The bot Application is initialised (connects to Telegram API).
   d. The webhook URL is registered with Telegram.
4. On lifespan shutdown:
   d. The bot Application is shut down cleanly.
   e. The database connection pool is disposed.
"""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.logging import get_logger, setup_logging
from app.api.health import router as health_router
from app.api.telegram_webhook import router as webhook_router

setup_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifecycle: startup → serve → shutdown."""

    # ── Startup ──────────────────────────────────────────────────────────────
    logger.info("application_starting", env=settings.app_env)

    # 1. Verify database
    from app.database.connection import check_database_connection
    if await check_database_connection():
        logger.info("database_connected")
    else:
        logger.warning("database_unreachable_at_startup")

    # 2. Create and initialise the Telegram bot application
    if settings.telegram_bot_token and settings.telegram_bot_token != "YOUR_TELEGRAM_BOT_TOKEN_HERE":
        try:
            from app.bot.application import create_bot_application
            bot_app = create_bot_application()

            # Initialize the Application (sets up the bot client)
            await bot_app.initialize()
            app.state.bot_app = bot_app

            # 3. Register webhook URL with Telegram
            if settings.webhook_base_url and "your-ngrok" not in settings.webhook_base_url:
                await bot_app.bot.set_webhook(
                    url=settings.webhook_url,
                    secret_token=settings.webhook_secret,
                    allowed_updates=["message", "callback_query"],
                    drop_pending_updates=True,
                )
                logger.info("webhook_registered", url=settings.webhook_url)
            else:
                logger.warning(
                    "webhook_not_registered",
                    reason="WEBHOOK_BASE_URL not configured — set it to your ngrok/server URL",
                )

            await bot_app.start()
            logger.info("telegram_bot_started")

        except Exception as exc:
            logger.error("telegram_bot_startup_failed", error=str(exc))
            app.state.bot_app = None
    else:
        logger.warning("telegram_bot_token_not_set")
        app.state.bot_app = None

    logger.info("application_ready")

    yield  # ── Serving ──────────────────────────────────────────────────────

    # ── Shutdown ─────────────────────────────────────────────────────────────
    logger.info("application_shutting_down")

    if getattr(app.state, "bot_app", None):
        await app.state.bot_app.stop()
        await app.state.bot_app.shutdown()
        logger.info("telegram_bot_stopped")

    from app.database.connection import engine
    await engine.dispose()
    logger.info("database_pool_closed")


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        description=(
            "AI-powered Ethiopian university entrance examination "
            "preparation platform via Telegram."
        ),
        version="1.0.0",
        docs_url="/docs" if settings.is_development else None,
        redoc_url="/redoc" if settings.is_development else None,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )

    # ── Routers ───────────────────────────────────────────────────────────────
    app.include_router(health_router)
    app.include_router(webhook_router)

    return app


app = create_app()
