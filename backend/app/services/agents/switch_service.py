"""
The MCP server switch: read it, and let the user turn it on or off
(`app.core.agents.switch`).

Turning it off closes every open agent stream (MCP `subscriptions/listen`
and Bridge event streams, which end with `stream.closed {reason:
mcp_disabled}`); from then on the MCP endpoints and the Bridge refuse
agents with `503 mcp_disabled` until the user turns it back on.
"""

from app.core.agents.switch import DISABLED_REASON, MCP_DEFAULT, MCP_SETTING, McpDisabledError, stored_enabled
from app.services.agents.access import AgentAccess, refuse_agents
from app.services.setting_service import SettingService


class McpSwitchService(AgentAccess):
    """
    The `mcp.enabled` setting.
    """

    @property
    def settings(self) -> SettingService:
        """
        Setting service bound to this unit of work.
        """

        return SettingService(self.session, self.bus)

    async def enabled(self) -> bool:
        """
        Whether agents may reach Phantom.
        """

        return stored_enabled(await self.settings.get(MCP_SETTING, MCP_DEFAULT))

    async def require_enabled(self) -> None:
        """
        Refuse an agent request while MCP is off.

        Raises:
            McpDisabledError: The user turned MCP off.
        """

        if not await self.enabled():
            raise McpDisabledError()

    async def set(self, enabled: bool) -> bool:
        """
        Turn MCP on or off (user only).

        Args:
            enabled: The new state.

        Returns:
            The saved state.

        Raises:
            PermissionDeniedError: Requested on an agent's behalf.
        """

        refuse_agents('mcp.switch')

        await self.settings.set(MCP_SETTING, enabled)

        if not enabled:
            self.runtime.streams.close_all(DISABLED_REASON)

        return enabled
