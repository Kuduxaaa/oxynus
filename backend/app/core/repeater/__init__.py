"""
Repeater as pure logic (`docs/guides/repeater.md`).

| Module | Concern |
|---|---|
| `draft` | A tab's raw request and target turned into what is sent |
| `limits` | Fixed bounds of tabs, drafts and send history |

Nothing here touches the network or the database.
"""

from app.core.repeater.draft import Draft, outgoing, request_line


__all__ = [
    'Draft',
    'outgoing',
    'request_line',
]
