"""
Async PostgreSQL connection setup using SQLAlchemy 2.x.

Key concepts:
- AsyncEngine:  the low-level connection pool. Created once at startup.
- AsyncSessionFactory: a factory that creates individual database sessions.
- get_db():  a FastAPI dependency that yields one session per request,
             commits on success, rolls back on error, and always closes.

Why async?
  FastAPI runs on an async event loop. If we use a synchronous DB driver,
  every database query blocks the entire event loop — no other requests
  can be served while waiting for the DB. asyncpg + SQLAlchemy async fixes this.
"""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

# ── Engine ────────────────────────────────────────────────────────────────────
# pool_size=10 : up to 10 concurrent DB connections
# max_overflow=20 : allow 20 more in bursts
# pool_pre_ping=True : test connections before using them (handles DB restarts)
engine = create_async_engine(
    settings.database_url,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,
    echo=False,  # SQL echo is very noisy; set True temporarily only when debugging queries
)

# ── Session factory ───────────────────────────────────────────────────────────
# expire_on_commit=False : keep ORM objects usable after a commit
#   (important in async code where we often read attributes after committing)
AsyncSessionFactory = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


# ── FastAPI dependency ────────────────────────────────────────────────────────
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Yield a database session for the duration of a single request.

    Usage in a FastAPI route or service:
        async def my_endpoint(db: AsyncSession = Depends(get_db)):
            ...

    The session is committed if no exception is raised.
    If an exception occurs, the transaction is rolled back automatically.
    The session is always closed when the request ends.
    """
    async with AsyncSessionFactory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


# ── Context manager for scripts ───────────────────────────────────────────────
@asynccontextmanager
async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Async context manager for use in scripts and background tasks
    that don't have FastAPI's dependency injection available.

    Usage:
        async with get_db_session() as session:
            result = await session.execute(...)
    """
    async with AsyncSessionFactory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def check_database_connection() -> bool:
    """
    Verify that the database is reachable. Used in the health check endpoint.
    Returns True if connected, False otherwise.
    """
    try:
        async with engine.connect() as conn:
            from sqlalchemy import text
            await conn.execute(text("SELECT 1"))
        logger.info("database_connection_ok")
        return True
    except Exception as exc:
        logger.error("database_connection_failed", error=str(exc))
        return False
