"""
The Agent Bridge API (`docs/agents/bridge-protocol.md`), under `/bridge`.

Agents call it with a bearer token holding `bridge` grants; Phantom's
interface calls the same routes as the user (no token). Errors use the
standard body `{"error": {"code", "message", "details"}}`.

| Module | Routes |
|---|---|
| `conversations` | hello, conversations, messages of a conversation |
| `messages` | acknowledge, fail, retry, stream deltas, finalize |
| `tasks` | tasks and their lease operations, approvals |
| `events` | SSE stream, long-poll, workspace context |
"""

from app.api.v1.bridge import conversations, events, messages, tasks


routers = (conversations.router, messages.router, tasks.router, events.router)
