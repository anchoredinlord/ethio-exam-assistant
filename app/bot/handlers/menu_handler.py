"""
Central callback query dispatcher.

Every inline keyboard button press arrives here as a CallbackQuery.
The callback_data string tells us what to do:

  "main_menu"               → show main menu
  "menu:practice"           → show subject selection (practice mode)
  "menu:exam"               → show subject selection (exam mode)
  "menu:progress"           → show progress
  "menu:help"               → show help
  "subject:practice:Biology"→ show difficulty selection
  "difficulty:practice:Biology:medium" → start quiz (Phase 3)
  "answer:SESSION_ID:A"     → process answer (Phase 3)
  "explain:SESSION_ID:Q_ID" → request AI explanation (Phase 4)
  "next:SESSION_ID"         → next question (Phase 3)

We always call query.answer() first (removes the loading spinner on the button),
then edit the existing message rather than sending a new one.
"""

from telegram import Update
from telegram.ext import ContextTypes
from telegram.constants import ParseMode

from app.bot.messages.templates import (
    MAIN_MENU,
    SELECT_SUBJECT,
    SELECT_DIFFICULTY,
    HELP_TEXT,
    ERROR_GENERIC,
)
from app.bot.keyboards.main_menu import (
    main_menu_keyboard,
    subject_keyboard,
    difficulty_keyboard,
    back_to_menu_keyboard,
)
from app.core.logging import get_logger

logger = get_logger(__name__)


async def handle_callback_query(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Route all callback queries by their data prefix."""
    query = update.callback_query
    if query is None:
        return

    # Always acknowledge the callback to remove Telegram's loading spinner
    await query.answer()

    data: str = query.data or ""
    user_id = update.effective_user.id if update.effective_user else None

    logger.debug("callback_query", user_id=user_id, data=data)

    # ── Routing ────────────────────────────────────────────────────────────────
    if data == "main_menu":
        await _show_main_menu(query)

    elif data.startswith("menu:"):
        action = data.split(":")[1]
        await _handle_menu_action(query, action)

    elif data.startswith("subject:"):
        parts = data.split(":")           # ["subject", mode, subject_name]
        mode = parts[1]
        subject = parts[2]
        await _handle_subject_selected(query, mode, subject)

    elif data.startswith("difficulty:"):
        parts = data.split(":")           # ["difficulty", mode, subject, level]
        mode, subject, difficulty = parts[1], parts[2], parts[3]
        await _handle_difficulty_selected(query, context, mode, subject, difficulty)

    elif data.startswith("answer:"):
        # Phase 3 — quiz engine (not yet implemented)
        await query.edit_message_text(
            "⚙️ Quiz engine coming in Phase 3\\. Stay tuned\\!",
            parse_mode=ParseMode.MARKDOWN_V2,
            reply_markup=back_to_menu_keyboard(),
        )

    elif data.startswith("explain:"):
        # Phase 4 — AI explanations (not yet implemented)
        await query.edit_message_text(
            "🤖 AI explanations coming in Phase 4\\. Stay tuned\\!",
            parse_mode=ParseMode.MARKDOWN_V2,
            reply_markup=back_to_menu_keyboard(),
        )

    elif data.startswith("next:"):
        # Phase 3 — next question (not yet implemented)
        await query.edit_message_text(
            "⚙️ Quiz engine coming in Phase 3\\. Stay tuned\\!",
            parse_mode=ParseMode.MARKDOWN_V2,
            reply_markup=back_to_menu_keyboard(),
        )

    else:
        logger.warning("unknown_callback_data", data=data, user_id=user_id)
        await query.edit_message_text(
            ERROR_GENERIC,
            parse_mode=ParseMode.MARKDOWN_V2,
            reply_markup=back_to_menu_keyboard(),
        )


# ── Individual action handlers ─────────────────────────────────────────────────

async def _show_main_menu(query) -> None:
    await query.edit_message_text(
        text=MAIN_MENU,
        parse_mode=ParseMode.MARKDOWN_V2,
        reply_markup=main_menu_keyboard(),
    )


async def _handle_menu_action(query, action: str) -> None:
    if action == "practice":
        await query.edit_message_text(
            text=SELECT_SUBJECT,
            parse_mode=ParseMode.MARKDOWN_V2,
            reply_markup=subject_keyboard(mode="practice"),
        )

    elif action == "exam":
        from app.bot.messages.templates import EXAM_INTRO
        await query.edit_message_text(
            text=EXAM_INTRO,
            parse_mode=ParseMode.MARKDOWN_V2,
            reply_markup=subject_keyboard(mode="exam"),
        )

    elif action == "progress":
        await _show_progress(query)

    elif action == "help":
        await query.edit_message_text(
            text=HELP_TEXT,
            parse_mode=ParseMode.MARKDOWN_V2,
            reply_markup=back_to_menu_keyboard(),
        )


async def _handle_subject_selected(query, mode: str, subject: str) -> None:
    """Show difficulty selection after subject is chosen."""
    # Escape subject name for MarkdownV2
    safe_subject = subject.replace("-", "\\-").replace(".", "\\.")

    await query.edit_message_text(
        text=SELECT_DIFFICULTY.format(subject=safe_subject),
        parse_mode=ParseMode.MARKDOWN_V2,
        reply_markup=difficulty_keyboard(subject=subject, mode=mode),
    )


async def _handle_difficulty_selected(
    query, context: ContextTypes.DEFAULT_TYPE,
    mode: str, subject: str, difficulty: str
) -> None:
    """
    Difficulty selected → start a quiz or exam session.
    Quiz engine will be wired in Phase 3.
    For now, confirm the selection.
    """
    diff_display = {"easy": "🟢 Easy", "medium": "🟡 Medium", "hard": "🔴 Hard"}.get(difficulty, difficulty)
    safe_subject = subject.replace("-", "\\-")
    safe_diff = diff_display.replace("-", "\\-")

    await query.edit_message_text(
        text=(
            f"✅ Selected: *{safe_subject}* \\| *{safe_diff}*\n\n"
            "⚙️ Quiz engine is being built in Phase 3\\. "
            "Come back soon\\!"
        ),
        parse_mode=ParseMode.MARKDOWN_V2,
        reply_markup=back_to_menu_keyboard(),
    )


async def _show_progress(query) -> None:
    """
    Show the user's learning progress.
    Full implementation in Phase 5. Shows a placeholder for now.
    """
    from app.database.connection import get_db_session
    from app.repositories.user_repository import UserRepository

    user_tg_id = query.from_user.id if query.from_user else None

    async with get_db_session() as session:
        repo = UserRepository(session)
        user = await repo.get_by_telegram_id(user_tg_id)

    if user is None:
        await query.edit_message_text(
            ERROR_GENERIC,
            parse_mode=ParseMode.MARKDOWN_V2,
            reply_markup=back_to_menu_keyboard(),
        )
        return

    from app.bot.messages.templates import NO_PROGRESS
    await query.edit_message_text(
        text=NO_PROGRESS,
        parse_mode=ParseMode.MARKDOWN_V2,
        reply_markup=back_to_menu_keyboard(),
    )
