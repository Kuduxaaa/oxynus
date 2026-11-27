"""
The Repeater services of one unit of work.
"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.events import EventBus
from app.runtime.repeater import RepeaterRuntime
from app.services.repeater.history_service import RepeaterHistoryService
from app.services.repeater.send_service import RepeaterSendService
from app.services.repeater.tab_layout import RepeaterTabLayout


class RepeaterServices:
    """
    Tabs, their order and lifecycle, sends and send history, bound to one
    session.

    Attributes:
        tabs: Lookups, changes, reorder, duplicate, close, reopen, delete.
        sender: Send and cancel.
        history: Send pages, details, notes and restore.
    """

    def __init__(self, session: AsyncSession, bus: EventBus, runtime: RepeaterRuntime):
        self.tabs = RepeaterTabLayout(session, bus, runtime)
        self.sender = RepeaterSendService(session, bus, runtime)
        self.history = RepeaterHistoryService(session, bus, runtime)
