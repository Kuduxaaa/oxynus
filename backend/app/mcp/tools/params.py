"""
Parameter types shared by the MCP tools.

Each alias carries the description the agent sees in the input schema.
"""

from typing import Annotated

from pydantic import Field


VaultId = Annotated[int, Field(description='Vault id (from vault_list).')]

TargetId = Annotated[int, Field(description='Target id within the vault (from target_list).')]

FindingId = Annotated[int, Field(description='Finding id within the vault (from finding_list).')]

ScanId = Annotated[int, Field(description='Scan id within the vault (from scan_list or scan_start).')]

SignaturePk = Annotated[int, Field(description='Numeric signature primary key `id` (not the template id string).')]

FlowId = Annotated[int, Field(description='Flow id within the vault (from flow_list).')]

ItemId = Annotated[int, Field(description='Held intercept item id (from intercept_list).')]

BodyChars = Annotated[int, Field(
    ge          = 0,
    le          = 1_000_000,
    description = 'Maximum characters of each body `content` to return; longer content is cut and flagged '
                  '`clipped`. Use flow_body to fetch the exact bytes.',
)]
