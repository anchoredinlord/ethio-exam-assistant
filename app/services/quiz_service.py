"""
QuizService — the core quiz engine.

Responsibilities:
- Start a new quiz session (fetch questions, create session record)
- Process an answer (validate, record, advance)
- Complete a session (calculate results, update progress)
- Retrieve the current question for display

This service is called by the quiz handler. It never touches Telegram —
it only works with the database and returns data the handler uses to
build the bot reply.
"""

from dataclasses import dataclass
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.question import Question
from app.models.quiz_session import QuizSession
from app.repositories.question_repository import QuestionRepository
from app.repositories.quiz_repository import QuizRepository
from app.repositories.progress_repository import ProgressRepository
from app.repositories.subject_repository import SubjectRepository
from app.core.logging import get_logger

logger = get_logger(__name__)

DEFAULT_QUESTION_COUNT = 5


@dataclass
class AnswerResult:
    """Returned by process_answer() to tell the handler what happened."""
    is_correct: bool
    correct_option: str
    correct_text: str
    selected_option: str
    selected_text: str
    is_last_question: bool
    session_id: int
    question_id: int


@dataclass
class SessionResult:
    """Returned by complete_session() for the results screen."""
    total: int
    correct: int
    incorrect: int
    percentage: float
    subject_name: str
    difficulty: str
    session_id: int


class QuizService:

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.question_repo = QuestionRepository(session)
        self.quiz_repo = QuizRepository(session)
        self.progress_repo = ProgressRepository(session)
        self.subject_repo = SubjectRepository(session)

    async def start_quiz(
        self,
        user_id: int,
        subject_name: str,
        difficulty: str,
        question_count: int = DEFAULT_QUESTION_COUNT,
        session_type: str = "practice",
        time_limit_minutes: int | None = None,
    ) -> tuple[QuizSession, Question]:
        """
        Create a new quiz session and return (session, first_question).

        Steps:
        1. Find the subject by name.
        2. Check enough questions exist.
        3. Abandon any existing active session.
        4. Fetch random questions.
        5. Create the session with the question ID list.
        6. Return the session and first question.
        """
        # 1. Get subject
        subject = await self.subject_repo.get_by_name(subject_name)
        if subject is None:
            raise ValueError(f"Subject '{subject_name}' not found")

        # 2. Check question availability
        available = await self.question_repo.count_available(subject.id, difficulty)
        if available == 0:
            raise ValueError(
                f"No verified questions available for {subject_name} / {difficulty}"
            )

        # Use however many are available if less than requested
        actual_count = min(question_count, available)

        # 3. Abandon any existing active session
        existing = await self.quiz_repo.get_active_session(user_id)
        if existing:
            await self.quiz_repo.abandon_session(existing)
            logger.info("previous_session_abandoned", session_id=existing.id)

        # 4. Fetch random questions
        questions = await self.question_repo.get_random_questions(
            subject_id=subject.id,
            difficulty=difficulty,
            count=actual_count,
        )

        question_ids = [q.id for q in questions]

        # 5. Create session
        quiz_session = await self.quiz_repo.create_session(
            user_id=user_id,
            subject_id=subject.id,
            difficulty=difficulty,
            question_ids=question_ids,
            session_type=session_type,
            time_limit_minutes=time_limit_minutes,
        )

        # 6. Return session + first question
        first_question = questions[0]
        logger.info(
            "quiz_started",
            user_id=user_id,
            session_id=quiz_session.id,
            subject=subject_name,
            difficulty=difficulty,
            count=actual_count,
        )
        return quiz_session, first_question

    async def get_current_question(
        self, session_id: int
    ) -> tuple[QuizSession, Optional[Question]]:
        """
        Return (session, current_question).
        current_question is None if the session is complete.
        """
        quiz_session = await self.quiz_repo.get_session(session_id)
        if quiz_session is None:
            raise ValueError(f"Session {session_id} not found")

        question_id = quiz_session.current_question_id
        if question_id is None:
            return quiz_session, None

        question = await self.question_repo.get_by_id(question_id)
        return quiz_session, question

    async def process_answer(
        self,
        session_id: int,
        user_id: int,
        selected_option: str,
    ) -> AnswerResult:
        """
        Validate and record an answer. Return the result.

        The correct answer comes exclusively from the database.
        The AI is never consulted for scoring.
        """
        quiz_session = await self.quiz_repo.get_session(session_id)
        if quiz_session is None:
            raise ValueError(f"Session {session_id} not found")

        question_id = quiz_session.current_question_id
        if question_id is None:
            raise ValueError("No current question — session may already be complete")

        question = await self.question_repo.get_by_id(question_id)
        if question is None:
            raise ValueError(f"Question {question_id} not found")

        # Compare against the DB answer — never the AI
        is_correct = selected_option.upper() == question.correct_option.upper()

        # Record the answer
        await self.quiz_repo.save_answer(
            session_id=session_id,
            user_id=user_id,
            question_id=question_id,
            selected_option=selected_option.upper(),
            is_correct=is_correct,
        )

        # Advance the session pointer
        await self.quiz_repo.advance_question(quiz_session, is_correct)

        # Check if this was the last question
        is_last = quiz_session.current_question_index >= quiz_session.total_questions

        logger.info(
            "answer_processed",
            session_id=session_id,
            question_id=question_id,
            selected=selected_option,
            correct=question.correct_option,
            is_correct=is_correct,
        )

        return AnswerResult(
            is_correct=is_correct,
            correct_option=question.correct_option,
            correct_text=question.get_option_text(question.correct_option),
            selected_option=selected_option.upper(),
            selected_text=question.get_option_text(selected_option),
            is_last_question=is_last,
            session_id=session_id,
            question_id=question_id,
        )

    async def complete_session(self, session_id: int) -> SessionResult:
        """
        Mark the session complete, update progress, and return the results.
        Called when the last question is answered.
        """
        quiz_session = await self.quiz_repo.get_session(session_id)
        if quiz_session is None:
            raise ValueError(f"Session {session_id} not found")

        await self.quiz_repo.complete_session(quiz_session)

        # Update the progress summary table
        await self.progress_repo.update_after_session(
            user_id=quiz_session.user_id,
            subject_id=quiz_session.subject_id,
            questions_attempted=quiz_session.total_questions,
            questions_correct=quiz_session.score,
            session_score_pct=quiz_session.score_percentage,
        )

        # Get subject name for the results screen
        subject = await self.subject_repo.get_by_id(quiz_session.subject_id)
        subject_name = subject.name if subject else "Unknown"

        return SessionResult(
            total=quiz_session.total_questions,
            correct=quiz_session.score,
            incorrect=quiz_session.total_questions - quiz_session.score,
            percentage=quiz_session.score_percentage,
            subject_name=subject_name,
            difficulty=quiz_session.difficulty,
            session_id=session_id,
        )
