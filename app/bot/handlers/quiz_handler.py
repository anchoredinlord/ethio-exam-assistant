"""
Quiz handler — sends questions, processes answers, shows results.

Called by menu_handler when callback data starts with:
  difficulty:practice:Subject:level  → start_quiz()
  answer:SESSION_ID:OPTION           → handle_answer()
  next:SESSION_ID                    → send_next_question()
"""

from telegram import InlineKeyboardMarkup
from telegram.constants import ParseMode

from app.bot.keyboards.main_menu import (
    answer_keyboard,
    after_correct_keyboard,
    after_incorrect_keyboard,
    after_explanation_keyboard,
    quiz_complete_keyboard,
)
from app.bot.messages.templates import (
    QUESTION_FORMAT,
    QUESTION_HEADER,
    ANSWER_CORRECT,
    ANSWER_INCORRECT,
    QUIZ_COMPLETE,
    ERROR_NO_QUESTIONS,
    quiz_feedback,
)
from app.database.connection import get_db_session
from app.services.quiz_service import QuizService
from app.models.question import Question
from app.models.quiz_session import QuizSession
from app.core.logging import get_logger

logger = get_logger(__name__)


def _esc(text: str) -> str:
    """Escape special characters for Telegram MarkdownV2."""
    special = r"\_*[]()~`>#+-=|{}.!"
    return "".join(f"\\{c}" if c in special else c for c in str(text))


async def start_quiz(query, subject: str, difficulty: str, mode: str = "practice") -> None:
    """
    Called when a student selects difficulty for practice mode.
    Creates the session and sends the first question.
    """
    user_id_tg = query.from_user.id

    try:
        async with get_db_session() as session:
            from app.repositories.user_repository import UserRepository
            user = await UserRepository(session).get_by_telegram_id(user_id_tg)
            if user is None:
                await query.edit_message_text(
                    "Please send /start first\\.",
                    parse_mode=ParseMode.MARKDOWN_V2,
                )
                return

            service = QuizService(session)

            try:
                quiz_session, first_question = await service.start_quiz(
                    user_id=user.id,
                    subject_name=subject,
                    difficulty=difficulty,
                    session_type="practice",
                    question_count=5,
                )
            except ValueError as e:
                if "No verified questions" in str(e):
                    await query.edit_message_text(
                        text=ERROR_NO_QUESTIONS,
                        parse_mode=ParseMode.MARKDOWN_V2,
                        reply_markup=_back_to_subjects(mode),
                    )
                    return
                raise

        await _send_question(query, quiz_session, first_question, edit=True)

    except Exception as exc:
        logger.error("start_quiz_error", error=str(exc), exc_info=True)
        await query.edit_message_text(
            "⚠️ Something went wrong starting the quiz\\. Please try again\\.",
            parse_mode=ParseMode.MARKDOWN_V2,
        )


async def handle_answer(query, session_id: int, selected_option: str) -> None:
    """
    Process a student's answer, record it, and show the result.
    Practice mode: immediate correct/incorrect feedback.
    Exam mode: silent advance, results at the end.
    """
    user_id_tg = query.from_user.id

    try:
        async with get_db_session() as session:
            from app.repositories.user_repository import UserRepository
            user = await UserRepository(session).get_by_telegram_id(user_id_tg)
            if user is None:
                return

            service = QuizService(session)
            quiz_session = await service.quiz_repo.get_session(session_id)

            if quiz_session is None or quiz_session.user_id != user.id:
                await query.answer("Session not found. Please start a new quiz.")
                return

            if quiz_session.status != "active":
                # Session already finished — show results instead of silent toast
                session_type = quiz_session.session_type
                await query.answer("This quiz is already finished.")
                if session_type == "exam":
                    from app.bot.handlers.exam_handler import show_exam_results
                    await show_exam_results(query, session_id)
                else:
                    await show_results(query, session_id)
                return

            # Read session_type before closing the DB session
            session_type = quiz_session.session_type

            result = await service.process_answer(
                session_id=session_id,
                user_id=user.id,
                selected_option=selected_option,
            )

        # ── Exam mode: silent advance ─────────────────────────────────────────
        if session_type == "exam":
            if result.is_last_question:
                from app.bot.handlers.exam_handler import show_exam_results
                await show_exam_results(query, session_id)
            else:
                from app.bot.handlers.exam_handler import handle_exam_next
                await handle_exam_next(query, session_id)
            return

        # ── Practice mode: immediate feedback ────────────────────────────────
        if result.is_correct:
            text = ANSWER_CORRECT.format(
                option=_esc(result.correct_option),
                answer_text=_esc(result.correct_text),
            )
            keyboard = after_correct_keyboard(session_id)
        else:
            text = ANSWER_INCORRECT.format(
                selected=_esc(result.selected_option),
                selected_text=_esc(result.selected_text),
                correct=_esc(result.correct_option),
                correct_text=_esc(result.correct_text),
            )
            keyboard = after_incorrect_keyboard(session_id, result.question_id)

        # Last question — replace Next with View Results
        if result.is_last_question:
            from telegram import InlineKeyboardButton
            if result.is_correct:
                keyboard = InlineKeyboardMarkup([[
                    InlineKeyboardButton("📊 View Results", callback_data=f"results:{session_id}")
                ]])
            else:
                rows = list(after_incorrect_keyboard(session_id, result.question_id).inline_keyboard)
                rows[-1] = [InlineKeyboardButton("📊 View Results", callback_data=f"results:{session_id}")]
                keyboard = InlineKeyboardMarkup(rows)

        await query.edit_message_text(
            text=text,
            parse_mode=ParseMode.MARKDOWN_V2,
            reply_markup=keyboard,
        )

    except Exception as exc:
        logger.error("handle_answer_error", error=str(exc), exc_info=True)
        await query.answer("Something went wrong. Please try /start.")


