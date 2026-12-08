"""
Question model.

The core content of the application.

Design decisions:
- correct_option stores 'A', 'B', 'C', or 'D' as a single character.
  This is the database's authoritative answer — the AI never overrides it.
- is_verified must be True before a question is served to students.
- is_ai_generated flags questions created by Groq so they can be reviewed
  separately from human-authored or past-exam questions.
- difficulty is stored as a string enum ('easy', 'medium', 'hard') rather than
  an integer so the values are self-documenting in queries.
"""

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin

# Valid options for the correct_option column
VALID_OPTIONS = ("A", "B", "C", "D")
VALID_DIFFICULTIES = ("easy", "medium", "hard")


class Question(Base, TimestampMixin):
    __tablename__ = "questions"

    __table_args__ = (
        # Database-level enforcement: correct_option must be A, B, C, or D
        CheckConstraint(
            "correct_option IN ('A', 'B', 'C', 'D')",
            name="ck_questions_correct_option",
        ),
        # Database-level enforcement: difficulty must be a valid value
        CheckConstraint(
            "difficulty IN ('easy', 'medium', 'hard')",
            name="ck_questions_difficulty",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # Every question belongs to a subject (required)
    subject_id: Mapped[int] = mapped_column(
        ForeignKey("subjects.id", ondelete="RESTRICT"), nullable=False, index=True
    )

    # Topic is optional — some questions span multiple topics
    topic_id: Mapped[int | None] = mapped_column(
        ForeignKey("topics.id", ondelete="SET NULL"), nullable=True, index=True
    )

    # The actual question text
    question_text: Mapped[str] = mapped_column(Text, nullable=False)

    # Four answer options
    option_a: Mapped[str] = mapped_column(Text, nullable=False)
    option_b: Mapped[str] = mapped_column(Text, nullable=False)
    option_c: Mapped[str] = mapped_column(Text, nullable=False)
    option_d: Mapped[str] = mapped_column(Text, nullable=False)

    # The single correct option: 'A', 'B', 'C', or 'D'
    # THIS is the source of truth for scoring — not the AI
    correct_option: Mapped[str] = mapped_column(String(1), nullable=False)

    # Human-readable explanation of why the answer is correct
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)

    # 'easy', 'medium', or 'hard'
    difficulty: Mapped[str] = mapped_column(String(8), nullable=False, index=True)

    # Where did this question come from?
    # e.g. "2022 Ethiopian University Entrance Exam", "AI Generated", "Practice"
    source: Mapped[str | None] = mapped_column(String(128), nullable=True)

    # Only verified questions are served to students
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Flag questions created by the AI so they can be reviewed before verification
    is_ai_generated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Soft delete — hide a question without losing its answer history
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # ── Relationships ──────────────────────────────────────────
    subject: Mapped["Subject"] = relationship(back_populates="questions")  # noqa: F821
    topic: Mapped["Topic | None"] = relationship(back_populates="questions")  # noqa: F821
    user_answers: Mapped[list["UserAnswer"]] = relationship(  # noqa: F821
        back_populates="question", lazy="select"
    )
    ai_logs: Mapped[list["AIExplanationLog"]] = relationship(  # noqa: F821
        back_populates="question", lazy="select"
    )

    def get_option_text(self, option: str) -> str:
        """Return the text for a given option letter (A, B, C, or D)."""
        mapping = {
            "A": self.option_a,
            "B": self.option_b,
            "C": self.option_c,
            "D": self.option_d,
        }
        return mapping.get(option.upper(), "Unknown option")

    def __repr__(self) -> str:
        return (
            f"<Question id={self.id} subject_id={self.subject_id} "
            f"difficulty={self.difficulty!r} verified={self.is_verified}>"
        )
