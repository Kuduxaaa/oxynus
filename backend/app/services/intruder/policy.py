"""
What agents may do with Intruder (`intruder.agents`).

`allowed` (the default) lets an agent create, estimate, start, pause,
cancel and read attacks within the agent quotas; `preview` lets it
create and estimate only. Like the redaction policies, only the user can
change the setting: the service refuses a write made on an agent's
behalf, and the REST route refuses requests carrying MCP transport
headers.
"""

from pydantic import ValidationError

from app.core.exceptions import PermissionDeniedError
from app.core.redaction import in_agent_call
from app.schemas.intruder import IntruderSettings
from app.services.base import BaseService
from app.services.setting_service import SettingService


AGENTS_SETTING = 'intruder.agents'


class IntruderPolicyService(BaseService):
    """
    Read and change the Intruder agent policy.
    """

    @property
    def settings(self) -> SettingService:
        """
        Setting service bound to this unit of work.
        """

        return SettingService(self.session, self.bus)

    async def get(self) -> IntruderSettings:
        """
        The saved policy; a stored value that no longer validates reads as
        `preview`, the more restrictive mode.
        """

        stored = await self.settings.get(AGENTS_SETTING, 'allowed')

        try:
            return IntruderSettings.model_validate({'agents': stored})

        except ValidationError:
            return IntruderSettings(agents='preview')

    async def set(self, update: IntruderSettings) -> IntruderSettings:
        """
        Change the policy (user only).

        Raises:
            PermissionDeniedError: The change was requested by an agent.
        """

        if in_agent_call():
            raise PermissionDeniedError(
                'The Intruder agent policy can only be changed by the user in the interface',
                details = {'setting': AGENTS_SETTING},
            )

        await self.settings.set(AGENTS_SETTING, update.agents)

        return update

    async def require_start(self) -> None:
        """
        Refuse to start or resume an attack for an agent in preview mode.

        Raises:
            PermissionDeniedError: An agent call while `intruder.agents` is
                `preview`.
        """

        if not in_agent_call():
            return

        if (await self.get()).agents == 'preview':
            raise PermissionDeniedError(
                'Agents may create and estimate attacks but not start them: the user set Intruder to preview '
                'for agents (Settings > Intruder). Agents cannot change this setting.',
                details = {'setting': AGENTS_SETTING},
            )
