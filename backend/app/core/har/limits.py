"""
Resource limits of HAR import and export.

Constants on purpose: a limit an agent or a stale client could raise is
not a limit. `docs/guides/proxy/har.md` documents them.
"""


MAX_HAR_BYTES = 50 * 1024 * 1024
"""
Bytes of one imported HAR file.
"""

MAX_IMPORT_ENTRIES = 50_000
"""
Entries in one imported HAR file.
"""

MAX_EXPORT_ENTRIES = 50_000
"""
Flows in one REST export; larger exports must be narrowed with filters.
"""

MAX_EXPORT_IDS = 1_000
"""
Flow ids one export request may name.
"""

MAX_MCP_EXPORT_ENTRIES = 100
"""
Flows in one MCP export, which is returned in a single tool result.
"""

MCP_BODY_BYTES = 16 * 1024
"""
Default bytes kept of each body in an MCP export.
"""

MCP_BODY_BYTES_MAX = 256 * 1024
"""
Most bytes an MCP export keeps of each body.
"""

MAX_HEADERS = 500
"""
Headers in one imported message.
"""

MAX_HEADER_NAME = 256
"""
Characters in one imported header name.
"""

MAX_HEADER_VALUE = 64 * 1024
"""
Characters in one imported header value.
"""

MAX_URL_LENGTH = 64 * 1024
"""
Characters in one imported request URL.
"""

MAX_PREVIEW_ENTRIES = 200
"""
Entry summaries an import preview returns.
"""

MAX_SKIPPED_DETAILS = 100
"""
Skipped entries listed one by one in an import result.
"""

MAX_HOSTS_LISTED = 100
"""
Hosts listed in an import result.
"""

EXPORT_PAGE = 50
"""
Flows read from the database per page while streaming an export.
"""

IMPORT_BATCH = 200
"""
Flows written to the database per batch while importing.
"""
