"""
Read-only MCP resources.

`catalog` declares the resources; `registry` holds the registration
plumbing shared by them.
"""

from app.mcp.resources import catalog
from app.mcp.toolkit import Toolkit


def register_resources(toolkit: Toolkit) -> None:
    """
    Register every resource.

    Args:
        toolkit: Tool registry bound to the runtime.
    """

    catalog.register(toolkit)
