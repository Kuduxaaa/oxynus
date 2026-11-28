"""
How a local agent launches Phantom's stdio server on this machine.

The "Connect Claude Code" flow in Settings > Connections builds its
registration command from these facts, so the user never types a path:
the Python interpreter running this backend, the absolute path of
`backend/mcp_server.py`, and the backend's own address (the socket
uvicorn listens on, never the interface's development proxy). A backend
in WSL also reports its distribution, so a Claude Code on the Windows
side can launch the same script through `wsl.exe`.
"""

import os
import sys

from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Tuple

from app.config import BACKEND_DIR


SERVER_SCRIPT = BACKEND_DIR / 'mcp_server.py'

WILDCARD_HOSTS = ('0.0.0.0', '::', '')


@dataclass(frozen=True)
class Launcher:
    """
    The facts of one machine.

    Attributes:
        python: Absolute path of the interpreter running the backend.
        script: Absolute path of `backend/mcp_server.py`.
        base_url: The backend's own origin, e.g. `http://127.0.0.1:8000`.
        platform: `sys.platform` (`win32`, `linux`, `darwin`).
        container: Whether the backend runs in a container, where these
            paths are not the host's.
        wsl_distro: The WSL distribution the backend runs in, or None.
    """

    python:     str
    script:     str
    base_url:   str
    platform:   str
    container:  bool
    wsl_distro: Optional[str] = None


def base_url(server: Optional[Tuple[str, int]], fallback_host: str = '127.0.0.1', fallback_port: int = 8000) -> str:
    """
    The backend's origin from the socket a request arrived on.

    Args:
        server: ASGI `scope['server']` (host, port), or None.
        fallback_host: Host when the socket is unknown or a wildcard.
        fallback_port: Port when the socket is unknown.

    Returns:
        `http://host:port`, with an IPv6 host in brackets.
    """

    host, port = server if server else (fallback_host, fallback_port)
    host = fallback_host if host in WILDCARD_HOSTS else host

    if ':' in host:
        host = f'[{host}]'

    return f'http://{host}:{port}'


def in_container() -> bool:
    """
    Whether this process runs in a Docker or Podman container.
    """

    return Path('/.dockerenv').exists() or Path('/run/.containerenv').exists()


def wsl_distro() -> Optional[str]:
    """
    The WSL distribution this process runs in, or None outside WSL.
    """

    name = (os.environ.get('WSL_DISTRO_NAME') or '').strip()

    if name:
        return name

    try:
        return 'default' if 'microsoft' in Path('/proc/version').read_text(encoding='utf-8').lower() else None

    except OSError:
        return None


def launcher(server: Optional[Tuple[str, int]], api_host: str = '127.0.0.1') -> Launcher:
    """
    The launch facts for a request that arrived on `server`.

    Args:
        server: ASGI `scope['server']`.
        api_host: The configured API host, used for wildcard binds.

    Returns:
        The facts.
    """

    host = api_host if api_host not in WILDCARD_HOSTS else '127.0.0.1'

    return Launcher(
        python     = sys.executable,
        script     = str(SERVER_SCRIPT),
        base_url   = base_url(server, host),
        platform   = sys.platform,
        container  = in_container(),
        wsl_distro = wsl_distro() if sys.platform == 'linux' else None,
    )
