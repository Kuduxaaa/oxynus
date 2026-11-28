"""
One entry point to the asset services for routers and MCP tools.
"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.events import EventBus
from app.services.assets.export_service import AssetExportService
from app.services.assets.graph_service import AssetGraphService
from app.services.assets.import_service import AssetImportService
from app.services.assets.inventory_service import AssetInventoryService
from app.services.assets.sync_service import AssetSyncService


class AssetServices:
    """
    The asset services bound to one unit of work.
    """

    def __init__(self, session: AsyncSession, bus: EventBus):
        self.session = session
        self.bus = bus

    @property
    def inventory(self) -> AssetInventoryService:
        """
        List, read, create, review, change and delete.
        """

        return AssetInventoryService(self.session, self.bus)

    @property
    def sync(self) -> AssetSyncService:
        """
        Sync and rebuild from research data.
        """

        return AssetSyncService(self.session, self.bus)

    @property
    def imports(self) -> AssetImportService:
        """
        CSV, JSON and OpenAPI imports.
        """

        return AssetImportService(self.session, self.bus)

    @property
    def exports(self) -> AssetExportService:
        """
        JSON and CSV exports.
        """

        return AssetExportService(self.session, self.bus)

    @property
    def graph(self) -> AssetGraphService:
        """
        Graph views.
        """

        return AssetGraphService(self.session, self.bus)
