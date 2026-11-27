"""
MCP interface of the workstation.

`app.mcp.server` builds the tool server on the API's runtime container and
serves it from the API application over Streamable HTTP at `/mcp`.
`app.mcp.bridge` is a thin stdio front end for clients that can only start
a local process; it forwards to that endpoint of a running backend.

This package deliberately imports nothing, so the bridge can start without
loading the backend.
"""
