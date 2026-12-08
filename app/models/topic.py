"""
Topic model.

A topic belongs to a subject and groups related questions.
Example: Subject = Biology, Topic = Cell Division.

Students can choose to practice a specific topic or take mixed-topic quizzes.
"""

from sqlalchemy import Boolean, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin


class Topic(Base, TimestampMixin):
    __tablename__ = "topics"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # Every topic belongs to exactly one subject
    subject_id: Mapped[int] = mapped_column(
        ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False, index=True
    )

    name: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # ── Relationships ──────────────────────────────────────────
    subject: Mapped["Subject"] = relationship(back_populates="topics")  # noqa: F821
    questions: Mapped[list["Question"]] = relationship(  # noqa: F821
        back_populates="topic", lazy="select"
    )

    def __repr__(self) -> str:
        return f"<Topic id={self.id} name={self.name!r} subject_id={self.subject_id}>"
