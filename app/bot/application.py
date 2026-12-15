"""
Telegram bot Application singleton.

python-telegram-bot uses an Application object that holds the bot client,
the dispatcher (which routes updates to handlers), and the job queue.

We create ONE Application at startup and reuse it for every incoming webhook
request. Creating a new Application per request would be wasteful and incorrect
(it would lose handler registrations).

The Application is initialised in create_bot_application() and stored on the
FastAPI app's state so it's accessible from the webhook endpoint:
    request.app.state.bot_app
"""

from telegram.ext import Application, ApplicationBuilder

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


def create_bot_application() -> Application:
    """
    Build and configure the python-telegram-bot Application.

    We use ApplicationBuilder for clean configuration.
    concurrent_updates=False means updates are processed one at a time
    per user (safe default — prevents race conditions in session state).
    """
    if not settings.telegram_bot_token:
        raise ValueError(
            "TELEGRAM_BOT_TOKEN is not set in .env. "
            "Get one from @BotFather on Telegram."
        )

    app = (
        ApplicationBuilder()
        .token(settings.telegram_bot_token)
        .concurrent_updates(False)
        .connect_timeout(30)
        .read_timeout(30)
        .write_timeout(30)
        .pool_timeout(30)
        .build()
    )

    # Register all handlers
    _register_handlers(app)

    logger.info("telegram_bot_application_created")
    return app


def _register_handlers(app: Application) -> None:
    """
    Register all command and callback query handlers.

    Import here (not at module top) to avoid circular imports —
    handlers import keyboards and templates, which don't import this file.
    """
    from telegram.ext import CommandHandler, CallbackQueryHandler, MessageHandler, filters

    from app.bot.handlers.start_handler import start_command, help_command
    from app.bot.handlers.menu_handler import handle_callback_query
    from app.bot.handlers.fallback_handler import unknown_command, unhandled_message
    from app.bot.handlers.progress_handler import progress_command
    from app.bot.handlers.admin_handler import (
        genquestions_command,
        reviewqueue_command,
        verify_command,
        reject_command,
        stats_command,
    )

    # Commands
    app.add_handler(CommandHandler("start",        start_command))
    app.add_handler(CommandHandler("help",         help_command))
    app.add_handler(CommandHandler("progress",     progress_command))
    app.add_handler(CommandHandler("genquestions", genquestions_command))
    app.add_handler(CommandHandler("reviewqueue",  reviewqueue_command))
    app.add_handler(CommandHandler("verify",       verify_command))
    app.add_handler(CommandHandler("reject",       reject_command))
    app.add_handler(CommandHandler("stats",        stats_command))

    # All inline keyboard button presses come through one dispatcher
    # which routes by callback_data prefix
    app.add_handler(CallbackQueryHandler(handle_callback_query))

    # Fallbacks for unrecognised input
    app.add_handler(MessageHandler(filters.COMMAND, unknown_command))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, unhandled_message))

    logger.info("telegram_handlers_registered")
