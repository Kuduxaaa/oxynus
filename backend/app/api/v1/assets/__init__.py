"""
Asset Intelligence endpoints (`docs/guides/assets.md`).

The transfer routes (sync, rebuild, import, export, graph) and the
saved graph views and snapshots come first,
so their static paths are never read as an asset id.
"""

from app.api.v1.assets import graph_views, inventory, providers, recheck, transfer


routers = (transfer.router, recheck.router, graph_views.router, providers.router, inventory.router)
