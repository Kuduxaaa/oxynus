"""
Protected resource metadata of the MCP endpoint (RFC 9728).

Served at `/.well-known/oauth-protected-resource` and at the
path-suffixed form for each MCP path (`…/mcp`, `…/api/v1/mcp`), which the
`WWW-Authenticate` challenge of a refused request points to. It states
that the endpoint accepts locally issued personal access tokens in the
`Authorization` header. These tokens are not OAuth: the document names
no authorization server, and standard OAuth for remote deployments is
planned with Remote Access (`docs/agents/bridge.md`).
"""

from typing import Any, Dict

from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from app.api.agent_auth import METADATA_PATH
from app.config import Settings


DOCUMENTATION = 'docs/agents/authentication.md in the Phantom repository'


def metadata(request: Request, resource_path: str, settings: Settings) -> Dict[str, Any]:
    """
    The metadata document for one MCP path.
    """

    origin = f'{request.url.scheme}://{request.headers.get("host", request.url.netloc)}'

    return {
        'resource':                 f'{origin}{resource_path}',
        'resource_name':            f'{settings.PROJECT_NAME} MCP',
        'bearer_methods_supported': ['header'],
        'phantom_documentation':    DOCUMENTATION,
        'phantom_token_type':       'local personal access token (phm_pat_…), issued in Settings > Connections > MCP tokens; not OAuth',
        'phantom_auth_mode':        settings.MCP_AUTH,
    }


def mount(app: Starlette, settings: Settings, mcp_paths: tuple) -> None:
    """
    Serve the metadata documents.

    Args:
        app: API application.
        settings: Application settings.
        mcp_paths: Paths the MCP endpoint is served at.
    """

    def endpoint(resource_path: str):
        """
        Build the handler for one MCP path.
        """

        async def handle(request: Request) -> JSONResponse:
            """
            The metadata document.
            """

            return JSONResponse(metadata(request, resource_path, settings))

        return handle

    app.router.routes.append(Route(METADATA_PATH, endpoint=endpoint(mcp_paths[0]), methods=['GET'], include_in_schema=False))

    for path in mcp_paths:
        app.router.routes.append(Route(f'{METADATA_PATH}{path}', endpoint=endpoint(path), methods=['GET'], include_in_schema=False))
