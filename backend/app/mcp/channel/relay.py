"""
Permission relay: Claude Code's local tool prompts, decided in Phantom.

Off unless the user sets `PHANTOM_CHANNEL_PERMISSIONS=1`; only then does
the channel declare `claude/channel/permission`. When Claude Code asks
(`notifications/claude/channel/permission_request {request_id, tool_name,
description, input_preview}`), the channel files a Bridge approval in the
conversation the user last wrote from, labelled as a Claude Code local
tool, so the approval card shows in Phantom's Agent panel. When the user
approves or denies it there, the channel sends
`notifications/claude/channel/permission {request_id, behavior}`. An
approval that expires sends nothing: the terminal prompt stays open.
Only Phantom's user can decide an approval, which is the sender gate.
"""

import re

from typing import Any, Dict, Mapping, Optional

from app.mcp.channel.client import BridgeClient, BridgeRefused
from app.mcp.channel.config import ChannelConfig
from app.mcp.channel.outbox import PERMISSION, Outbox, log
from app.mcp.channel.text import clean


REQUEST_ID = re.compile(r'^[a-km-z]{5}$')

OPERATION_PREFIX = 'Claude Code local tool: '

MAX_PENDING = 50


def reason_text(params: Mapping[str, Any]) -> str:
    """
    The approval's reason: what the tool call does, its arguments, and
    that it runs on the user's machine, outside Phantom's grants.
    """

    description = clean(params.get('description'), 600)
    preview = clean(params.get('input_preview'), 1100)
    request_id = clean(params.get('request_id'), 5)

    return '\n\n'.join(part for part in (
        f'Claude Code asks to run a tool in its own session on this machine (request {request_id}). Phantom\'s token grants do not limit it.',
        description,
        f'Input: {preview}' if preview else '',
    ) if part)[:2000]


class PermissionRelay:
    """
    Pending relayed prompts.

    Attributes:
        config: Channel configuration (`permissions` turns it on).
        client: Bridge client.
        outbox: Writer to Claude Code.
        pending: approval id -> Claude Code request id.
        conversation_id: The conversation the user last wrote from.
    """

    def __init__(self, config: ChannelConfig, client: BridgeClient, outbox: Outbox):
        self.config = config
        self.client = client
        self.outbox = outbox
        self.pending: Dict[int, str] = {}
        self.conversation_id: Optional[int] = None

    @property
    def enabled(self) -> bool:
        """
        Whether the relay is on.
        """

        return self.config.permissions

    async def requested(self, params: Mapping[str, Any]) -> Optional[int]:
        """
        Claude Code opened a permission prompt: file it as an approval.

        Args:
            params: The request fields.

        Returns:
            The approval id, or None when nothing was filed (relay off,
            malformed id, no conversation yet, Phantom refused).
        """

        request_id = str(params.get('request_id') or '')

        if not self.enabled or not REQUEST_ID.match(request_id):
            return None

        if self.conversation_id is None:
            log('permission prompt not relayed: no Phantom conversation has written to this session yet')

            return None

        operation = (OPERATION_PREFIX + clean(params.get('tool_name'), 80))[:120]

        try:
            approval = await self.client.request_approval(self.conversation_id, operation, reason_text(params), self.config.permission_seconds)

        except BridgeRefused as error:
            log(f'permission prompt not relayed: {error.code}')

            return None

        if len(self.pending) >= MAX_PENDING:
            self.pending.pop(next(iter(self.pending)))

        self.pending[approval['id']] = request_id

        return approval['id']

    async def decided(self, approval: Mapping[str, Any]) -> Optional[str]:
        """
        The user decided an approval: answer Claude Code if it was ours.

        Args:
            approval: The approval object of `approval.decided`.

        Returns:
            The behavior sent (`allow`, `deny`), or None.
        """

        request_id = self.pending.get(approval.get('id'))
        state = approval.get('state')

        if request_id is None or state not in ('approved', 'denied', 'expired'):
            return None

        self.pending.pop(approval['id'], None)

        if state == 'expired':
            return None

        behavior = 'allow' if state == 'approved' else 'deny'

        await self.outbox.notify(PERMISSION, {'request_id': request_id, 'behavior': behavior})

        return behavior
