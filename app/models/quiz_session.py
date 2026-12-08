"""
QuizSession model.

Represents one complete quiz or exam attempt by a student.

Key design decisions:
- question_ids (ARRAY of integers): stores the exact ordered list of question
  IDs for this session. This means the question sequence is fixed at session
  creation — restarting the app won't shuffle questions mid-session.
- current_question_index: tracks where the student is. If the bot restarts,
  we can resume exactly where they were.
- session_type: 'practice' allows immediate explanations; 'exam' withholds
  feedback until submission.
- expires_at: set only for timed exams. The backend enforces this — not Telegram.
"""

from datetime import datetime

from sqlalchemy import (
    ARRAY,
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin


class QuizSession(Base, TimestampMixin):
    __tablename__ = "quiz_sessions"

    __table_args__ = (
        CheckConstraint(
            "session_type IN ('practice', 'exam')",
            name="ck_quiz_sessions_type",
        ),
        CheckConstraint(
            "status IN ('active', 'completed', 'abandoned', 'expired')",
            name="ck_quiz_sessions_status",
        ),
        CheckConstraint(
            "difficulty IN ('easy', 'medium', 'hard', 'mixed')",
            name="ck_quiz_sessions_difficulty",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)

    # Which student owns this session
    user_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Optional filters applied when creating this session
    subject_id: Mapped[int | None] = mapped_column(
        ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True
    )
    topic_id: Mapped[int | None] = mapped_column(
        ForeignKey("topics.id", ondelete="SET NULL"), nullable=True
    )

    difficulty: Mapped[str] = mapped_column(String(8), nullable=False, default="mixed")

    # 'practice' = immediate feedback; 'exam' = feedback only after submission
    session_type: Mapped[str] = mapped_column(String(16), nullable=False, default="practice")

    # Total questions planned for this session
    total_questions: Mapped[int] = mapped_column(Integer, nullable=False)

    # The ordered list of question IDs — set at session creation, never changes
    # PostgreSQL ARRAY type: stored as a native array column
    question_ids: Mapped[list[int]] = mapped_column(
        ARRAY(BigInteger), nullable=False, default=list
    )

    # Tracks which question the student is currently on (0-indexed)
    current_question_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Running count of correct answers
    score: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # 'active', 'completed', 'abandoned', 'expired'
    status: Mapped[str] = mapped_column(String(16), default="active", nullable=False)

    # For timed exams: NULL = no time limit
    time_limit_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # When a timed exam expires (backend-enforced)
    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Set when the student completes or submits
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # ── Relationships ──────────────────────────────────────────
    user: Mapped["User"] = relationship(back_populates="quiz_sessions")  # noqa: F821
    subject: Mapped["Subject | None"] = relationship()  # noqa: F821
    topic: Mapped["Topic | None"] = relationship()  # noqa: F821
    answers: Mapped[list["UserAnswer"]] = relationship(  # noqa: F821
        back_populates="session", lazy="select", cascade="all, delete-orphan"
    )

    @property
    def score_percentage(self) -> float:
        """Return the score as a percentage, rounded to 1 decimal place."""
        if self.total_questions == 0:
            return 0.0
        return round((self.score / self.total_questions) * 100, 1)

    @property
    def is_complete(self) -> bool:
        return self.status in ("completed", "abandoned", "expired")

    @property
    def current_question_id(self) -> int | None:
        """Return the ID of the current question, or None if session is done."""
        if self.current_question_index < len(self.question_ids):
            return self.question_ids[self.current_question_index]
        return None

    def __repr__(self) -> str:
        return (
            f"<QuizSession id={self.id} user_id={self.user_id} "
            f"type={self.session_type!r} status={self.status!r} "
            f"score={self.score}/{self.total_questions}>"
        )
