import os
import sys
from pathlib import Path

from alembic import context
from sqlalchemy import engine_from_config, pool

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import get_settings
from app.db.base import Base
from app.db import models  # noqa: F401

config = context.config

target_metadata = Base.metadata


_INI_DEFAULT_URL = "sqlite:///./fasting_drink_research.db"


def get_database_url() -> str:
    """Resolve DB URL: explicit Config override, DATABASE_URL env, ini, then app settings."""
    cfg_url = config.get_main_option("sqlalchemy.url")
    if cfg_url and cfg_url != _INI_DEFAULT_URL and not cfg_url.startswith("driver://"):
        return cfg_url
    env_url = os.environ.get("DATABASE_URL")
    if env_url:
        return env_url
    if cfg_url and not cfg_url.startswith("driver://"):
        return cfg_url
    return get_settings().database_url


def run_migrations_offline() -> None:
    url = get_database_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    section = config.get_section(config.config_ini_section, {}) or {}
    section["sqlalchemy.url"] = get_database_url()
    connectable = engine_from_config(
        section,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
