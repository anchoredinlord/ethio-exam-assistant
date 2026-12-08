"""
Import all models here so that:
1. Alembic's env.py can import Base and find all tables automatically.
2. SQLAlchemy's relationship resolution works (all models are registered
   before relationships are resolved).
"""

from app.models.base import Base, TimestampMixin
from app.models.user import User
from app.models.subject import Subject
from app.models.topic import Topic
from app.models.question import Question
from app.models.quiz_session import QuizSession
from app.models.user_answer import UserAnswer
from app.models.user_progress import UserProgress
from app.models.ai_log import AIExplanationLog

__all__ = [
    "Base",
    "TimestampMixin",
    "User",
    "Subject",
    "Topic",
    "Question",
    "QuizSession",
    "UserAnswer",
    "UserProgress",
    "AIExplanationLog",
]
