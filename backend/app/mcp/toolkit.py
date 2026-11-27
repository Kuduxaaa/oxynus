"""
Shared plumbing for MCP tools.

Every tool runs inside the backend process against the same runtime
container as the REST API: one database session per call, the same
services, the same event bus. A change made by an agent is therefore
announced to the interface exactly like a change made in the interface.

Every call runs marked as an agent call (`app.core.redaction.channel`), so
code that must stay out of an agent's reach, such as changing redaction
policies, refuses it. Captured data passes through `disclosure()`.

Tools return compact JSON text. Domain errors are not raised to the SDK;
they become an `isError` result carrying the same body as the REST API:

    {"error": {"code": "...", "message": "...", "details": ...}}
"""

import functools
import inspect
import json

from contextlib import asynccontextmanager
from typing import Any, AsyncIterator, Awaitable, Callable, Optional

from mcp.server.mcpserver import MCPServer
from mcp.types import CallToolResult, TextContent, ToolAnnotations
from pydantic import BaseModel, ValidationError
from sqlalchemy.exc import IntegrityError

from app.api.errors import error_body
from app.core.exceptions import PhantomError
from app.core.redaction import agent_call
from app.mcp.disclosure import Disclosure
from app.mcp.services import Services
from app.runtime.container import Container


ToolFunction = Callable[..., Awaitable[Any]]


def jsonable(value: Any) -> Any:
    """
    Convert schemas and containers of schemas into JSON-compatible data.

    Args:
        value: Tool result.

    Returns:
        Plain JSON-compatible data.
    """

    if isinstance(value, BaseModel):
        return value.model_dump(mode='json')

    if isinstance(value, dict):
        return {key: jsonable(item) for key, item in value.items()}

    if isinstance(value, (list, tuple)):
        return [jsonable(item) for item in value]

    return value


def encode(value: Any) -> str:
    """
    Serialise a tool result as compact JSON.

    Args:
        value: Tool result.

    Returns:
        JSON text without insignificant whitespace.
    """

    return json.dumps(jsonable(value), separators=(',', ':'), ensure_ascii=False, default=str)


def failure(code: str, message: str, details: Any = None) -> CallToolResult:
    """
    Build an error result with the REST API error body.

    Args:
        code: Machine-readable code.
        message: Human readable message.
        details: Optional structured context.

    Returns:
        CallToolResult flagged as an error.
    """

    return CallToolResult(
        content  = [TextContent(type='text', text=encode(error_body(code, message, details)))],
        is_error = True,
    )


def validation_details(error: ValidationError) -> list:
    """
    Describe a validation error without echoing the rejected input.

    Args:
        error: Pydantic validation error.

    Returns:
        List of {field, message} entries.
    """

    return [
        {'field': '.'.join(str(part) for part in item['loc']), 'message': item['msg']}
        for item in error.errors(include_url=False, include_context=False, include_input=False)
    ]


class Toolkit:
    """
    Registers tools on an MCP server and gives them access to the runtime.

    Attributes:
        server: MCP server the tools are registered on.
        container: Runtime container shared with the REST API.
    """

    def __init__(self, server: MCPServer, container: Container):
        self.server = server
        self.container = container

    @asynccontextmanager
    async def services(self) -> AsyncIterator[Services]:
        """
        Open a unit of work for one tool call.

        Yields:
            Services bound to a fresh database session.
        """

        async with self.container.session_factory() as session:
            yield Services(session, self.container)

    async def disclosure(self, reveal_secrets: Optional[bool] = None) -> Disclosure:
        """
        How this call discloses captured data, from the saved MCP policy.

        Args:
            reveal_secrets: The agent's per-call request, if any.

        Returns:
            Disclosure for the call.

        Raises:
            PermissionDeniedError: Reveal was requested but is not allowed.
        """

        async with self.services() as services:
            policy = (await services.settings.redaction()).mcp

        return Disclosure.resolve(policy, reveal_secrets)

    def tool(
        self,
        name:        str,
        read_only:   bool = False,
        destructive: bool = False,
        idempotent:  bool = False,
        open_world:  bool = False,
    ) -> Callable[[ToolFunction], ToolFunction]:
        """
        Register an async function as a tool.

        The function's docstring is the tool description and its annotated
        parameters are the input schema. Its return value is serialised as
        compact JSON; domain and validation errors become error results.

        Args:
            name: Tool name.
            read_only: The tool does not change any state.
            destructive: The tool deletes or discards data.
            idempotent: Repeating the call has no further effect.
            open_world: The tool sends traffic to external hosts.

        Returns:
            Decorator returning the original function.
        """

        annotations = ToolAnnotations(
            read_only_hint   = read_only,
            destructive_hint = destructive if not read_only else None,
            idempotent_hint  = idempotent if not read_only else None,
            open_world_hint  = open_world,
        )

        def decorator(function: ToolFunction) -> ToolFunction:
            """
            Wrap and register the function.
            """

            @functools.wraps(function)
            async def run(*args: Any, **kwargs: Any) -> Any:
                """
                Execute the tool and translate its outcome.
                """

                try:
                    with agent_call():
                        return encode(await function(*args, **kwargs))

                except PhantomError as error:
                    return failure(error.code, error.message, error.details)

                except ValidationError as error:
                    return failure('invalid_value', 'The arguments are not valid', validation_details(error))

                except IntegrityError:
                    return failure('conflict', 'The change conflicts with existing data')

            self.server.add_tool(
                run,
                name              = name,
                description       = inspect.cleandoc(function.__doc__ or ''),
                annotations       = annotations,
                structured_output = False,
            )

            return function

        return decorator
