"""
Asset Intelligence use cases (`docs/guides/assets.md`), shared by REST and MCP.

| Module | Concern |
|---|---|
| `access` | Repositories, ownership, cursors and events |
| `writer` / `records` / `edges` / `attributes` | Drafts into deduplicated assets, observations, edges and history |
| `sync_service` / `rebuild` | Inventory derived from flows, targets, scans and findings |
| `inventory_service` / `detail` | List, counts, read, manual entry, review, notes, deletion |
| `import_service` | CSV, JSON and OpenAPI imports with dry run |
| `export_service` | JSON and CSV exports under the export policy |
| `graph_service` | Bounded graph views |
| `views` | API representations |
| `facade` | `AssetServices`, one entry point |
"""

from app.services.assets.access import DELETED_EVENT, SYNCED_EVENT, UPDATED_EVENT
from app.services.assets.export_service import AssetExport
from app.services.assets.facade import AssetServices


__all__ = [
    'DELETED_EVENT',
    'SYNCED_EVENT',
    'UPDATED_EVENT',
    'AssetExport',
    'AssetServices',
]
