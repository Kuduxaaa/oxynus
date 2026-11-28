"""
The user-only guard of the connections routes.
"""

from fastapi import Depends, Request

from app.api.v1.settings import refuse_agent_transport


def user_only(request: Request) -> None:
    """
    Refuse requests that arrive through an agent transport.

    Raises:
        PermissionDeniedError: Authorization or MCP headers are present.
    """

    refuse_agent_transport(request, 'connections', 'Tokens, grants and connections')


UserOnly = [Depends(user_only)]
