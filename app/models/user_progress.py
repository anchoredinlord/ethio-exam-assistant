"""
UserProgress model.

One row per (user, subject) pair. Updated after every session completes.

This is a summary/materialised table — we don't recompute statistics
from raw answers every time /progress is called. Instead we update
this table when a session ends, keeping /progress fast regardless of
how many answers a student has submitted.
"""

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin


class UserProgress(Base, TimestampMixin):
    __tablename__ = "user_progress"

    __table_args__ = (
        # Only one progress row per user per subject
        UniqueConstraint("user_id", "subject_id", name="uq_user_progress_user_subject"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)

    user_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    subject_id: Mapped[int] = mapped_column(
        ForeignKey("subjects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    total_attempted: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_correct: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_incorrect: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_sessions: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Best single-session score as a percentage (0.00 – 100.00)
    best_score_pct: Mapped[float] = mapped_column(
        Numeric(5, 2), default=0.00, nullable=False
    )

    # Rolling average score percentage
    avg_score_pct: Mapped[float] = mapped_column(
        Numeric(5, 2), default=0.00, nullable=False
    )

    last_activity_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # ── Relationships ──────────────────────────────────────────
    user: Mapped["User"] = relationship(back_populates="progress_records")  # noqa: F821
    subject: Mapped["Subject"] = relationship()  # noqa: F821

    @property
    def accuracy_pct(self) -> float:
        """Return overall accuracy as a percentage."""
        if self.total_attempted == 0:
            return 0.0
        return round((self.total_correct / self.total_attempted) * 100, 1)

    def __repr__(self) -> str:
        return (
            f"<UserProgress user={self.user_id} subject={self.subject_id} "
            f"attempted={self.total_attempted} correct={self.total_correct}>"
        )
