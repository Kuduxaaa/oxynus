"""
The skill services of one unit of work.

Routers and MCP tools take this facade, so both interfaces build the same
services the same way.
"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.events import EventBus
from app.services.skills.change_service import SkillChangeService
from app.services.skills.content_service import SkillContentService
from app.services.skills.registry_service import SkillRegistryService
from app.services.skills.suggest_service import SkillSuggestService
from app.services.skills.transfer_service import SkillTransferService
from app.services.skills.version_service import SkillVersionService


class SkillServices:
    """
    The skill registry bound to one session.

    Attributes:
        session: Database session of the unit of work.
        bus: Event bus for change announcements.
    """

    def __init__(self, session: AsyncSession, bus: EventBus):
        self.session = session
        self.bus = bus

    @property
    def registry(self) -> SkillRegistryService:
        """
        Discovery, search, categories and reading one skill.
        """

        return SkillRegistryService(self.session, self.bus)

    @property
    def changes(self) -> SkillChangeService:
        """
        Create, save, copy, enable, disable and delete (user only).
        """

        return SkillChangeService(self.session, self.bus)

    @property
    def versions(self) -> SkillVersionService:
        """
        History, one version, diff and restore.
        """

        return SkillVersionService(self.session, self.bus)

    @property
    def transfer(self) -> SkillTransferService:
        """
        Validate, import and export `SKILL.md`.
        """

        return SkillTransferService(self.session, self.bus)

    @property
    def content(self) -> SkillContentService:
        """
        Disclosure under a budget and usage.
        """

        return SkillContentService(self.session, self.bus)

    @property
    def suggestions(self) -> SkillSuggestService:
        """
        Skills ranked for a workspace context, metadata only.
        """

        return SkillSuggestService(self.session, self.bus)
