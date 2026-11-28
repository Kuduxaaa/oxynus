"""
Schemas of the MCP server switch and the local launch facts
(`GET` / `PUT /settings/mcp`).
"""

from typing import Optional

from pydantic import BaseModel

from app.schemas.common import Schema


class McpSwitchUpdate(Schema):
    """
    Turn MCP on or off.
    """

    enabled: bool


class LauncherRead(BaseModel):
    """
    How a local agent launches `backend/mcp_server.py` on this machine.
    """

    python:     str
    script:     str
    base_url:   str
    platform:   str
    container:  bool
    wsl_distro: Optional[str] = None


class McpSwitchRead(BaseModel):
    """
    The switch and the launch facts.
    """

    enabled:  bool
    launcher: LauncherRead
