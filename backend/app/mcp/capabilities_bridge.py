"""
Capability manifest entries of the Agent Bridge (`docs/agent-protocol.md`).

Part of `app.mcp.capabilities`, kept apart by concern. The Agent page and
panel (Phase C) will add their interface calls here.
"""

from typing import Tuple

from app.mcp.capabilities import Capability


BRIDGE: Tuple[Capability, ...] = (
    Capability(
        name   = 'Agent Bridge: handshake and conversations',
        rest   = (
            'POST /bridge/hello',
            'GET /bridge/conversations',
            'POST /bridge/conversations',
            'GET /bridge/conversations/{conversation_id}',
            'PATCH /bridge/conversations/{conversation_id}',
        ),
        tests  = ('test_bridge_protocol.py', 'test_bridge_client.py'),
        cli    = 'N/A: agents connect with a token; the interface arrives with the Agent page (Phase C)',
        policy = 'bridge grants and permitted vaults; agents see only their own conversations; pin, archive, rename and context sharing are user-only',
        notes  = (
            ('mcp', 'MCP-only agents use the inbox tools below; hello is the Bridge API handshake'),
            ('gui', 'Agent page and panel are Phase C'),
        ),
    ),
    Capability(
        name   = 'Agent Bridge: messages (idempotent send, delivery, streaming)',
        rest   = (
            'GET /bridge/conversations/{conversation_id}/messages',
            'POST /bridge/conversations/{conversation_id}/messages',
            'POST /bridge/messages/ack',
            'POST /bridge/messages/{message_id}/fail',
            'POST /bridge/messages/{message_id}/retry',
            'POST /bridge/messages/{message_id}/deltas',
            'POST /bridge/messages/{message_id}/finalize',
        ),
        mcp    = ('bridge_inbox', 'bridge_reply', 'phantom://bridge/inbox'),
        tests  = ('test_bridge_messages.py', 'test_bridge_streaming.py', 'test_mcp_bridge.py', 'test_bridge_client.py'),
        cli    = 'N/A: agents connect with a token',
        policy = 'Sender from the principal only; Idempotency-Key per sender; gapless seq; queued until fetched or acknowledged',
        notes  = (
            ('mcp', 'MCP only: checks for messages, no push (inbox resource updates for 2026-07-28 clients)'),
            ('gui', 'Phase C; the WebSocket already carries bridge.message and bridge.delta'),
        ),
    ),
    Capability(
        name   = 'Agent Bridge: tasks and approvals',
        rest   = (
            'GET /bridge/tasks',
            'POST /bridge/tasks',
            'GET /bridge/tasks/{task_id}',
            'POST /bridge/tasks/{task_id}/claim',
            'POST /bridge/tasks/{task_id}/progress',
            'POST /bridge/tasks/{task_id}/complete',
            'POST /bridge/tasks/{task_id}/fail',
            'POST /bridge/tasks/{task_id}/cancel',
            'POST /bridge/tasks/{task_id}/pause',
            'POST /bridge/tasks/{task_id}/resume',
            'GET /bridge/approvals',
            'POST /bridge/approvals',
            'GET /bridge/approvals/{approval_id}',
            'POST /bridge/approvals/{approval_id}',
        ),
        mcp    = ('task_claim', 'task_update'),
        tests  = ('test_bridge_tasks.py', 'test_bridge_approvals.py', 'test_mcp_bridge.py', 'test_bridge_client.py'),
        cli    = 'N/A: agents connect with a token',
        policy = 'Leases by conditional update (409 on duplicate claim or stale lease); bounded retries; sensitive tasks paused on restart; approvals decided by the user only; authorization changes cancel open work',
        notes  = (
            ('mcp', 'claim and update under the lease; approvals over the Bridge API'),
            ('gui', 'Phase C; the WebSocket already carries bridge.task and bridge.approval'),
        ),
    ),
    Capability(
        name   = 'Agent Bridge: event stream (SSE, long-poll)',
        rest   = ('GET /bridge/events', 'GET /bridge/events/poll'),
        tests  = ('test_bridge_events.py', 'test_bridge_client.py'),
        cli    = 'N/A: agents connect with a token',
        policy = 'Durable ordered events written with the change; resume with Last-Event-ID; only events the reader may read; bounded retention',
        notes  = (
            ('mcp', 'inbox resource updates instead'),
            ('gui', 'the interface receives the same events on WS /ws'),
        ),
    ),
    Capability(
        name   = 'Workspace context (what the user is looking at)',
        rest   = ('GET /bridge/context',),
        mcp    = ('workspace_context_get',),
        tests  = ('test_bridge_context.py', 'test_mcp_bridge.py'),
        cli    = 'N/A: published by the interface',
        policy = 'References and light summaries only; filtered by grants and vaults; MCP redaction policy; untrusted data; per-conversation sharing switch',
        notes  = (
            ('mcp', 'redacted, untrusted, only with a sharing conversation'),
            ('gui', 'the interface publishes over WS /ws ({"op": "context"}); the composable arrives in Phase C'),
        ),
    ),
)
