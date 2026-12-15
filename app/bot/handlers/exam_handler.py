"""
Exam handler — manages exam simulation sessions.

Exam flow:
1. Student selects subject + difficulty (or mixed)
2. ExamService creates a timed 10-question session
3. Questions shown one by one — NO feedback on answers
4. After last answer → results screen with score
5. Student can review each question with correct/wrong indicator
6. Full AI explanations available during review
"""

from telegram.constants import ParseMode

from app.services.exam_service import ExamService, EXAM_TIME_LIMIT_MINUTES
from app.database.connection import get_db_session
from app.repositories.user_repository import UserRepository
from app.bot.keyboards.main_menu import (
    exam_answer_keyboard,
    exam_results_keyboard,
    review_navigation_keyboard,
    back_to_menu_keyboard,
)
from app.bot.messages.templates import (
    EXAM_QUESTION_FORMAT,
    EXAM_RESULTS,
    EXAM_REVIEW_ITEM,
    EXAM_EXPIRED,
    quiz_feedback,
)
from app.core.logging import get_logger

logger = get_logger(__name__)


def _esc(text: str) -> str:
    special = r"\_*[]()~`>#+-=|{}.!"
    return "".join(f"\\{c}" if c in special else c for c in str(text))


async def start_exam(query, subject: str, difficulty: str) -> None:
    """Create a new exam session and send the first question."""
    user_id_tg = query.from_user.id

    try:
        async with get_db_session() as session:
            user = await UserRepository(session).get_by_telegram_id(user_id_tg)
            if user is None:
                await query.edit_message_text("Please send /start first\\.", parse_mode=ParseMode.MARKDOWN_V2)
                return

            service = ExamService(session)

            try:
                quiz_session, first_question = await service.start_exam(
                    user_id=user.id,
                    subject_name=subject,
                    difficulty=difficulty,
                )
            except ValueError as e:
                await query.edit_message_text(
                    "😔 Not enough questions available for this exam\\.\n\nTry a different subject or difficulty\\.",
                    parse_mode=ParseMode.MARKDOWN_V2,
                    reply_markup=back_to_menu_keyboard(),
                )
                return

            time_remaining = service.get_time_remaining(quiz_session)
            subject_name = first_question.subject.name if first_question.subject else subject

        # Send first exam question
        text = EXAM_QUESTION_FORMAT.format(
            current=1,
            total=quiz_session.total_questions,
            subject=_esc(subject_name),
            time_remaining=_esc(time_remaining or f"{EXAM_TIME_LIMIT_MINUTES} min 0 sec"),
            question_text=_esc(first_question.question_text),
            option_a=_esc(first_question.option_a),
            option_b=_esc(first_question.option_b),
            option_c=_esc(first_question.option_c),
            option_d=_esc(first_question.option_d),
        )

        await query.edit_message_text(
            text=text,
            parse_mode=ParseMode.MARKDOWN_V2,
            reply_markup=exam_answer_keyboard(quiz_session.id),
        )

        logger.info("exam_started", session_id=quiz_session.id, subject=subject, difficulty=difficulty)

    except Exception as exc:
        logger.error("start_exam_error", error=str(exc), exc_info=True)
        await query.edit_message_text(
            "⚠️ Something went wrong starting the exam\\. Please try again\\.",
            parse_mode=ParseMode.MARKDOWN_V2,
            reply_markup=back_to_menu_keyboard(),
        )


async def handle_exam_next(query, session_id: int) -> None:
    """Show the next exam question after an answer."""
    try:
        async with get_db_session() as session:
            service = ExamService(session)

            # Check if session expired
            if await service.check_expired(session_id):
                await _show_exam_results(query, session_id, expired=True)
                return

            quiz_session, question = await service.get_current_question(session_id)

            if question is None:
                # All questions answered — show results
                await _show_exam_results(query, session_id)
                return

            time_remaining = service.get_time_remaining(quiz_session)
            subject_name = question.subject.name if question.subject else "Unknown"
            current = quiz_session.current_question_index + 1

        text = EXAM_QUESTION_FORMAT.format(
            current=current,
            total=quiz_session.total_questions,
            subject=_esc(subject_name),
            time_remaining=_esc(time_remaining or "—"),
            question_text=_esc(question.question_text),
            option_a=_esc(question.option_a),
            option_b=_esc(question.option_b),
            option_c=_esc(question.option_c),
            option_d=_esc(question.option_d),
        )

        await query.edit_message_text(
            text=text,
            parse_mode=ParseMode.MARKDOWN_V2,
            reply_markup=exam_answer_keyboard(session_id),
        )

    except Exception as exc:
        logger.error("exam_next_error", error=str(exc), exc_info=True)
        await query.answer("Something went wrong. Please try /start.")


