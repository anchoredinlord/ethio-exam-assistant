"""
AILogRepository — stores and retrieves AI explanation records.
"""

import time
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.ai_log import AIExplanationLog


class AILogRepository:

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def save(
        self,
        user_id: int,
        question_id: int,
        session_id: Optional[int],
        prompt_sent: Optional[str],
        response_received: Optional[str],
        model_used: Optional[str],
        tokens_used: Optional[int],
        latency_ms: Optional[int],
    ) -> AIExplanationLog:
        log = AIExplanationLog(
            user_id=user_id,
            question_id=question_id,
            session_id=session_id,
            prompt_sent=prompt_sent,
            response_received=response_received,
            model_used=model_used,
            tokens_used=tokens_used,
            latency_ms=latency_ms,
        )
        self.session.add(log)
        await self.session.flush()
        return log
