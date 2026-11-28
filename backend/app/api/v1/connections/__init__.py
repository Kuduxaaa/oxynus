"""
Connections endpoints: personal access tokens, agents, permissions,
model providers and the audit trail (`docs/agents/authentication.md`).

User-only. Every route refuses requests that carry an `Authorization`
header or MCP transport headers (`guard.user_only`), and the services
refuse inside agent calls, so an agent can never mint, widen, extend or
revoke a token or read a provider credential. There are no MCP tools
for any of this.
"""

from app.api.v1.connections import activity, agents, providers, tokens


routers = (tokens.router, agents.router, activity.router, providers.router)
