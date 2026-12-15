"""
Progress handler — shows a student's learning statistics via /progress or the menu button.
"""

from telegram import Update
from telegram.ext import ContextTypes
from telegram.constants import ParseMode

from app.database.connection import get_db_session
from app.repositories.user_repository import UserRepository
from app.repositories.progress_repository import ProgressRepository
from app.bot.keyboards.main_menu import back_to_menu_keyboard, main_menu_keyboard
from app.bot.messages.templates import (
    NO_PROGRESS,
    PROGRESS_HEADER,
    PROGRESS_OVERALL,
    PROGRESS_SUBJECT_ROW,
)
from app.core.logging import get_logger

logger = get_logger(__name__)


def _esc(text: str) -> str:
    special = r"\_*[]()~`>#+-=|{}.!"
    return "".join(f"\\{c}" if c in special else c for c in str(text))


async def progress_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/progress command handler."""
    tg_user = update.effective_user
    if tg_user is None:
        return

    text, keyboard = await _build_progress(tg_user.id)
    await update.message.reply_text(
        text=text,
        parse_mode=ParseMode.MARKDOWN_V2,
        reply_markup=keyboard,
    )


async def show_progress_callback(query) -> None:
    """Called from menu callback handler when user taps 📊 My Progress."""
    user_id_tg = query.from_user.id if query.from_user else None
    text, keyboard = await _build_progress(user_id_tg)
    await query.edit_message_text(
        text=text,
        parse_mode=ParseMode.MARKDOWN_V2,
        reply_markup=keyboard,
    )


async def _build_progress(telegram_id: int):
    """Build the progress message and keyboard for a given Telegram user ID."""
    async with get_db_session() as session:
        user = await UserRepository(session).get_by_telegram_id(telegram_id)
        if user is None:
            return NO_PROGRESS, back_to_menu_keyboard()

        progress_records = await ProgressRepository(session).get_all_for_user(user.id)

    if not progress_records:
        return NO_PROGRESS, back_to_menu_keyboard()

    # Overall totals
    total_sessions = sum(p.total_sessions for p in progress_records)
    total_attempted = sum(p.total_attempted for p in progress_records)
    total_correct = sum(p.total_correct for p in progress_records)
    overall_accuracy = round(
        (total_correct / total_attempted * 100) if total_attempted > 0 else 0, 1
    )

    text = PROGRESS_HEADER
    text += PROGRESS_OVERALL.format(
        total_sessions=total_sessions,
        total_attempted=total_attempted,
        total_correct=total_correct,
        accuracy=_esc(f"{overall_accuracy}"),
    )
    text += "📚 *By Subject:*\n"

    for p in progress_records:
        subject_name = p.subject.name if p.subject else "Unknown"
        text += PROGRESS_SUBJECT_ROW.format(
            subject=_esc(subject_name),
            correct=p.total_correct,
            attempted=p.total_attempted,
            accuracy=_esc(f"{p.accuracy_pct}"),
        )

    return text, back_to_menu_keyboard()
