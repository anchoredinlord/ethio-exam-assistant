"""
StatsRepository — aggregate counts for the admin /stats command.
"""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.question import Question
from app.models.quiz_session import QuizSession
from app.models.subject import Subject
from app.models.user import User
from app.models.user_answer import UserAnswer
from app.models.ai_log import AIExplanationLog


class StatsRepository:

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def _count(self, column, *conditions) -> int:
        result = await self.session.execute(
            select(func.count(column)).where(*conditions)
        )
        return result.scalar_one()

    async def platform_counts(self) -> dict:
        return {
            "users": await self._count(User.id),
            "verified": await self._count(
                Question.id, Question.is_verified == True, Question.is_active == True  # noqa: E712
            ),
            "unverified": await self._count(
                Question.id, Question.is_verified == False, Question.is_active == True  # noqa: E712
            ),
            "sessions": await self._count(QuizSession.id),
            "answers": await self._count(UserAnswer.id),
            "ai_logs": await self._count(AIExplanationLog.id),
        }

    async def verified_per_subject(self) -> list[tuple[str, int]]:
        """Return (subject_name, verified_question_count) rows ordered by name."""
        result = await self.session.execute(
            select(Subject.name, func.count(Question.id))
            .join(Question, Question.subject_id == Subject.id)
            .where(
                Question.is_verified == True,   # noqa: E712
                Question.is_active == True,       # noqa: E712
            )
            .group_by(Subject.name)
            .order_by(Subject.name)
        )
        return [(row[0], row[1]) for row in result.all()]
