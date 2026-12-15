"""
Explanation handler — triggered when student taps "🤖 Explain Answer".

Flow:
1. Show a "Generating..." message immediately (fast response to Telegram)
2. Fetch question and session from DB
3. Call AIService.explain_answer()
4. Edit the message with the explanation (or error if AI unavailable)
5. Log the interaction to ai_explanation_logs
"""

import time
from telegram.constants import ParseMode

from app.services.ai_service import ai_service
from app.database.connection import get_db_session
from app.repositories.question_repository import QuestionRepository
from app.repositories.quiz_repository import QuizRepository
from app.repositories.user_repository import UserRepository
from app.repositories.ai_log_repository import AILogRepository
from app.bot.keyboards.main_menu import after_explanation_keyboard
from app.bot.messages.templates import (
    EXPLANATION_LOADING,
    EXPLANATION_FORMAT,
    EXPLANATION_ERROR,
)
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


def _esc(text: str) -> str:
    special = r"\_*[]()~`>#+-=|{}.!"
    return "".join(f"\\{c}" if c in special else c for c in str(text))


async def handle_explanation(query, session_id: int, question_id: int, review_index: int | None = None) -> None:
    """
    Generate and send an AI explanation for a wrong answer.

    review_index is set when the request comes from the exam review screen;
    the explanation then offers a 'Back to Review' button that reopens the
    same review page. Without it (practice mode) the usual next-question
    keyboard is shown.
    """
    # 1. Immediately acknowledge with a loading message
    await query.edit_message_text(
        text=EXPLANATION_LOADING,
        parse_mode=ParseMode.MARKDOWN_V2,
    )

    user_id_tg = query.from_user.id if query.from_user else None

    try:
        start_ms = int(time.time() * 1000)

        # 2. Fetch data from DB
        async with get_db_session() as db_session:
            user = await UserRepository(db_session).get_by_telegram_id(user_id_tg)
            if user is None:
                await _send_error(query, session_id)
                return

            question = await QuestionRepository(db_session).get_by_id(question_id)
            if question is None:
                await _send_error(query, session_id)
                return

            quiz_session = await QuizRepository(db_session).get_session(session_id)
            subject_name = question.subject.name if question.subject else "Unknown"

            # Find what the student actually selected for this question
            from sqlalchemy import select
            from app.models.user_answer import UserAnswer
            answer_result = await db_session.execute(
                select(UserAnswer).where(
                    UserAnswer.session_id == session_id,
                    UserAnswer.question_id == question_id,
                )
            )
            user_answer = answer_result.scalar_one_or_none()
            student_option = user_answer.selected_option if user_answer else "?"
            student_text = question.get_option_text(student_option) if student_option != "?" else "Unknown"

        # 3. Call Groq
        explanation = await ai_service.explain_answer(
            question_text=question.question_text,
            option_a=question.option_a,
            option_b=question.option_b,
            option_c=question.option_c,
            option_d=question.option_d,
            correct_option=question.correct_option,
            correct_text=question.get_option_text(question.correct_option),
            student_option=student_option,
            student_text=student_text,
            subject=subject_name,
            difficulty=question.difficulty,
        )

        latency_ms = int(time.time() * 1000) - start_ms

        # 4. Log to DB
        async with get_db_session() as db_session:
            user = await UserRepository(db_session).get_by_telegram_id(user_id_tg)
            if user:
                await AILogRepository(db_session).save(
                    user_id=user.id,
                    question_id=question_id,
                    session_id=session_id,
                    prompt_sent=None,  # omit prompt from log to save space
                    response_received=explanation,
                    model_used=settings.groq_model,
                    tokens_used=None,
                    latency_ms=latency_ms,
                )

        # 5. Send explanation or fallback
        if explanation:
            text = EXPLANATION_FORMAT.format(explanation=_esc(explanation))
        else:
            text = EXPLANATION_ERROR

        await query.edit_message_text(
            text=text,
            parse_mode=ParseMode.MARKDOWN_V2,
            reply_markup=_after_keyboard(session_id, review_index),
        )

    except Exception as exc:
        logger.error("explanation_handler_error", error=str(exc), exc_info=True)
        await _send_error(query, session_id, review_index)


def _after_keyboard(session_id: int, review_index: int | None):
    """Explanation footer keyboard: back to exam review, or next question."""
    if review_index is not None:
        from telegram import InlineKeyboardButton, InlineKeyboardMarkup
        return InlineKeyboardMarkup([[
            InlineKeyboardButton(
                "📋 Back to Review",
                callback_data=f"review:{session_id}:{review_index}",
            )
        ]])
    return after_explanation_keyboard(session_id)


async def _send_error(query, session_id: int, review_index: int | None = None) -> None:
    await query.edit_message_text(
        text=EXPLANATION_ERROR,
        parse_mode=ParseMode.MARKDOWN_V2,
        reply_markup=_after_keyboard(session_id, review_index),
    )
