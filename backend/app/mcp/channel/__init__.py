"""
Phantom's channel for Claude Code (`docs/agents/claude-code.md`).

A channel is an MCP server Claude Code launches over stdio that may push
events into the running session. This one listens to the Agent Bridge
and pushes every message the Phantom user writes to this agent, offers
`phantom_reply` to answer in the same conversation, and relays all of
Phantom's MCP tools, so one registration gives both.

| Module | Concern |
|---|---|
| `config` | Environment: one base URL, the token, the relay opt-in |
| `client` | Bridge requests (hello, send, ack, approvals, events) |
| `events` | Server-Sent Events and long-poll answers, decoded |
| `text` | Message to channel event: cleaning, bounds, meta keys |
| `outbox` | Notifications to Claude Code, held until it is ready |
| `states` | Connection states and what the session is told |
| `listener` | The event loop: resume, backoff, polling, filtering |
| `relay` | Permission relay through Bridge approvals (opt-in) |
| `upstream` | Phantom's MCP tools, relayed |
| `tools` | `phantom_reply`, `phantom_conversation` |
| `server` | The stdio MCP server that ties them together |
"""

from app.mcp.channel.config import ChannelConfig
from app.mcp.channel.server import INSTRUCTIONS, run_stdio, serve_channel


__all__ = [
    'ChannelConfig',
    'INSTRUCTIONS',
    'run_stdio',
    'serve_channel',
]
