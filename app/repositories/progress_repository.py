"""
ProgressRepository — manages the user_progress summary table.
"""

from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.user_progress import UserProgress
from datetime import datetime, timezone


class ProgressRepository:

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, user_id: int, subject_id: int) -> Optional[UserProgress]:
        result = await self.session.execute(
            select(UserProgress).where(
                UserProgress.user_id == user_id,
                UserProgress.subject_id == subject_id,
            )
        )
        return result.scalar_one_or_none()

    async def get_all_for_user(self, user_id: int) -> list[UserProgress]:
        """Return all progress rows for a user, with subject loaded."""
        result = await self.session.execute(
            select(UserProgress)
            .options(selectinload(UserProgress.subject))
            .where(UserProgress.user_id == user_id)
            .order_by(UserProgress.total_attempted.desc())
        )
        return list(result.scalars().all())

    async def update_after_session(
        self,
        user_id: int,
        subject_id: int,
        questions_attempted: int,
        questions_correct: int,
        session_score_pct: float,
    ) -> UserProgress:
        """
        Upsert the progress row for (user, subject) after a session completes.
        Creates the row if it doesn't exist yet.
        """
        progress = await self.get(user_id, subject_id)

        if progress is None:
            progress = UserProgress(
                user_id=user_id,
                subject_id=subject_id,
                total_attempted=0,
                total_correct=0,
                total_incorrect=0,
                total_sessions=0,
                best_score_pct=0.0,
                avg_score_pct=0.0,
            )
            self.session.add(progress)

        progress.total_attempted += questions_attempted
        progress.total_correct += questions_correct
        progress.total_incorrect += (questions_attempted - questions_correct)
        progress.total_sessions += 1
        progress.last_activity_at = datetime.now(timezone.utc)

        # Update best score
        if session_score_pct > float(progress.best_score_pct):
            progress.best_score_pct = session_score_pct

        # Rolling average
        prev_total = progress.total_sessions - 1
        if prev_total == 0:
            progress.avg_score_pct = session_score_pct
        else:
            progress.avg_score_pct = round(
                (float(progress.avg_score_pct) * prev_total + session_score_pct)
                / progress.total_sessions,
                2,
            )

        await self.session.flush()
        return progress
