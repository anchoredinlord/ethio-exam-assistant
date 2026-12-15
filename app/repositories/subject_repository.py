"""
SubjectRepository — database operations for Subject and Topic models.
"""

from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.subject import Subject
from app.models.topic import Topic


class SubjectRepository:

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_all_active(self) -> list[Subject]:
        """Return all active subjects, ordered by name."""
        result = await self.session.execute(
            select(Subject)
            .where(Subject.is_active == True)  # noqa: E712
            .order_by(Subject.name)
        )
        return list(result.scalars().all())

    async def get_by_name(self, name: str) -> Optional[Subject]:
        """Return a subject by exact name match."""
        result = await self.session.execute(
            select(Subject).where(Subject.name == name)
        )
        return result.scalar_one_or_none()

    async def get_by_id(self, subject_id: int) -> Optional[Subject]:
        return await self.session.get(Subject, subject_id)

    async def get_topics_for_subject(self, subject_id: int) -> list[Topic]:
        """Return active topics for a given subject."""
        result = await self.session.execute(
            select(Topic)
            .where(Topic.subject_id == subject_id, Topic.is_active == True)  # noqa: E712
            .order_by(Topic.name)
        )
        return list(result.scalars().all())

    async def create_topic_row(self, subject_id: int, name: str):
        """Create (or fetch) a topic row, used to tag AI-generated questions."""
        from app.models.topic import Topic
        from sqlalchemy import select
        result = await self.session.execute(
            select(Topic).where(
                Topic.subject_id == subject_id,
                Topic.name == name,
            )
        )
        existing = result.scalar_one_or_none()
        if existing:
            return existing
        topic = Topic(subject_id=subject_id, name=name, is_active=True)
        self.session.add(topic)
        await self.session.flush()
        return topic

    async def create_subject(self, name: str, description: str = "") -> Subject:
        """Create a new subject (admin operation)."""
        subject = Subject(name=name, description=description)
        self.session.add(subject)
        await self.session.flush()
        return subject
