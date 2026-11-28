"""
Fixed bounds of WebSocket capture, reading and export (`docs/guides/proxy/websocket.md`).

The per-session frame and byte caps are user settings (`proxy.capture`,
bounded in `app.core.capture.limits`); the values here are constants on
purpose: a bound a client could raise is not a bound.
"""

KIB = 1024
MIB = 1024 * KIB


MAX_INFLATED_BYTES = 16 * MIB
"""
Bytes one compressed message may inflate to before inflation stops.
"""

INFLATE_CHUNK = 64 * KIB
"""
Largest piece inflated at once.
"""

FLUSH_INTERVAL = 0.25
"""
Seconds between writes of pending frames to the database.
"""

FLUSH_FRAMES = 500
"""
Pending frames that trigger a write before the interval ends.
"""

EVENT_INTERVAL = 0.5
"""
Least seconds between two `proxy.ws.frames` events of one session.
"""

PENDING_LIMIT = 50_000
"""
Frames waiting to be written across every session; later frames are
dropped (and counted) until the writer catches up.
"""

PAGE_DEFAULT = 200
"""
Frames returned per page by default.
"""

PAGE_MAX = 1000
"""
Most frames returned per page.
"""

PREVIEW_BYTES = 4 * KIB
"""
Payload bytes shown per frame in a frame list.
"""

MCP_PAGE_MAX = 200
"""
Most frames one MCP list call returns.
"""

MCP_PREVIEW_CHARS = 2000
"""
Default payload characters per frame in an MCP list.
"""

MCP_PAYLOAD_CHARS = 64 * 1024
"""
Default payload characters of one frame read by MCP.
"""

MCP_PAYLOAD_CHARS_MAX = 1024 * 1024
"""
Most payload characters of one frame read by MCP.
"""

EXPORT_PAGE = 500
"""
Frames read from the database per page while exporting.
"""

HAR_MESSAGES_MAX = 50_000
"""
Messages written per HAR entry by a REST export (and read per entry by
an import).
"""

MCP_HAR_MESSAGES = 100
"""
Messages written per HAR entry by an MCP export.
"""

SEARCH_MAX = 255
"""
Characters of a payload search.
"""
