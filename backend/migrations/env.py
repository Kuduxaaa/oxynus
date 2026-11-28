"""
Alembic environment.

The database URL comes from application settings (DATABASE_URL), never from
alembic.ini, so migrations always target the same database as the API.
SQLite uses batch mode so ALTER TABLE operations work there too.
"""

import asyncio

from logging.config import fileConfig
from typing import Any

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import create_async_engine

from app.config import settings
from app.database import Base

import app.models  # noqa: F401


config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata

RETIRED_TABLES = frozenset({'notes', 'assets'})
"""
Tables an earlier migration created that no model maps any more. They are
kept in existing databases (migrations are additive) and ignored when
comparing the models with the database. `notes` was an early draft that
`research_notes` replaced (docs/guides/notes.md); `assets` was a target-scoped
draft that `research_assets` superseded (docs/guides/assets.md).
"""


def include_object(object: Any, name: str, type_: str, reflected: bool, compare_to: Any) -> bool:
    """
    Leave retired tables and their indexes out of autogenerate and check.

    Returns:
        False for a retired table or an index of one.
    """

    if type_ == 'table':
        return name not in RETIRED_TABLES

    table = getattr(object, 'table', None)

    return table is None or table.name not in RETIRED_TABLES


def run_migrations_offline() -> None:
    """
    Emit migration SQL without connecting to a database.
    """

    context.configure(
        url             = settings.DATABASE_URL,
        target_metadata = target_metadata,
        include_object  = include_object,
        literal_binds   = True,
        render_as_batch = True,
        dialect_opts    = {'paramstyle': 'named'},
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    """
    Run migrations on an open connection.

    Args:
        connection: Synchronous connection facade.
    """

    context.configure(
        connection      = connection,
        target_metadata = target_metadata,
        include_object  = include_object,
        render_as_batch = connection.dialect.name == 'sqlite',
    )

    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """
    Connect with the async engine and run migrations.
    """

    engine = create_async_engine(settings.DATABASE_URL, poolclass=pool.NullPool)

    async with engine.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await engine.dispose()


def run_migrations_online() -> None:
    """
    Run migrations against the configured database.
    """

    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()

else:
    run_migrations_online()
