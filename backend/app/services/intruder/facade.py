"""
The Intruder services of one unit of work.
"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.events import EventBus
from app.runtime.intruder import IntruderRuntime
from app.services.intruder.attack_service import AttackService
from app.services.intruder.control import AttackControl
from app.services.intruder.policy import IntruderPolicyService
from app.services.intruder.result_export import AttackResultExport
from app.services.intruder.result_service import AttackResultService


class IntruderServices:
    """
    Attacks, their lifecycle, results, exports and the agent policy,
    bound to one session.

    Attributes:
        attacks: Drafts and lookups.
        control: Start, pause, resume, cancel.
        results: Result pages, details and saving.
        exports: CSV and JSON lines exports.
        policy: The `intruder.agents` setting.
    """

    def __init__(self, session: AsyncSession, bus: EventBus, runtime: IntruderRuntime):
        self.attacks = AttackService(session, bus, runtime)
        self.control = AttackControl(session, bus, runtime)
        self.results = AttackResultService(session, bus, runtime)
        self.exports = AttackResultExport(session, bus, runtime)
        self.policy = IntruderPolicyService(session, bus)
