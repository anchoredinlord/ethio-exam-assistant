"""
UserAnswer model.

Records every answer a student submits during a quiz or exam.

The unique constraint on (session_id, question_id) prevents a student
from answering the same question twice in one session, which could happen
if a Telegram message is delivered twice (Telegram guarantees at-least-once delivery).
"""

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class UserAnswer(Base):
    __tablename__ = "user_answers"

    __table_args__ = (
        # Prevent duplicate answers for the same question in the same session
        UniqueConstraint("session_id", "question_id", name="uq_user_answers_session_question"),
        # Optional: validate option values at the DB level
        CheckConstraint(
            "selected_option IS NULL OR selected_option IN ('A', 'B', 'C', 'D')",
            name="ck_user_answers_selected_option",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)

    session_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("quiz_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Denormalised for fast queries (avoids a join to quiz_sessions)
    user_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    question_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("questions.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    # NULL means the student skipped or the exam timed out before answering
    selected_option: Mapped[str | None] = mapped_column(String(1), nullable=True)

    # Pre-computed at answer time — avoids re-joining questions later
    is_correct: Mapped[bool | None] = mapped_column(Boolean, nullable=True)

    answered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # ── Relationships ──────────────────────────────────────────
    session: Mapped["QuizSession"] = relationship(back_populates="answers")  # noqa: F821
    user: Mapped["User"] = relationship(back_populates="user_answers")  # noqa: F821
    question: Mapped["Question"] = relationship(back_populates="user_answers")  # noqa: F821

    def __repr__(self) -> str:
        return (
            f"<UserAnswer id={self.id} session={self.session_id} "
            f"question={self.question_id} selected={self.selected_option!r} "
            f"correct={self.is_correct}>"
        )
