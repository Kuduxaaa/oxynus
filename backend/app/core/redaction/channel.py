"""
Which interface the current unit of work serves.

The principal of the call lives in `app.core.agents.context`; this module
keeps the names the services have always used. Code that must never run
on an agent's behalf, such as changing a redaction policy, checks
`in_agent_call` and refuses, whatever the agent's grants, so an agent
cannot widen its own access through any in-process path.
"""

from app.core.agents.context import agent_call, current_principal, in_agent_call


__all__ = [
    'agent_call',
    'current_principal',
    'in_agent_call',
]
