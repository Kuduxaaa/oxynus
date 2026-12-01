"""
Shared test fixtures.

Each test gets an isolated application with its own SQLite database, CA
directory and proxy port, so tests never touch the developer's data.
"""

import asyncio
import socket
import subprocess
import sys
import time

from pathlib import Path
from typing import Iterator

import pytest

from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.config import Settings
from app.database import Base, build_engine
from app.main import create_app

import app.models  # noqa: F401


FIXTURES = Path(__file__).parent / 'fixtures'


def free_port() -> int:
    """
    Find a free local TCP port.

    Returns:
        Port number.
    """

    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))

        return sock.getsockname()[1]


async def _create_schema(url: str) -> None:
    """
    Create all tables in a fresh database.

    Args:
        url: Database URL.
    """

    engine = build_engine(url)

    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    await engine.dispose()


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    """
    Isolated settings for one test.
    """

    return Settings(
        DATABASE_URL    = f'sqlite+aiosqlite:///{(tmp_path / "test.db").as_posix()}',
        PROXY_PORT      = free_port(),
        PROXY_CA_DIR    = tmp_path / 'ca',
        CONFIG_KEY_FILE = tmp_path / 'config.key',
        FILES_DIR       = tmp_path / 'files',
        AGENT_APPROVALS = 'allowed',
    )


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    """
    Running application with an isolated database.
    """

    asyncio.run(_create_schema(settings.DATABASE_URL))

    engine = build_engine(settings.DATABASE_URL)
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    with TestClient(create_app(settings, factory)) as test_client:
        yield test_client


@pytest.fixture
def lab_server() -> Iterator[str]:
    """
    Local intentionally vulnerable HTTP server (reflected XSS on ?q=).

    Yields:
        Base URL of the server.
    """

    port = free_port()
    process = subprocess.Popen([sys.executable, str(FIXTURES / 'lab_server.py'), str(port)])

    for _ in range(50):
        try:
            socket.create_connection(('127.0.0.1', port), timeout=0.1).close()
            break

        except OSError:
            time.sleep(0.1)

    try:
        yield f'http://127.0.0.1:{port}'

    finally:
        process.kill()
        process.wait()


@pytest.fixture
def vault(client: TestClient) -> dict:
    """
    A vault scoped to 127.0.0.1.
    """

    response = client.post('/api/v1/vaults', json={'name': 'Lab', 'target_domain': '127.0.0.1'})

    return response.json()