async def send_next_question(query, session_id: int) -> None:
    """Called when student taps Next Question."""
    await _send_next_question_by_session_id(query, session_id)


async def show_results(query, session_id: int) -> None:
    """Called when student taps View Results."""
    await _show_results(query, session_id)


# ── Internal helpers ───────────────────────────────────────────────────────────

async def _send_next_question_by_session_id(query, session_id: int) -> None:
    """Fetch the current question from DB and display it."""
    try:
        async with get_db_session() as session:
            service = QuizService(session)
            quiz_session, question = await service.get_current_question(session_id)

        if question is None:
            # Reached end — show results
            await _show_results(query, session_id)
            return

        await _send_question(query, quiz_session, question, edit=True)

    except Exception as exc:
        logger.error("next_question_error", error=str(exc), exc_info=True)
        await query.answer("Something went wrong. Please try /start.")


async def _send_question(query, quiz_session: QuizSession, question: Question, edit: bool = True) -> None:
    """Format and send/edit a question message."""
    current = quiz_session.current_question_index  # already advanced by answer
    # For first question, index is 0 before any answer, so display as 1
    display_num = current + 1
    # But if we just advanced (after answer), current_question_index points
    # to the NEW question (0-indexed), so display is correct
    total = quiz_session.total_questions

    diff_display = {
        "easy": "🟢 Easy",
        "medium": "🟡 Medium",
        "hard": "🔴 Hard",
    }.get(quiz_session.difficulty, quiz_session.difficulty.capitalize())

    subject_name = question.subject.name if question.subject else "Unknown"

    header = QUESTION_HEADER.format(current=display_num, total=total)

    text = QUESTION_FORMAT.format(
        header=_esc(header).replace("\\*", "*").replace("\\#", "#"),
        subject=_esc(subject_name),
        difficulty=_esc(diff_display),
        question_text=_esc(question.question_text),
        option_a=_esc(question.option_a),
        option_b=_esc(question.option_b),
        option_c=_esc(question.option_c),
        option_d=_esc(question.option_d),
    )

    keyboard = answer_keyboard(quiz_session.id)

    if edit:
        await query.edit_message_text(
            text=text,
            parse_mode=ParseMode.MARKDOWN_V2,
            reply_markup=keyboard,
        )
    else:
        await query.message.reply_text(
            text=text,
            parse_mode=ParseMode.MARKDOWN_V2,
            reply_markup=keyboard,
        )


async def _show_results(query, session_id: int) -> None:
    """Complete the session and display the final score screen."""
    try:
        async with get_db_session() as session:
            service = QuizService(session)
            result = await service.complete_session(session_id)

        diff_display = {
            "easy": "🟢 Easy",
            "medium": "🟡 Medium",
            "hard": "🔴 Hard",
        }.get(result.difficulty, result.difficulty.capitalize())

        text = QUIZ_COMPLETE.format(
            subject=_esc(result.subject_name),
            difficulty=_esc(diff_display),
            correct=result.correct,
            total=result.total,
            incorrect=result.incorrect,
            percentage=_esc(f"{result.percentage}"),
            feedback=quiz_feedback(result.percentage),
        )

        await query.edit_message_text(
            text=text,
            parse_mode=ParseMode.MARKDOWN_V2,
            reply_markup=quiz_complete_keyboard(result.subject_name),
        )

    except Exception as exc:
        logger.error("show_results_error", error=str(exc), exc_info=True)
        await query.answer("Something went wrong showing results.")


def _back_to_subjects(mode: str) -> InlineKeyboardMarkup:
    from app.bot.keyboards.main_menu import subject_keyboard
    return subject_keyboard(mode=mode)
