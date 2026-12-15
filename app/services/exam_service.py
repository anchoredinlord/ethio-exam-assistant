"""
ExamService — exam simulation logic.

Extends QuizService with:
- Timed sessions (default 30 minutes)
- 10 questions per exam
- No feedback during the exam
- Full results + per-question review after submission
- Expired session handling (backend-enforced timer)
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.services.quiz_service import QuizService, SessionResult
from app.repositories.quiz_repository import QuizRepository
from app.repositories.question_repository import QuestionRepository
from app.repositories.subject_repository import SubjectRepository
from app.core.logging import get_logger

logger = get_logger(__name__)

EXAM_QUESTION_COUNT = 10
EXAM_TIME_LIMIT_MINUTES = 30


@dataclass
class ExamReviewItem:
    """One question's result for the post-exam review screen."""
    question_number: int
    question_id: int
    question_text: str
    selected_option: Optional[str]
    selected_text: str
    correct_option: str
    correct_text: str
    is_correct: bool


class ExamService(QuizService):

    async def start_exam(
        self,
        user_id: int,
        subject_name: str,
        difficulty: str = "mixed",
    ):
        """
        Start a timed exam session.
        Returns (session, first_question) same as start_quiz.
        """
        # For mixed difficulty, fetch questions across all levels
        if difficulty == "mixed":
            return await self._start_mixed_exam(user_id, subject_name)

        return await self.start_quiz(
            user_id=user_id,
            subject_name=subject_name,
            difficulty=difficulty,
            question_count=EXAM_QUESTION_COUNT,
            session_type="exam",
            time_limit_minutes=EXAM_TIME_LIMIT_MINUTES,
        )

    async def _start_mixed_exam(self, user_id: int, subject_name: str):
        """
        Fetch a balanced mix of easy/medium/hard questions for the exam.
        Distribution: 3 easy + 4 medium + 3 hard = 10 questions.
        Falls back to whatever is available if counts are low.
        """
        subject = await self.subject_repo.get_by_name(subject_name)
        if subject is None:
            raise ValueError(f"Subject '{subject_name}' not found")

        # Abandon any existing active session
        from app.repositories.quiz_repository import QuizRepository
        existing = await self.quiz_repo.get_active_session(user_id)
        if existing:
            await self.quiz_repo.abandon_session(existing)

        question_ids = []

        # Fetch questions per difficulty level
        distribution = [("easy", 3), ("medium", 4), ("hard", 3)]
        for diff, count in distribution:
            available = await self.question_repo.count_available(subject.id, diff)
            if available > 0:
                questions = await self.question_repo.get_random_questions(
                    subject_id=subject.id,
                    difficulty=diff,
                    count=min(count, available),
                    exclude_ids=question_ids,
                )
                question_ids.extend(q.id for q in questions)

        if not question_ids:
            raise ValueError(f"No verified questions available for {subject_name}")

        # Shuffle the combined list
        import random
        random.shuffle(question_ids)

        # Create the session
        quiz_session = await self.quiz_repo.create_session(
            user_id=user_id,
            subject_id=subject.id,
            difficulty="mixed",
            question_ids=question_ids,
            session_type="exam",
            time_limit_minutes=EXAM_TIME_LIMIT_MINUTES,
        )

        # Return first question
        first_question = await self.question_repo.get_by_id(question_ids[0])
        return quiz_session, first_question

    async def check_expired(self, session_id: int) -> bool:
        """
        Check if a timed exam has expired.
        If expired, marks the session and returns True.
        """
        session = await self.quiz_repo.get_session(session_id)
        if session is None:
            return False
        if session.status != "active":
            return False
        if session.expires_at is None:
            return False

        now = datetime.now(timezone.utc)
        if now > session.expires_at:
            session.status = "expired"
            await self.session.flush()
            logger.info("exam_session_expired", session_id=session_id)
            return True

        return False

    def get_time_remaining(self, session) -> Optional[str]:
        """Return a human-readable time remaining string, e.g. '23 min 45 sec'."""
        if session.expires_at is None:
            return None
        now = datetime.now(timezone.utc)
        remaining = session.expires_at - now
        if remaining.total_seconds() <= 0:
            return "0 min 0 sec"
        total_seconds = int(remaining.total_seconds())
        minutes = total_seconds // 60
        seconds = total_seconds % 60
        return f"{minutes} min {seconds} sec"

    async def get_exam_review(self, session_id: int) -> list[ExamReviewItem]:
        """
        Build the per-question review for the post-exam results screen.
        Returns one ExamReviewItem per question in the session.
        """
        session = await self.quiz_repo.get_session(session_id)
        if session is None:
            return []

        answers = await self.quiz_repo.get_session_answers(session_id)
        answer_map = {a.question_id: a for a in answers}

        review_items = []
        for i, q_id in enumerate(session.question_ids, start=1):
            question = await self.question_repo.get_by_id(q_id)
            if question is None:
                continue

            user_answer = answer_map.get(q_id)
            selected = user_answer.selected_option if user_answer else None
            is_correct = user_answer.is_correct if user_answer else False

            review_items.append(ExamReviewItem(
                question_number=i,
                question_id=question.id,
                question_text=question.question_text,
                selected_option=selected,
                selected_text=question.get_option_text(selected) if selected else "Not answered",
                correct_option=question.correct_option,
                correct_text=question.get_option_text(question.correct_option),
                is_correct=bool(is_correct),
            ))

        return review_items
