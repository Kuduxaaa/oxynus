"""
Read-only MCP resources.

`catalog` declares the workstation resources, `bridge` the Bridge inbox,
`skills` the skill library;
`registry` holds the registration plumbing shared by them.
"""

from app.mcp.resources import bridge, catalog, skills
from app.mcp.toolkit import Toolkit


def register_resources(toolkit: Toolkit) -> None:
    """
    Register every resource.

    Args:
        toolkit: Tool registry bound to the runtime.
    """

    catalog.register(toolkit)
    bridge.register(toolkit)
    skills.register(toolkit)
