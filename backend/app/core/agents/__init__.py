"""
Agent identity and authorization (`docs/agents/authentication.md`,
`docs/agents/permissions.md`).

| Module | Concern |
|---|---|
| `permissions` | Resources, actions, validated grant sets |
| `presets` | Named grant sets offered in the interface |
| `principal` | The authenticated actor and the access check |
| `context` | The principal of the current unit of work, `require()` |
| `tokens` | Personal access token format, hashing and verification |
"""

from app.core.agents.context import acting_as, agent_call, current_principal, in_agent_call, require
from app.core.agents.permissions import APPLICABLE, Action, GrantSet, Resource
from app.core.agents.principal import DEV, USER, Principal, PrincipalKind


__all__ = [
    'APPLICABLE',
    'Action',
    'DEV',
    'GrantSet',
    'Principal',
    'PrincipalKind',
    'Resource',
    'USER',
    'acting_as',
    'agent_call',
    'current_principal',
    'in_agent_call',
    'require',
]
