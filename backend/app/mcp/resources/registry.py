"""
Registration plumbing for read-only MCP resources.

A resource is read like a tool is called: inside an agent call, through
the same services, and through the MCP redaction policy. Domain errors
become a `ResourceError` whose message is the REST error body, so a
client sees the same codes it sees from tools.
"""

import functools

from typing import Any, Awaitable, Callable

from mcp.server.mcpserver.exceptions import ResourceError

from app.api.errors import error_body
from app.core.exceptions import InvalidValueError, PhantomError
from app.core.redaction import agent_call
from app.mcp.toolkit import Toolkit, encode


ResourceFunction = Callable[..., Awaitable[Any]]

JSON = 'application/json'


def identifier(value: str, name: str) -> int:
    """
    Parse a numeric identifier taken from a resource URI.

    Args:
        value: URI segment.
        name: Parameter name, for the error.

    Returns:
        The identifier.

    Raises:
        InvalidValueError: The segment is not a positive integer.
    """

    if not value.isdigit():
        raise InvalidValueError(f'{name} must be a positive integer', details={'field': name})

    return int(value)


def resource(toolkit: Toolkit, uri: str, name: str, description: str) -> Callable[[ResourceFunction], ResourceFunction]:
    """
    Register an async function as a JSON resource or resource template.

    Args:
        toolkit: Tool registry bound to the runtime.
        uri: Resource URI or RFC 6570 template, e.g. `phantom://vault/{vault_id}`.
        name: Short resource name.
        description: What the resource holds and when it changes.

    Returns:
        Decorator returning the original function.
    """

    def decorator(function: ResourceFunction) -> ResourceFunction:
        """
        Wrap and register the function.
        """

        @functools.wraps(function)
        async def read(*args: Any, **kwargs: Any) -> str:
            """
            Read the resource as compact JSON.
            """

            try:
                with agent_call():
                    return encode(await function(*args, **kwargs))

            except PhantomError as error:
                raise ResourceError(encode(error_body(error.code, error.message, error.details))) from None

        toolkit.server.resource(uri, name=name, description=description, mime_type=JSON)(read)

        return function

    return decorator
