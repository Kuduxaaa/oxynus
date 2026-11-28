"""
Repeater use cases (`docs/guides/repeater.md`), shared by REST and MCP.

| Module | Concern |
|---|---|
| `access` | Ownership checks, summaries and events |
| `tab_service` | Tabs: list, create, read, change, delete |
| `tab_layout` | Reorder, duplicate, close and reopen |
| `send_service` | Send a tab through the replay exchange; cancel |
| `history_service` | Send pages, single sends, notes, restore as draft |
| `views` | API representations |
| `facade` | The services of one unit of work |
"""

from app.services.repeater.access import EVENT, SENT_EVENT
from app.services.repeater.facade import RepeaterServices
from app.services.repeater.history_service import RepeaterHistoryService
from app.services.repeater.send_service import RepeaterSendService
from app.services.repeater.tab_layout import RepeaterTabLayout
from app.services.repeater.tab_service import RepeaterTabService


__all__ = [
    'EVENT',
    'SENT_EVENT',
    'RepeaterHistoryService',
    'RepeaterSendService',
    'RepeaterServices',
    'RepeaterTabLayout',
    'RepeaterTabService',
]