async def show_exam_results(query, session_id: int, expired: bool = False) -> None:
    """Public entry point for showing exam results."""
    await _show_exam_results(query, session_id, expired)


async def _show_exam_results(query, session_id: int, expired: bool = False) -> None:
    """Complete the exam session and display the score screen."""
    try:
        async with get_db_session() as session:
            service = ExamService(session)

            # If already completed (e.g. double-tap), just re-fetch the data
            quiz_session = await service.quiz_repo.get_session(session_id)
            if quiz_session is None:
                await query.answer("Session not found.")
                return

            if quiz_session.status != "completed":
                result = await service.complete_session(session_id)
            else:
                # Already completed — rebuild result from stored data
                from app.services.quiz_service import SessionResult
                subject = await service.subject_repo.get_by_id(quiz_session.subject_id)
                result = SessionResult(
                    total=quiz_session.total_questions,
                    correct=quiz_session.score,
                    incorrect=quiz_session.total_questions - quiz_session.score,
                    percentage=quiz_session.score_percentage,
                    subject_name=subject.name if subject else "Unknown",
                    difficulty=quiz_session.difficulty,
                    session_id=session_id,
                )

        prefix = EXAM_EXPIRED + "\n\n" if expired else ""

        text = prefix + EXAM_RESULTS.format(
            subject=_esc(result.subject_name),
            total=result.total,
            time_limit=EXAM_TIME_LIMIT_MINUTES,
            correct=result.correct,
            incorrect=result.incorrect,
            percentage=_esc(f"{result.percentage}"),
            feedback=quiz_feedback(result.percentage),
        )

        keyboard = exam_results_keyboard(session_id, result.subject_name)

        try:
            await query.edit_message_text(
                text=text,
                parse_mode=ParseMode.MARKDOWN_V2,
                reply_markup=keyboard,
            )
        except Exception as edit_err:
            # edit_message_text fails if the message hasn't changed
            # Send a new message instead
            logger.warning("edit_message_failed_sending_new", error=str(edit_err))
            await query.message.reply_text(
                text=text,
                parse_mode=ParseMode.MARKDOWN_V2,
                reply_markup=keyboard,
            )

    except Exception as exc:
        logger.error("exam_results_error", error=str(exc), exc_info=True)
        await query.answer("Something went wrong. Please try /start.")


async def show_review(query, session_id: int, item_index: int) -> None:
    """
    Show one question's result during the post-exam review.
    Student can page through all questions with Previous/Next buttons.
    """
    try:
        async with get_db_session() as session:
            service = ExamService(session)
            review_items = await service.get_exam_review(session_id)

        if not review_items:
            await query.answer("No review data available.")
            return

        # Clamp index to valid range
        item_index = max(0, min(item_index, len(review_items) - 1))
        item = review_items[item_index]

        status = "✅" if item.is_correct else "❌"
        q_short = item.question_text[:80] + "…" if len(item.question_text) > 80 else item.question_text

        text = (
            f"📋 *Review — Question {item.question_number} of {len(review_items)}*\n\n"
            f"{_esc(item.question_text)}\n\n"
            f"{status} Your answer: *{_esc(item.selected_option or '—')}* — {_esc(item.selected_text)}\n"
            f"✅ Correct:     *{_esc(item.correct_option)}* — {_esc(item.correct_text)}\n"
        )

        # Keyboard: wrong answers get an AI Explain button that returns to this
        # same review page afterwards (callback carries the review index).
        from telegram import InlineKeyboardButton, InlineKeyboardMarkup
        rows = []
        if not item.is_correct:
            rows.append([InlineKeyboardButton(
                "🤖 Explain Answer",
                callback_data=f"explain:{session_id}:{item.question_id}:{item_index}",
            )])
        rows.extend(review_navigation_keyboard(
            session_id, item_index, len(review_items)
        ).inline_keyboard)

        await query.edit_message_text(
            text=text,
            parse_mode=ParseMode.MARKDOWN_V2,
            reply_markup=InlineKeyboardMarkup(rows),
        )

    except Exception as exc:
        logger.error("exam_review_error", error=str(exc), exc_info=True)
        await query.answer("Something went wrong loading the review.")
