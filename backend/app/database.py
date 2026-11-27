"""
Database engine and session management.

Exposes a single async engine, a session factory, and the declarative `Base`
that every model inherits from. SQLite connections get foreign keys enabled so
cascade rules behave the same as on PostgreSQL.
"""

from typing import AsyncIterator

from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import declarative_base

from app.config import settings


Base = declarative_base()


def build_engine(url: str, echo: bool = False) -> AsyncEngine:
    """
    Create an async SQLAlchemy engine for the given URL.

    Args:
        url: SQLAlchemy async database URL.
        echo: Log every SQL statement.

    Returns:
        Configured AsyncEngine.
    """

    engine = create_async_engine(url, echo=echo, future=True)

    if engine.dialect.name == 'sqlite':
        event.listen(engine.sync_engine, 'connect', _enable_sqlite_foreign_keys)

    return engine


def _enable_sqlite_foreign_keys(dbapi_connection, _record) -> None:
    """
    Turn on foreign key enforcement for a new SQLite connection.

    Args:
        dbapi_connection: Raw DB-API connection.
        _record: Connection pool record (unused).
    """

    cursor = dbapi_connection.cursor()
    cursor.execute('PRAGMA foreign_keys=ON')
    cursor.close()


engine = build_engine(settings.DATABASE_URL, echo=settings.DEBUG)

SessionFactory = async_sessionmaker(
    engine,
    class_           = AsyncSession,
    expire_on_commit = False,
)


async def get_session() -> AsyncIterator[AsyncSession]:
    """
    Yield a database session scoped to one request.

    Yields:
        AsyncSession bound to the application engine.
    """

    async with SessionFactory() as session:
        yield session
