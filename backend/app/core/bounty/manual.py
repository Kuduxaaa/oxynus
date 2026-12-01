"""
Private engagements (`docs/guides/programs.md`): programs kept by hand,
with a manual authorization record and a scope file, under one local
account. There is no platform to read, so every provider call refuses
with `manual` and the engagement is edited instead.
"""

from typing import List, Optional

from app.core.bounty.types import ProgramPage, ProviderError, ProviderIdentity, ProviderProgram, ProviderReport, ProviderScope


MESSAGE = 'Private engagements are kept by hand; edit the engagement to change its scope or rules'


class ManualProvider:
    """
    The stand-in provider of private engagements.
    """

    name = 'manual'

    capabilities = ('manual',)

    def __init__(self, username: str, token: str, transport=None, sleep=None):
        self.drift: set = set()
        self.partial = None

    async def close(self) -> None:
        return None

    def refuse(self) -> ProviderError:
        return ProviderError('manual', MESSAGE)

    async def identity(self) -> ProviderIdentity:
        return ProviderIdentity(username='local')

    async def programs(self, page: Optional[str] = None) -> ProgramPage:
        raise self.refuse()

    async def all_programs(self) -> List[ProviderProgram]:
        raise self.refuse()

    async def program(self, handle: str) -> ProviderProgram:
        raise self.refuse()

    async def scopes(self, handle: str) -> List[ProviderScope]:
        raise self.refuse()

    async def reports(self) -> List[ProviderReport]:
        raise self.refuse()
