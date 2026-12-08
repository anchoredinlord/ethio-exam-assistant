"""
Alembic environment configuration.

This file:
1. Imports all SQLAlchemy models (via app.models) so Alembic can discover them.
2. Reads the database URL from app.core.config (which reads from .env).
3. Configures both online (actual DB migration) and offline (SQL script generation) modes.

Why DATABASE_URL_SYNC?
  Alembic uses a synchronous connection to run migrations.
  asyncpg is an async driver and cannot be used here.
  We use psycopg2 (the standard sync PostgreSQL driver) only for migrations.
  At runtime, the app uses asyncpg exclusively.
"""

import os
import sys
from logging.config import fileConfig
from pathlib import Path

from alembic import context
from sqlalchemy import engine_from_config, pool

# ── Make the project root importable ─────────────────────────────────────────
# This allows Alembic to find our app package when run from the project root.
PROJECT_ROOT = Path(__file__).resolve().parents[3]  # ethio-exam-assistant/
sys.path.insert(0, str(PROJECT_ROOT))

# ── Import all models so Alembic sees all tables ──────────────────────────────
# This single import registers all eight models with the SQLAlchemy registry.
from app.models import Base  # noqa: E402

# ── Load our settings (reads .env) ───────────────────────────────────────────
from app.core.config import settings  # noqa: E402

# ── Alembic config ────────────────────────────────────────────────────────────
config = context.config

# Override the sqlalchemy.url in alembic.ini with the value from .env
# so we never have to edit alembic.ini with real credentials.
config.set_main_option("sqlalchemy.url", settings.database_url_sync)

# Configure Python logging from alembic.ini
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# This is the metadata object from which Alembic generates migrations.
# It knows about all tables because we imported app.models.Base above.
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """
    Run migrations without connecting to the database.
    Generates a SQL script instead of executing migrations directly.
    Useful for reviewing what will be run before applying to production.
    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """
    Run migrations with a live database connection.
    This is the standard mode used by: alembic upgrade head
    """
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
