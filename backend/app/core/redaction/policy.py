"""
Redaction policy decisions.

Two independent policies decide whether captured data leaves the
workstation redacted:

- the MCP policy, for everything an agent receives (`redact` or
  `reveal`, plus whether tools accept a per-call `reveal_secrets`);
- the export policy, for server-side exports and downloads (`redact`,
  `reveal` or `ask`, where `ask` needs an explicit choice per export).

The functions here only decide; persistence lives in `SettingService`.
"""

from typing import Literal, Optional

from app.core.exceptions import PermissionDeniedError


McpMode = Literal['redact', 'reveal']

ExportMode = Literal['redact', 'reveal', 'ask']

ExportDecision = Literal['redact', 'reveal', 'ask']

MCP_SETTING = 'redaction.mcp'

EXPORT_SETTING = 'redaction.export'

MCP_DEFAULT = {'mode': 'redact', 'allow_reveal_argument': False}

EXPORT_DEFAULT = {'mode': 'redact'}


def mcp_reveals(mode: McpMode, allow_reveal_argument: bool, reveal_secrets: Optional[bool]) -> bool:
    """
    Whether an MCP tool result is returned unredacted.

    Args:
        mode: MCP policy mode.
        allow_reveal_argument: Tools may honour `reveal_secrets`.
        reveal_secrets: The agent's per-call request, if any.

    Returns:
        True to return captured data as stored, False to redact it.

    Raises:
        PermissionDeniedError: The agent asked to reveal secrets and the
            policy does not allow the argument.
    """

    if mode == 'reveal':
        return True

    if not reveal_secrets:
        return False

    if not allow_reveal_argument:
        raise PermissionDeniedError(
            'Revealing secrets is not allowed for agents. The user can allow it in '
            'Settings > Redaction (MCP: allow reveal argument); agents cannot change this policy.',
            details = {'policy': MCP_SETTING, 'argument': 'reveal_secrets'},
        )

    return True


def export_decision(mode: ExportMode, reveal: Optional[bool] = None) -> ExportDecision:
    """
    How a server-side export treats secrets.

    Args:
        mode: Export policy mode.
        reveal: The user's explicit choice for this export, if any.

    Returns:
        'redact' or 'reveal', or 'ask' when the policy needs the user's
        choice and none was given.

    Raises:
        PermissionDeniedError: An unredacted export was requested while the
            policy always redacts.
    """

    if mode == 'redact':
        if reveal:
            raise PermissionDeniedError(
                'Unredacted exports are disabled by the export redaction policy',
                details = {'policy': EXPORT_SETTING},
            )

        return 'redact'

    if mode == 'reveal':
        return 'redact' if reveal is False else 'reveal'

    if reveal is None:
        return 'ask'

    return 'reveal' if reveal else 'redact'
