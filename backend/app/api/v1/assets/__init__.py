"""
Asset Intelligence endpoints (`docs/guides/assets.md`).

The transfer routes (sync, rebuild, import, export, graph) come first,
so their static paths are never read as an asset id.
"""

from app.api.v1.assets import inventory, transfer


routers = (transfer.router, inventory.router)
