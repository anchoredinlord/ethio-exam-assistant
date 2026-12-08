"""
User model.

Stores every student who has interacted with the bot.
The telegram_id is the unique identifier we receive from every Telegram update —
it's how we link Telegram messages to our internal user records.
"""

from sqlalchemy import BigInteger, Boolean, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin


class User(Base, TimestampMixin):
    __tablename__ = "users"

    # Internal auto-incrementing primary key
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)

    # Telegram's own user identifier — unique across all Telegram users
    telegram_id: Mapped[int] = mapped_column(
        BigInteger, unique=True, nullable=False, index=True
    )

    # Telegram @username — not all users have one, so nullable
    username: Mapped[str | None] = mapped_column(String(64), nullable=True)

    # From Telegram's User object
    first_name: Mapped[str | None] = mapped_column(String(64), nullable=True)
    last_name: Mapped[str | None] = mapped_column(String(64), nullable=True)

    # Soft-disable a user without deleting their history
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Admin flag — grants access to question management commands
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # ── Relationships ──────────────────────────────────────────
    quiz_sessions: Mapped[list["QuizSession"]] = relationship(  # noqa: F821
        back_populates="user", lazy="select"
    )
    user_answers: Mapped[list["UserAnswer"]] = relationship(  # noqa: F821
        back_populates="user", lazy="select"
    )
    progress_records: Mapped[list["UserProgress"]] = relationship(  # noqa: F821
        back_populates="user", lazy="select"
    )
    ai_logs: Mapped[list["AIExplanationLog"]] = relationship(  # noqa: F821
        back_populates="user", lazy="select"
    )

    @property
    def display_name(self) -> str:
        """Return the best available name for display in messages."""
        if self.first_name:
            return self.first_name
        if self.username:
            return f"@{self.username}"
        return f"User {self.telegram_id}"

    def __repr__(self) -> str:
        return f"<User id={self.id} telegram_id={self.telegram_id} name={self.display_name!r}>"
