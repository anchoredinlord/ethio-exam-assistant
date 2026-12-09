"""
/start and /help command handlers.

Flow for /start:
1. Extract Telegram user info from the Update.
2. Call UserService.register_or_login() — creates or retrieves the DB record.
3. Send a personalised welcome message with the main menu keyboard.

Why we pass a database session to the service:
  Handlers run inside a request context where FastAPI's get_db() is not
  directly available (we're in python-telegram-bot, not FastAPI).
  We use get_db_session() context manager from database.connection instead.
"""

from telegram import Update
from telegram.ext import ContextTypes
from telegram.constants import ParseMode

from app.bot.messages.templates import WELCOME_NEW, WELCOME_BACK, HELP_TEXT
from app.bot.keyboards.main_menu import main_menu_keyboard, back_to_menu_keyboard
from app.database.connection import get_db_session
from app.services.user_service import UserService
from app.core.logging import get_logger

logger = get_logger(__name__)


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handle the /start command.
    Registers new users and welcomes returning ones.
    """
    tg_user = update.effective_user
    if tg_user is None:
        return

    logger.info("start_command", telegram_id=tg_user.id, username=tg_user.username)

    async with get_db_session() as session:
        service = UserService(session)
        user, is_new = await service.register_or_login(
            telegram_id=tg_user.id,
            username=tg_user.username,
            first_name=tg_user.first_name,
            last_name=tg_user.last_name,
        )

    # Escape the display name for MarkdownV2
    name = _escape_md(user.display_name)

    if is_new:
        text = WELCOME_NEW.format(name=name)
    else:
        text = WELCOME_BACK.format(name=name)

    await update.message.reply_text(
        text=text,
        parse_mode=ParseMode.MARKDOWN_V2,
        reply_markup=main_menu_keyboard(),
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle the /help command."""
    logger.info("help_command", telegram_id=update.effective_user.id if update.effective_user else None)

    await update.message.reply_text(
        text=HELP_TEXT,
        parse_mode=ParseMode.MARKDOWN_V2,
        reply_markup=back_to_menu_keyboard(),
    )


def _escape_md(text: str) -> str:
    """
    Escape special characters for Telegram MarkdownV2.
    Required for any dynamic user-provided content.
    Characters that must be escaped: _ * [ ] ( ) ~ ` > # + - = | { } . !
    """
    special = r"\_*[]()~`>#+-=|{}.!"
    return "".join(f"\\{c}" if c in special else c for c in text)
