"""
The rule every bug bounty action shares (`docs/guides/programs.md`): the
platform accounts, programs and what is kept around them are the
user's, so agent calls are refused.
"""

from app.core.agents.context import in_agent_call
from app.core.exceptions import PermissionDeniedError


def user_only(action: str) -> None:
    """
    Refuse an agent call.

    Raises:
        PermissionDeniedError: The call comes from an agent.
    """

    if in_agent_call():
        raise PermissionDeniedError(f'{action} is a decision for the user', details={'action': action})
