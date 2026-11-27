"""
Workstation settings schemas.
"""

from typing import Optional

from pydantic import BaseModel, ConfigDict

from app.core.redaction.policy import ExportMode, McpMode
from app.schemas.common import Schema


class McpRedactionPolicy(Schema):
    """
    What agents connected over MCP receive.

    Attributes:
        mode: 'redact' masks credentials in every result that can carry
            captured data; 'reveal' returns data as stored.
        allow_reveal_argument: Tools that return captured data accept
            `reveal_secrets: true` for one call. Off by default.
    """

    mode:                  McpMode = 'redact'
    allow_reveal_argument: bool = False


class ExportRedactionPolicy(Schema):
    """
    What server-side exports and downloads contain.

    Attributes:
        mode: 'redact' always masks, 'reveal' exports as stored, 'ask'
            requires the user's choice for each export.
    """

    mode: ExportMode = 'redact'


class RedactionSettings(BaseModel):
    """
    Both redaction policies, as returned by the API.
    """

    model_config = ConfigDict(extra='forbid')

    mcp:    McpRedactionPolicy
    export: ExportRedactionPolicy


class RedactionSettingsUpdate(Schema):
    """
    New redaction policies; an omitted policy keeps its value.
    """

    mcp:    Optional[McpRedactionPolicy] = None
    export: Optional[ExportRedactionPolicy] = None
