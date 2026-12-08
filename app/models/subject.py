"""
Subject model.

Represents an academic subject (Biology, Mathematics, Physics, etc.).
Subjects contain Topics, and Topics contain Questions.
"""

from sqlalchemy import Boolean, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin


class Subject(Base, TimestampMixin):
    __tablename__ = "subjects"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # e.g. "Biology", "Mathematics" — unique so we can't duplicate subjects
    name: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)

    # Short description shown in the subject selection menu
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Hide a subject without deleting it and its questions
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # ── Relationships ──────────────────────────────────────────
    topics: Mapped[list["Topic"]] = relationship(  # noqa: F821
        back_populates="subject", lazy="select", cascade="all, delete-orphan"
    )
    questions: Mapped[list["Question"]] = relationship(  # noqa: F821
        back_populates="subject", lazy="select"
    )

    def __repr__(self) -> str:
        return f"<Subject id={self.id} name={self.name!r}>"
