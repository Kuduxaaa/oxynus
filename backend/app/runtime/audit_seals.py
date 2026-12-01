"""
Sealing the audit trail every minute (`app.core.audit_chain`).
"""

import asyncio

from typing import Any

from app.services.agents.audit_seals import AuditSeals
from app.utils.logger import logger


SEAL_SECONDS = 60.0


async def follow_audit_seals(container: Any) -> None:
    """
    Seal new audit rows until cancelled.
    """

    while True:
        try:
            async with container.session_factory() as session:
                await AuditSeals(session).seal()

        except asyncio.CancelledError:
            raise

        except Exception:
            logger.warning('The audit trail could not be sealed', exc_info=True)

        await asyncio.sleep(SEAL_SECONDS)
