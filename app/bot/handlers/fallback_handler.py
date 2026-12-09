"""
Fallback handlers for unrecognised input.

These catch everything that no other handler matched:
- Unknown commands like /abc
- Free text messages when no quiz is active

Always guide the user back to the main menu rather than leaving them stuck.
"""

from telegram import Update
from telegram.ext import ContextTypes
from telegram.constants import ParseMode

from app.bot.keyboards.main_menu import main_menu_keyboard
from app.core.logging import get_logger

logger = get_logger(__name__)

_UNKNOWN_COMMAND_TEXT = (
    "🤔 I don't recognise that command\\.\n\n"
    "Use /start to see the main menu or /help for instructions\\."
)

_UNHANDLED_MESSAGE_TEXT = (
    "👋 Please use the buttons below to navigate\\.\n\n"
    "Use /start to return to the main menu\\."
)


async def unknown_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Catch unrecognised slash commands."""
    logger.debug(
        "unknown_command",
        text=update.message.text if update.message else None,
        user_id=update.effective_user.id if update.effective_user else None,
    )
    await update.message.reply_text(
        text=_UNKNOWN_COMMAND_TEXT,
        parse_mode=ParseMode.MARKDOWN_V2,
        reply_markup=main_menu_keyboard(),
    )


async def unhandled_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Catch free-text messages.

    In Phase 3 this will check if the user has an active quiz session
    and process their text input as an answer. For now, redirect to menu.
    """
    logger.debug(
        "unhandled_message",
        user_id=update.effective_user.id if update.effective_user else None,
    )
    await update.message.reply_text(
        text=_UNHANDLED_MESSAGE_TEXT,
        parse_mode=ParseMode.MARKDOWN_V2,
        reply_markup=main_menu_keyboard(),
    )
