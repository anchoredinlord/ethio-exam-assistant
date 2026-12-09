"""
UserService — business logic for user registration and profile management.

Handlers call this service. The service uses repositories for DB access.
"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.core.logging import get_logger

logger = get_logger(__name__)


class UserService:

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repo = UserRepository(session)

    async def register_or_login(
        self,
        telegram_id: int,
        username: str | None,
        first_name: str | None,
        last_name: str | None,
    ) -> tuple[User, bool]:
        """
        Called on every /start.

        Returns (user, is_new_user).
        The session is committed by FastAPI's get_db() dependency after the
        handler returns — we just flush inside the repository.
        """
        user, is_new = await self.repo.get_or_create(
            telegram_id=telegram_id,
            username=username,
            first_name=first_name,
            last_name=last_name,
        )

        if is_new:
            logger.info(
                "new_user_registered",
                telegram_id=telegram_id,
                name=user.display_name,
            )
        else:
            logger.debug("returning_user", telegram_id=telegram_id)

        return user, is_new
