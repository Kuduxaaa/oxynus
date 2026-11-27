"""
Phantom MCP server.

The MCP server runs inside the backend process and is served over
Streamable HTTP by the API application itself (see `mount`). Its tools call
the same services, runtime container, database and event bus as the REST
API, so an agent and the interface always see the same live state: the
same proxy, held intercept messages, scans and findings.

Transport: stateless Streamable HTTP with JSON responses. Every request is
self-contained, so clients survive backend restarts without a session to
re-establish. Read-only resources mirror the main views; clients on the
2026-07-28 protocol may listen for their changes (`app.mcp.realtime`),
which needs no session either, and everyone else polls them.

Captured data reaches agents through the MCP redaction policy, which only
the user can change (`app.mcp.disclosure`).

Security: the endpoint sits behind the API's trusted-host check (DNS
rebinding) and an origin guard applied to every method, so a web page in
the user's browser cannot drive it. MCP clients such as Claude Code send no
Origin header and are accepted, exactly like the REST API's non-browser
clients. The SDK additionally requires `Content-Type: application/json` on
POST, which a cross-site form cannot send.
"""

from mcp.server.mcpserver import MCPServer
from mcp.server.streamable_http_manager import StreamableHTTPASGIApp
from mcp.server.transport_security import TransportSecuritySettings
from starlette.applications import Starlette
from starlette.routing import Route

from app.api.security import OriginGuardMiddleware
from app.config import Settings
from app.mcp.realtime import EventBridge
from app.mcp.resources import register_resources
from app.mcp.toolkit import Toolkit
from app.mcp.tools import register_all
from app.runtime.container import Container


MCP_PATH = '/mcp'

INSTRUCTIONS = """
Phantom is the user's security research workstation (intercepting proxy,
scanner, findings). These tools act on the live workstation the user has
open: changes appear in their interface immediately.

Work is organised in vaults, one per program or engagement. Almost every
tool takes a vault_id: start with vault_list (or system_info). A vault's
scope rules decide which hosts may be added as targets, scanned or
replayed; out-of-scope actions fail with error code "out_of_scope". Never
try to work around scope, and only test what the user is authorised to test.

Typical flows:
- Recon: proxy_start(vault) -> the user browses -> flow_list / flow_hosts ->
  flow_get -> flow_replay to probe a request.
- Interception: intercept_update(enabled=true) -> intercept_list ->
  intercept_get_item -> intercept_forward (with edits) or intercept_drop.
- Scanning: target_create -> scan_start -> scan_get / scan_logs ->
  finding_list -> finding_update to triage.
- Payloads: payload_collection_list(vault_id) shows the vault's lists and
  the global library -> payload_collection_create -> payload_import_preview
  -> payload_import, or payload_items_append; payload_items_list to read.

Captured credentials (auth headers, cookies, tokens, secret fields) are
masked as "•••••••• (<kind>, <n> chars)" by the user's redaction policy;
results that can hold them carry "redacted". You cannot change that
policy. To resend a captured request, copy it from flow_get and pass
from_flow_id to flow_replay; masked values are sent as stored. Forwarding
masked headers or a masked body unchanged in intercept_forward does the same.

Resources (phantom://vaults, phantom://vault/{id}, .../flows/recent,
.../findings, .../scan/{scan_id}, phantom://proxy/status,
phantom://intercept/queue) are snapshots for polling or listening.

Results are compact JSON. Errors come back as
{"error": {"code", "message", "details"}}; "permission_denied" means the
user's policy does not allow it. Ask the user before destructive tools
(vault_delete, target_delete, flow_clear, ...).
""".strip()


def build_server(container: Container) -> MCPServer:
    """
    Create the MCP server with every tool bound to a runtime container.

    Args:
        container: Runtime container of the API application.

    Returns:
        MCPServer whose Streamable HTTP session manager is ready to run.
    """

    server = MCPServer(
        name          = 'phantom',
        title         = container.settings.PROJECT_NAME,
        version       = container.settings.VERSION,
        instructions  = INSTRUCTIONS,
        log_level     = 'WARNING',
        subscriptions = EventBridge(container.bus),
    )

    toolkit = Toolkit(server, container)

    register_all(toolkit)
    register_resources(toolkit)

    server.streamable_http_app(
        json_response      = True,
        stateless_http     = True,
        transport_security = TransportSecuritySettings(enable_dns_rebinding_protection=False),
    )

    return server


def mount(app: Starlette, server: MCPServer, settings: Settings) -> None:
    """
    Serve the MCP endpoint from the API application.

    The endpoint is available at `/mcp` and, for deployments that only
    forward the API prefix (the Docker interface), at `<API prefix>/mcp`.
    The caller must run `server.session_manager.run()` in its lifespan.

    Args:
        app: API application.
        server: MCP server from `build_server`.
        settings: Application settings (API prefix, allowed origins).
    """

    endpoint = OriginGuardMiddleware(
        StreamableHTTPASGIApp(server.session_manager),
        allowed_origins = settings.CORS_ORIGINS,
        safe_methods    = (),
    )

    for path in (MCP_PATH, f'{settings.API_V1_PREFIX}{MCP_PATH}'):
        app.router.routes.append(Route(path, endpoint=endpoint, include_in_schema=False))
