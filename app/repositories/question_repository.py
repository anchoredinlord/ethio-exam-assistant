"""
QuestionRepository — all database queries for the Question model.
"""

import random
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.question import Question
from app.models.subject import Subject
from app.core.logging import get_logger

logger = get_logger(__name__)


class QuestionRepository:

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, question_id: int) -> Optional[Question]:
        """Return a question with its subject loaded."""
        result = await self.session.execute(
            select(Question)
            .options(selectinload(Question.subject))
            .where(Question.id == question_id)
        )
        return result.scalar_one_or_none()

    async def get_random_questions(
        self,
        subject_id: int,
        difficulty: str,
        count: int = 5,
        exclude_ids: list[int] | None = None,
    ) -> list[Question]:
        """
        Return `count` random verified questions for a subject/difficulty.

        exclude_ids: question IDs already used in this session (avoid repeats).
        Uses PostgreSQL's RANDOM() for true randomness.
        """
        query = (
            select(Question)
            .options(selectinload(Question.subject))
            .where(
                Question.subject_id == subject_id,
                Question.difficulty == difficulty,
                Question.is_verified == True,   # noqa: E712
                Question.is_active == True,      # noqa: E712
            )
        )

        if exclude_ids:
            query = query.where(Question.id.notin_(exclude_ids))

        # Randomise at the database level
        query = query.order_by(func.random()).limit(count)

        result = await self.session.execute(query)
        questions = list(result.scalars().all())

        logger.debug(
            "questions_fetched",
            subject_id=subject_id,
            difficulty=difficulty,
            requested=count,
            returned=len(questions),
        )
        return questions

    async def count_available(self, subject_id: int, difficulty: str) -> int:
        """Count how many verified questions exist for a subject/difficulty."""
        result = await self.session.execute(
            select(func.count(Question.id)).where(
                Question.subject_id == subject_id,
                Question.difficulty == difficulty,
                Question.is_verified == True,   # noqa: E712
                Question.is_active == True,      # noqa: E712
            )
        )
        return result.scalar_one()

    async def list_unverified(
        self, subject_id: int | None = None, limit: int = 3, offset: int = 0
    ) -> list[Question]:
        """Return unverified questions (newest first) for the review queue."""
        query = (
            select(Question)
            .options(selectinload(Question.subject))
            .where(
                Question.is_verified == False,  # noqa: E712
                Question.is_active == True,      # noqa: E712
            )
        )
        if subject_id is not None:
            query = query.where(Question.subject_id == subject_id)
        query = query.order_by(Question.created_at.desc()).limit(limit).offset(offset)
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def count_unverified(self, subject_id: int | None = None) -> int:
        query = select(func.count(Question.id)).where(
            Question.is_verified == False,  # noqa: E712
            Question.is_active == True,      # noqa: E712
        )
        if subject_id is not None:
            query = query.where(Question.subject_id == subject_id)
        result = await self.session.execute(query)
        return result.scalar_one()

    async def get_unverified(self, question_id: int) -> Optional[Question]:
        """Return a question only if it exists and is still awaiting review."""
        result = await self.session.execute(
            select(Question)
            .options(selectinload(Question.subject))
            .where(
                Question.id == question_id,
                Question.is_verified == False,  # noqa: E712
                Question.is_active == True,      # noqa: E712
            )
        )
        return result.scalar_one_or_none()

    async def set_verified(self, question: Question) -> None:
        """Approve a question — it becomes visible to students immediately."""
        question.is_verified = True
        await self.session.flush()
        logger.info("question_verified", question_id=question.id)

    async def deactivate(self, question: Question) -> None:
        """Reject a question — hidden from students and from the queue."""
        question.is_active = False
        await self.session.flush()
        logger.info("question_rejected", question_id=question.id)

    async def exists_text(self, subject_id: int, question_text: str) -> bool:
        """Check for an existing question with identical text (duplicate guard)."""
        result = await self.session.execute(
            select(func.count(Question.id)).where(
                Question.subject_id == subject_id,
                func.lower(Question.question_text) == question_text.strip().lower(),
            )
        )
        return result.scalar_one() > 0

    async def create(
        self,
        subject_id: int,
        question_text: str,
        option_a: str,
        option_b: str,
        option_c: str,
        option_d: str,
        correct_option: str,
        difficulty: str,
        explanation: str = "",
        topic_id: int | None = None,
        source: str = "Practice",
        is_verified: bool = True,
        is_ai_generated: bool = False,
    ) -> Question:
        """Insert a new question. Used by the seed script and admin commands."""
        question = Question(
            subject_id=subject_id,
            topic_id=topic_id,
            question_text=question_text,
            option_a=option_a,
            option_b=option_b,
            option_c=option_c,
            option_d=option_d,
            correct_option=correct_option.upper(),
            difficulty=difficulty,
            explanation=explanation,
            source=source,
            is_verified=is_verified,
            is_ai_generated=is_ai_generated,
            is_active=True,
        )
        self.session.add(question)
        await self.session.flush()
        return question
