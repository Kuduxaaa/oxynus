"""
First-run setup state.

The interface shows its onboarding until the user finishes it once. The
flag lives in `app_settings` under `setup.completed`. An install that
already holds vaults but predates the flag counts as set up, and the
flag is written the first time it is read, so existing users never see
the onboarding again even after deleting every vault. Only the user may
mark setup as finished.
"""

from app.core.exceptions import PermissionDeniedError
from app.core.redaction.channel import in_agent_call
from app.repositories import AppSettingRepository, VaultRepository
from app.schemas.setup import SetupRead
from app.services.base import BaseService


SETUP_SETTING = 'setup.completed'
"""
Setting key of the setup flag.
"""


class SetupService(BaseService):
    """
    Read and finish the first-run setup.
    """

    @property
    def settings(self) -> AppSettingRepository:
        """
        Setting repository bound to this unit of work.
        """

        return AppSettingRepository(self.session)

    @property
    def vaults(self) -> VaultRepository:
        """
        Vault repository bound to this unit of work.
        """

        return VaultRepository(self.session)

    async def status(self) -> SetupRead:
        """
        The setup state.

        Returns:
            Whether setup is complete and the vault count.
        """

        stored = await self.settings.get_by_key(SETUP_SETTING)
        vaults = await self.vaults.count()

        if stored is not None and stored.value is True:
            return SetupRead(completed=True, vaults=vaults)

        if vaults > 0:
            await self.settings.put(SETUP_SETTING, True)
            await self.commit()

            return SetupRead(completed=True, vaults=vaults)

        return SetupRead(completed=False, vaults=vaults)

    async def complete(self) -> SetupRead:
        """
        Mark setup as finished.

        Returns:
            The setup state after the change.

        Raises:
            PermissionDeniedError: The change was requested by an agent.
        """

        if in_agent_call():
            raise PermissionDeniedError(
                'Setup can only be finished by the user in the interface',
                details = {'setting': SETUP_SETTING},
            )

        await self.settings.put(SETUP_SETTING, True)
        await self.commit()

        await self.announce('settings.updated', {'key': SETUP_SETTING, 'value': True})

        return SetupRead(completed=True, vaults=await self.vaults.count())
