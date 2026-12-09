"""
UserRepository — all database operations for the User model.

Services call these methods instead of writing SQLAlchemy queries directly.
Every method receives a session injected by FastAPI's Depends(get_db).
"""

from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.core.logging import get_logger

logger = get_logger(__name__)


class UserRepository:

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_telegram_id(self, telegram_id: int) -> Optional[User]:
        """Return the User row for a given Telegram user ID, or None."""
        result = await self.session.execute(
            select(User).where(User.telegram_id == telegram_id)
        )
        return result.scalar_one_or_none()

    async def create(
        self,
        telegram_id: int,
        username: Optional[str] = None,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None,
        is_admin: bool = False,
    ) -> User:
        """Insert a new User row and return it."""
        user = User(
            telegram_id=telegram_id,
            username=username,
            first_name=first_name,
            last_name=last_name,
            is_admin=is_admin,
        )
        self.session.add(user)
        await self.session.flush()   # assigns user.id without committing
        logger.info("user_created", telegram_id=telegram_id, user_id=user.id)
        return user

    async def get_or_create(
        self,
        telegram_id: int,
        username: Optional[str] = None,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None,
    ) -> tuple[User, bool]:
        """
        Return (user, created).
        created=True  means this is their first interaction with the bot.
        created=False means they already have an account.

        Also updates name fields if they changed since last seen.
        """
        from app.core.config import settings

        user = await self.get_by_telegram_id(telegram_id)

        if user is None:
            is_admin = telegram_id in settings.admin_ids
            user = await self.create(
                telegram_id=telegram_id,
                username=username,
                first_name=first_name,
                last_name=last_name,
                is_admin=is_admin,
            )
            return user, True

        # Update name fields in case the user changed them on Telegram
        changed = False
        if username and user.username != username:
            user.username = username
            changed = True
        if first_name and user.first_name != first_name:
            user.first_name = first_name
            changed = True
        if last_name and user.last_name != last_name:
            user.last_name = last_name
            changed = True
        if changed:
            await self.session.flush()

        return user, False

    async def set_active(self, user_id: int, active: bool) -> None:
        """Enable or disable a user account."""
        user = await self.session.get(User, user_id)
        if user:
            user.is_active = active
            await self.session.flush()
