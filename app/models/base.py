"""
SQLAlchemy declarative base and shared mixins.

All models inherit from Base (for the ORM registry) and TimestampMixin
(for automatic created_at / updated_at columns).
"""

from datetime import datetime, timezone

from sqlalchemy import DateTime, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """
    The declarative base class.
    Every model must inherit from this so SQLAlchemy knows about it
    and Alembic can discover it for migrations.
    """
    pass


class TimestampMixin:
    """
    Adds created_at and updated_at columns to any model.

    created_at: set once when the row is inserted.
    updated_at: automatically updated whenever the row changes.

    Both are stored in UTC with timezone information.
    """

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
