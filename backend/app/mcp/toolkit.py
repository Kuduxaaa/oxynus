"""
Shared plumbing for MCP tools.

Every tool runs inside the backend process against the same runtime
container as the REST API: one database session per call, the same
services, the same event bus. A change made by an agent is therefore
announced to the interface exactly like a change made in the interface.

Tools return compact JSON text. Domain errors are not raised to the SDK;
they become an `isError` result carrying the same body as the REST API:

    {"error": {"code": "...", "message": "...", "details": ...}}
"""

import functools
import inspect
import json

from contextlib import asynccontextmanager
from typing import Any, AsyncIterator, Awaitable, Callable

from mcp.server.mcpserver import MCPServer
from mcp.types import CallToolResult, TextContent, ToolAnnotations
from pydantic import BaseModel, ValidationError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.errors import error_body
from app.core.exceptions import PhantomError
from app.runtime.container import Container
from app.services.finding_service import FindingService
from app.services.intercept_service import InterceptService
from app.services.proxy_service import ProxyService
from app.services.scan_service import ScanService
from app.services.signature_service import SignatureService
from app.services.target_service import TargetService
from app.services.vault_service import VaultService


ToolFunction = Callable[..., Awaitable[Any]]


class Services:
    """
    The services of one unit of work, built like the API dependencies.

    Attributes:
        session: Database session of this tool call.
        container: Runtime container.
    """

    def __init__(self, session: AsyncSession, container: Container):
        self.session = session
        self.container = container

    @property
    def vaults(self) -> VaultService:
        """
        Vault use cases.
        """

        return VaultService(self.session, self.container.bus)

    @property
    def targets(self) -> TargetService:
        """
        Target use cases.
        """

        return TargetService(self.session, self.container.bus)

    @property
    def findings(self) -> FindingService:
        """
        Finding use cases.
        """

        return FindingService(self.session, self.container.bus)

    @property
    def signatures(self) -> SignatureService:
        """
        Signature use cases.
        """

        return SignatureService(self.session, self.container.bus)

    @property
    def scans(self) -> ScanService:
        """
        Scan use cases.
        """

        return ScanService(self.session, self.container.bus, self.container.runner, self.container.registry)

    @property
    def proxy(self) -> ProxyService:
        """
        HTTP history and replay use cases.
        """

        return ProxyService(self.session, self.container.bus)

    @property
    def intercept(self) -> InterceptService:
        """
        Intercept use cases.
        """

        return InterceptService(self.session, self.container.bus, self.container.proxy.intercept)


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
