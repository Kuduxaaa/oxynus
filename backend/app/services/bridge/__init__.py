"""
Agent Bridge use cases (`docs/agents/bridge-protocol.md`), shared by the Bridge
API, the MCP tools, the WebSocket and the runtime.

| Module | Concern |
|---|---|
| `access` | Who the caller is, access rules, the event log |
| `repositories` | Repository accessors |
| `events` | Events written in the transaction, announced after the commit |
| `views` | API representations |
| `hello` | The handshake: versions, agent identity |
| `conversations` | Conversations |
| `messages` | Messages: idempotent send, list, deliver |
| `delivery` | Acknowledge, fail, retry |
| `streaming` | Streamed messages: deltas and finalize |
| `task_base` | Task transitions and leases |
| `tasks` | Tasks of the requester and the user |
| `task_work` | Claim, progress, complete, fail under a lease |
| `approvals` | Approval requests and decisions |
| `sweeps` | Expired leases, deadlines and approvals; retention; restart recovery |
| `authorization` | What revoking, rotating, editing or disconnecting stops |
| `event_reads` | Reading the event log for one reader |
| `inbox` | The inbox of an MCP-only agent |
| `context` | The Workspace Context Service |
| `ui_control`, `ui_refs` | Agent interface control: plan an action, resolve its object |
"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.events import EventBus
from app.runtime.agents import AgentRuntime
from app.runtime.bridge_state import BridgeState
from app.services.bridge.approvals import ApprovalService
from app.services.bridge.authorization import REASON, BridgeWithdrawal
from app.services.bridge.context import ContextService
from app.services.bridge.conversations import ConversationService
from app.services.bridge.delivery import DeliveryService
from app.services.bridge.event_reads import EventReadService, sees
from app.services.bridge.hello import HelloService
from app.services.bridge.inbox import InboxService
from app.services.bridge.messages import MessageService
from app.services.bridge.streaming import MessageStreamService
from app.services.bridge.sweeps import SweepService
from app.services.bridge.task_work import TaskWorkService
from app.services.bridge.tasks import TaskService
from app.services.bridge.ui_control import UiControlService


class BridgeServices:
    """
    The Bridge services of one unit of work.

    Attributes:
        hello: The handshake.
        conversations: Conversations.
        messages: Messages.
        delivery: Acknowledging, failing and retrying messages.
        streams: Streamed messages.
        tasks: Tasks of the requester and the user.
        work: Lease-holding task operations.
        approvals: Approvals.
        events: Event log reads.
        context: Workspace context.
        sweeps: Time-driven rules and recovery.
        inbox: The MCP inbox.
        ui: Agent interface control.
    """

    def __init__(self, session: AsyncSession, bus: EventBus, runtime: AgentRuntime, state: BridgeState):
        self.hello = HelloService(session, bus, runtime, state)
        self.conversations = ConversationService(session, bus, runtime, state)
        self.messages = MessageService(session, bus, runtime, state)
        self.delivery = DeliveryService(session, bus, runtime, state)
        self.streams = MessageStreamService(session, bus, runtime, state)
        self.tasks = TaskService(session, bus, runtime, state)
        self.work = TaskWorkService(session, bus, runtime, state)
        self.approvals = ApprovalService(session, bus, runtime, state)
        self.events = EventReadService(session, bus, runtime, state)
        self.context = ContextService(session, bus, runtime, state)
        self.sweeps = SweepService(session, bus, runtime, state)
        self.inbox = InboxService(session, bus, runtime, state)
        self.ui = UiControlService(session, bus, runtime, state)


__all__ = ['BridgeServices', 'BridgeWithdrawal', 'REASON', 'sees']
