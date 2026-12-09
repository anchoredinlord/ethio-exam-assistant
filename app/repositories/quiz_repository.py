"""
QuizRepository — database operations for QuizSession and UserAnswer.
"""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.quiz_session import QuizSession
from app.models.user_answer import UserAnswer
from app.core.logging import get_logger

logger = get_logger(__name__)


class QuizRepository:

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    # ── QuizSession ───────────────────────────────────────────────────────────

    async def create_session(
        self,
        user_id: int,
        subject_id: int,
        difficulty: str,
        question_ids: list[int],
        session_type: str = "practice",
        topic_id: int | None = None,
        time_limit_minutes: int | None = None,
    ) -> QuizSession:
        """Create a new quiz session with a fixed ordered list of question IDs."""
        from datetime import timedelta

        expires_at = None
        if time_limit_minutes:
            expires_at = datetime.now(timezone.utc) + timedelta(minutes=time_limit_minutes)

        session_obj = QuizSession(
            user_id=user_id,
            subject_id=subject_id,
            topic_id=topic_id,
            difficulty=difficulty,
            session_type=session_type,
            total_questions=len(question_ids),
            question_ids=question_ids,
            current_question_index=0,
            score=0,
            status="active",
            time_limit_minutes=time_limit_minutes,
            expires_at=expires_at,
        )
        self.session.add(session_obj)
        await self.session.flush()
        logger.info(
            "quiz_session_created",
            session_id=session_obj.id,
            user_id=user_id,
            questions=len(question_ids),
            difficulty=difficulty,
        )
        return session_obj

    async def get_session(self, session_id: int) -> Optional[QuizSession]:
        """Return a quiz session by ID."""
        return await self.session.get(QuizSession, session_id)

    async def get_active_session(self, user_id: int) -> Optional[QuizSession]:
        """
        Return the user's current active session, if any.
        A user should only ever have one active session at a time.
        """
        result = await self.session.execute(
            select(QuizSession).where(
                QuizSession.user_id == user_id,
                QuizSession.status == "active",
            ).order_by(QuizSession.created_at.desc()).limit(1)
        )
        return result.scalar_one_or_none()

    async def advance_question(self, session: QuizSession, correct: bool) -> None:
        """
        Move to the next question and update the score if the answer was correct.
        Called after every answer.
        """
        if correct:
            session.score += 1
        session.current_question_index += 1
        await self.session.flush()

    async def complete_session(self, session: QuizSession) -> None:
        """Mark a session as completed and record the finish time."""
        session.status = "completed"
        session.completed_at = datetime.now(timezone.utc)
        await self.session.flush()
        logger.info(
            "quiz_session_completed",
            session_id=session.id,
            score=session.score,
            total=session.total_questions,
            pct=session.score_percentage,
        )

    async def abandon_session(self, session: QuizSession) -> None:
        """Mark a session as abandoned (user started a new one)."""
        session.status = "abandoned"
        await self.session.flush()

    # ── UserAnswer ────────────────────────────────────────────────────────────

    async def save_answer(
        self,
        session_id: int,
        user_id: int,
        question_id: int,
        selected_option: str | None,
        is_correct: bool,
    ) -> UserAnswer:
        """Record one answer. The unique constraint prevents duplicates."""
        answer = UserAnswer(
            session_id=session_id,
            user_id=user_id,
            question_id=question_id,
            selected_option=selected_option,
            is_correct=is_correct,
        )
        self.session.add(answer)
        await self.session.flush()
        return answer

    async def get_session_answers(self, session_id: int) -> list[UserAnswer]:
        """Return all answers for a session, used in the results screen."""
        result = await self.session.execute(
            select(UserAnswer)
            .where(UserAnswer.session_id == session_id)
            .order_by(UserAnswer.answered_at)
        )
        return list(result.scalars().all())
