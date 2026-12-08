"""
AIExplanationLog model.

Records every request sent to Groq and the response received.

Purposes:
1. Debugging: if an explanation is wrong or inappropriate, we can inspect the exact prompt and response.
2. Cost tracking: tokens_used lets us monitor API usage.
3. Caching: before calling Groq again for the same (user, question) pair,
   we can check if a recent explanation already exists.
4. Audit trail: we know which AI model generated which explanation.
"""

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class AIExplanationLog(Base):
    __tablename__ = "ai_explanation_logs"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)

    user_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    question_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("questions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Optional: link to the quiz session that triggered this explanation
    session_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("quiz_sessions.id", ondelete="SET NULL"),
        nullable=True,
    )

    # The full prompt we sent to the AI (useful for debugging and prompt improvement)
    prompt_sent: Mapped[str | None] = mapped_column(Text, nullable=True)

    # The raw text response from the AI
    response_received: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Which model was used — matches settings.groq_model at the time of the call
    model_used: Mapped[str | None] = mapped_column(String(64), nullable=True)

    # For cost monitoring (input + output tokens combined)
    tokens_used: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # How long the Groq API call took, in milliseconds
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # ── Relationships ──────────────────────────────────────────
    user: Mapped["User"] = relationship(back_populates="ai_logs")  # noqa: F821
    question: Mapped["Question"] = relationship(back_populates="ai_logs")  # noqa: F821

    def __repr__(self) -> str:
        return (
            f"<AIExplanationLog id={self.id} user={self.user_id} "
            f"question={self.question_id} model={self.model_used!r}>"
        )
