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
        parts = data.split(":")           # ["answer", session_id, option]
        session_id = int(parts[1])
        option = parts[2]
        from app.bot.handlers.quiz_handler import handle_answer
        await handle_answer(query, session_id, option)

    elif data.startswith("next:"):
        session_id = int(data.split(":")[1])
        from app.bot.handlers.quiz_handler import send_next_question
        await send_next_question(query, session_id)

    elif data.startswith("results:"):
        session_id = int(data.split(":")[1])
        from app.bot.handlers.quiz_handler import show_results
        await show_results(query, session_id)

    elif data.startswith("review:"):
        parts = data.split(":")          # ["review", session_id, item_index]
        session_id = int(parts[1])
        item_index = int(parts[2])
        from app.bot.handlers.exam_handler import show_review
        await show_review(query, session_id, item_index)

    elif data.startswith("verify_q:"):
        parts = data.split(":")          # ["verify_q", question_id, offset?]
        offset = int(parts[2]) if len(parts) > 2 else 0
        from app.bot.handlers.admin_handler import approve_question
        await approve_question(query, int(parts[1]), offset)

    elif data.startswith("reject_q:"):
        parts = data.split(":")          # ["reject_q", question_id, offset?]
        offset = int(parts[2]) if len(parts) > 2 else 0
        from app.bot.handlers.admin_handler import reject_question
        await reject_question(query, int(parts[1]), offset)

    elif data.startswith("queue:"):
        from app.bot.handlers.admin_handler import show_queue_callback
        await show_queue_callback(query, int(data.split(":")[1]))

    elif data.startswith("explain:"):
        parts = data.split(":")           # ["explain", session_id, question_id, (review_index?)]
        session_id = int(parts[1])
        question_id = int(parts[2])
        review_index = int(parts[3]) if len(parts) > 3 else None
        from app.bot.handlers.explanation_handler import handle_explanation
        await handle_explanation(query, session_id, question_id, review_index=review_index)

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
        from app.bot.handlers.progress_handler import show_progress_callback
        await show_progress_callback(query)

    elif action == "help":
        await query.edit_message_text(
            text=HELP_TEXT,
            parse_mode=ParseMode.MARKDOWN_V2,
            reply_markup=back_to_menu_keyboard(),
        )


async def _handle_subject_selected(query, mode: str, subject: str) -> None:
    """Show difficulty selection after subject is chosen."""
    safe_subject = subject.replace("-", "\\-").replace(".", "\\.")

    if mode == "exam":
        from app.bot.keyboards.main_menu import exam_difficulty_keyboard
        keyboard = exam_difficulty_keyboard(subject)
    else:
        keyboard = difficulty_keyboard(subject=subject, mode=mode)

    await query.edit_message_text(
        text=SELECT_DIFFICULTY.format(subject=safe_subject),
        parse_mode=ParseMode.MARKDOWN_V2,
        reply_markup=keyboard,
    )


async def _handle_difficulty_selected(
    query, context: ContextTypes.DEFAULT_TYPE,
    mode: str, subject: str, difficulty: str
) -> None:
    """Difficulty selected → start the quiz or exam session."""
    if mode == "exam":
        from app.bot.handlers.exam_handler import start_exam
        await start_exam(query, subject=subject, difficulty=difficulty)
    else:
        from app.bot.handlers.quiz_handler import start_quiz
        await start_quiz(query, subject=subject, difficulty=difficulty, mode=mode)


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
