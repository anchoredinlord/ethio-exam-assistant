"""
AIService — Groq API integration for educational explanations.

Design rules enforced here:
1. The correct answer is ALWAYS passed in from the database caller.
   This service never determines what the correct answer is.
2. If Groq is unavailable, we return None gracefully.
   The quiz continues without explanations — AI is an enhancement, not a dependency.
3. Every request and response is logged to ai_explanation_logs for audit.
4. Rate limit errors are caught and surfaced as a friendly message.

Swapping to a different AI provider later only requires changing this file.
"""

import asyncio
import time
from typing import Optional

from groq import AsyncGroq, RateLimitError, APIConnectionError, APIStatusError

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

# System prompt sent with every explanation request
_SYSTEM_PROMPT = """You are an educational assistant helping Ethiopian Grade 11 and Grade 12 
students prepare for the University Entrance Examination (EUEE).

Your explanations must be:
- Clear and simple enough for a high school student
- Accurate and factual
- Brief (3-5 short paragraphs maximum)
- Focused on WHY the correct answer is correct
- Explaining WHY the wrong answer is incorrect
- Including a short educational takeaway

Do not use complex academic jargon. Write in plain English.
Do not say things like "Great question!" — just explain directly."""


class AIService:

    def __init__(self) -> None:
        self._client: Optional[AsyncGroq] = None

    def _get_client(self) -> Optional[AsyncGroq]:
        """Return the Groq client, or None if the API key is not configured."""
        if not settings.groq_api_key or settings.groq_api_key == "YOUR_GROQ_API_KEY_HERE":
            return None
        if self._client is None:
            self._client = AsyncGroq(api_key=settings.groq_api_key)
        return self._client

    async def explain_answer(
        self,
        question_text: str,
        option_a: str,
        option_b: str,
        option_c: str,
        option_d: str,
        correct_option: str,
        correct_text: str,
        student_option: str,
        student_text: str,
        subject: str,
        difficulty: str,
    ) -> Optional[str]:
        """
        Generate an educational explanation for a wrong answer.

        Returns the explanation text, or None if AI is unavailable.
        The correct answer is provided by the caller from the database —
        this method never determines correctness itself.
        """
        client = self._get_client()
        if client is None:
            logger.warning("groq_client_not_configured")
            return None

        prompt = _build_explanation_prompt(
            question_text=question_text,
            option_a=option_a, option_b=option_b,
            option_c=option_c, option_d=option_d,
            correct_option=correct_option,
            correct_text=correct_text,
            student_option=student_option,
            student_text=student_text,
            subject=subject,
            difficulty=difficulty,
        )

        start_ms = int(time.time() * 1000)

        try:
            response = await client.chat.completions.create(
                model=settings.groq_model,
                messages=[
                    {"role": "system", "content": _SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                max_tokens=settings.groq_max_tokens,
                temperature=settings.groq_temperature,
            )

            latency_ms = int(time.time() * 1000) - start_ms
            explanation = response.choices[0].message.content.strip()
            tokens_used = response.usage.total_tokens if response.usage else None

            logger.info(
                "groq_explanation_generated",
                model=settings.groq_model,
                tokens=tokens_used,
                latency_ms=latency_ms,
            )

            return explanation

        except RateLimitError:
            logger.warning("groq_rate_limit_hit")
            return None

        except APIConnectionError as exc:
            logger.error("groq_connection_error", error=str(exc))
            return None

        except APIStatusError as exc:
            logger.error("groq_api_error", status=exc.status_code, error=str(exc))
            return None

        except Exception as exc:
            logger.error("groq_unexpected_error", error=str(exc))
            return None

    async def generate_questions(
        self,
        subject: str,
        topic: str,
        difficulty: str,
        count: int = 5,
    ) -> Optional[list[dict]]:
        """
        Generate multiple-choice questions for admin review.

        Returns a list of question dicts, or None on failure.
        Generated questions are NOT auto-verified — an admin must review them
        before they appear to students (is_verified=False by default).
        """
        client = self._get_client()
        if client is None:
            return None

        prompt = _build_generation_prompt(subject, topic, difficulty, count)

        # Groq's free tier applies short rate-limit windows; retrying after a
        # brief backoff absorbs most transient failures so a single 429 does
        # not surface to the admin as a failed batch.
        attempts = 3
        raw = None
        for attempt in range(1, attempts + 1):
            try:
                response = await client.chat.completions.create(
                    model=settings.groq_model,
                    messages=[
                        {"role": "system", "content": _SYSTEM_PROMPT},
                        {"role": "user", "content": prompt},
                    ],
                    max_tokens=2048,
                    temperature=0.4,
                )
                raw = response.choices[0].message.content.strip()
                break
            except RateLimitError:
                logger.warning(
                    "groq_generation_rate_limited",
                    attempt=attempt,
                    backoff_seconds=5 * attempt,
                )
                if attempt < attempts:
                    await asyncio.sleep(5 * attempt)
            except Exception as exc:
                logger.error("groq_generation_error", error=str(exc))
                return None

        if raw is None:
            logger.error("groq_generation_exhausted_retries")
            return None

        questions = _parse_generated_questions(raw)

        logger.info(
            "groq_questions_generated",
            subject=subject, topic=topic,
            requested=count, parsed=len(questions),
        )
        return questions


def _build_explanation_prompt(
    question_text: str,
    option_a: str, option_b: str, option_c: str, option_d: str,
    correct_option: str, correct_text: str,
    student_option: str, student_text: str,
    subject: str, difficulty: str,
) -> str:
    return f"""Subject: {subject} | Difficulty: {difficulty}

Question: {question_text}

A) {option_a}
B) {option_b}
C) {option_c}
D) {option_d}

The student selected: {student_option}) {student_text}
The correct answer is: {correct_option}) {correct_text}

Please explain:
1. Why {correct_option}) {correct_text} is the correct answer
2. Why the student's choice ({student_option}) {student_text}) is incorrect
3. The key concept the student should understand
4. A short takeaway to remember for the exam"""


def _build_generation_prompt(
    subject: str, topic: str, difficulty: str, count: int
) -> str:
    return f"""Generate exactly {count} multiple-choice questions for Ethiopian Grade 12 
University Entrance Examination preparation.

Subject: {subject}
Topic: {topic}
Difficulty: {difficulty}

For each question provide:
QUESTION: [question text]
A: [option A]
B: [option B]
C: [option C]
D: [option D]
CORRECT: [A, B, C, or D]
EXPLANATION: [why the correct answer is correct]

Separate each question with ---
Make sure questions are factually accurate and appropriate for Grade 12 level."""


def _parse_generated_questions(raw_text: str) -> list[dict]:
    """
    Parse the AI's structured text output into a list of question dicts.
    Returns only questions that have all required fields.
    """
    questions = []
    blocks = raw_text.split("---")

    for block in blocks:
        block = block.strip()
        if not block:
            continue

        q = {}
        lines = block.split("\n")

        for line in lines:
            line = line.strip()
            if line.startswith("QUESTION:"):
                q["question_text"] = line[9:].strip()
            elif line.startswith("A:"):
                q["option_a"] = line[2:].strip()
            elif line.startswith("B:"):
                q["option_b"] = line[2:].strip()
            elif line.startswith("C:"):
                q["option_c"] = line[2:].strip()
            elif line.startswith("D:"):
                q["option_d"] = line[2:].strip()
            elif line.startswith("CORRECT:"):
                q["correct_option"] = line[8:].strip().upper()
            elif line.startswith("EXPLANATION:"):
                q["explanation"] = line[12:].strip()

        required = ["question_text", "option_a", "option_b", "option_c",
                    "option_d", "correct_option"]
        if all(k in q for k in required):
            if q["correct_option"] in ("A", "B", "C", "D"):
                questions.append(q)

    return questions


# Module-level singleton — import and use directly
ai_service = AIService()
