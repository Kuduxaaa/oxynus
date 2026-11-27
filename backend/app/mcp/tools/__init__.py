"""
MCP tool groups.

Each module registers the tools of one area; together they cover every
operation of the REST API.
"""

from app.mcp.toolkit import Toolkit
from app.mcp.tools import (
    findings,
    flows,
    intercept,
    payload_collections,
    payload_items,
    payload_transfer,
    proxy,
    scans,
    signatures,
    system,
    vaults,
)


GROUPS = (
    system,
    vaults,
    findings,
    scans,
    signatures,
    proxy,
    flows,
    intercept,
    payload_collections,
    payload_items,
    payload_transfer,
)


def register_all(toolkit: Toolkit) -> None:
    """
    Register every tool group.

    Args:
        toolkit: Tool registry bound to the runtime.
    """

    for group in GROUPS:
        group.register(toolkit)
