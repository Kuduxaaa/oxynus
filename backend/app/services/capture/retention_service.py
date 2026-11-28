"""
History retention (`proxy.retention`), pruning and storage statistics.

One global policy is saved; each limit applies to every vault's history
separately. A prune deletes flows and their annotations in one
transaction and announces `proxy.pruned {vault_id, deleted, bytes}` when
it deleted something.

Agents may preview a prune (`dry_run`); running one needs the
`http_evidence.delete` grant on the vault. The policy itself is a
privacy setting only the user changes, like the redaction policies.
"""

from datetime import datetime, timezone
from typing import Callable, Dict, List, Optional

from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.agents.context import require
from app.core.agents.permissions import Action, Resource
from app.core.capture.limits import RETENTION_SETTING
from app.core.events import EventBus
from app.core.exceptions import PermissionDeniedError
from app.core.redaction.channel import in_agent_call
from app.models import Vault
from app.repositories import FlowRetentionRepository, VaultRepository, WsSessionRepository
from app.schemas.retention import FlowStats, PruneRequest, PruneResult, RetentionLimits, RetentionPolicy
from app.services.base import BaseService
from app.services.capture.prune_plan import plan_prune
from app.services.setting_service import SettingService
from app.services.vault_service import VaultService
from app.utils.logger import logger


PRUNED_EVENT = 'proxy.pruned'

SkipCounters = Callable[[int], Dict[str, int]]


class RetentionService(BaseService):
    """
    Retention policy, prune and statistics use cases.
    """

    def __init__(self, session: AsyncSession, bus: EventBus, skipped: Optional[SkipCounters] = None):
        super().__init__(session, bus)

        self.vaults = VaultService(session, bus)
        self._skipped = skipped or (lambda vault_id: {})

    @property
    def flows(self) -> FlowRetentionRepository:
        """
        Retention repository bound to this unit of work.
        """

        return FlowRetentionRepository(self.session)

    @property
    def settings(self) -> SettingService:
        """
        Setting service bound to this unit of work.
        """

        return SettingService(self.session, self.bus)

    async def policy(self) -> RetentionPolicy:
        """
        The saved policy.

        Returns:
            Policy from `proxy.retention`; the default (disabled, no
            limits) when unset or no longer valid.
        """

        value = await self.settings.get(RETENTION_SETTING)

        if value is None:
            return RetentionPolicy()

        try:
            return RetentionPolicy.model_validate(value)

        except ValidationError:
            logger.warning('Ignoring saved retention policy that no longer validates')

            return RetentionPolicy()

    async def replace(self, policy: RetentionPolicy) -> RetentionPolicy:
        """
        Save a new policy.

        Args:
            policy: Full replacement.

        Returns:
            The saved policy.

        Raises:
            PermissionDeniedError: The change was requested by an agent.
        """

        if in_agent_call():
            raise PermissionDeniedError(
                'The retention policy can only be changed by the user',
                details = {'setting': RETENTION_SETTING},
            )

        await self.settings.set(RETENTION_SETTING, policy.model_dump(mode='json'))

        return policy

    async def prune(self, vault_id: int, request: PruneRequest) -> PruneResult:
        """
        Apply retention limits to one vault now, or preview them.

        Args:
            vault_id: Vault.
            request: Dry run flag and limits (the saved ones when omitted).

        Returns:
            What was deleted, or would be.

        Raises:
            NotFoundError: If the vault does not exist.
            PermissionDeniedError: An agent without `http_evidence.delete`
                asked for a real prune (a preview needs no grant here).
        """

        if not request.dry_run:
            require(Resource.HTTP_EVIDENCE, Action.DELETE, vault_id)

        await self.vaults.get(vault_id)

        limits = request.limits or (await self.policy()).limits()

        return await self.enforce(vault_id, limits, request.dry_run)

    async def enforce(self, vault_id: int, limits: RetentionLimits, dry_run: bool = False) -> PruneResult:
        """
        Apply limits to a vault known to exist (scheduled runs).

        Args:
            vault_id: Vault.
            limits: Limits to apply.
            dry_run: Count only.

        Returns:
            What was deleted, or would be.
        """

        plan = await plan_prune(self.flows, vault_id, limits, datetime.now(timezone.utc))
        kept = 0 if limits.include_annotated else await self.flows.annotated(vault_id)
        deleted = plan.deleted

        if not dry_run and plan.deleted:
            deleted = await self.flows.delete_matching(plan.match.doomed())
            await self.commit()

            await self.announce(PRUNED_EVENT, {'vault_id': vault_id, 'deleted': deleted, 'bytes': plan.bytes}, vault_id=vault_id)

        return PruneResult(
            vault_id        = vault_id,
            dry_run         = dry_run,
            deleted         = deleted,
            bytes           = plan.bytes,
            by_reason       = plan.by_reason,
            annotated_kept  = kept,
            remaining_flows = plan.total_flows - deleted,
            remaining_bytes = plan.total_bytes - plan.bytes,
            limits          = limits,
        )

    async def stats(self, vault_id: int) -> FlowStats:
        """
        Storage statistics of a vault's history.

        Args:
            vault_id: Vault.

        Returns:
            FlowStats.

        Raises:
            NotFoundError: If the vault does not exist.
        """

        await self.vaults.get(vault_id)

        flows, request_bytes, response_bytes, oldest, newest = await self.flows.totals(vault_id)
        sessions = WsSessionRepository(self.session)
        frame_bytes = await sessions.stored_bytes(vault_id)
        skipped = self._skipped(vault_id)

        return FlowStats(
            vault_id            = vault_id,
            flows               = flows,
            body_bytes          = request_bytes + response_bytes + frame_bytes,
            request_body_bytes  = request_bytes,
            response_body_bytes = response_bytes,
            frame_bytes         = frame_bytes,
            websocket_sessions  = await sessions.count_for_vault(vault_id),
            oldest_at           = oldest,
            newest_at           = newest,
            by_source           = await self.flows.by_source(vault_id),
            annotated           = await self.flows.annotated(vault_id),
            skipped_by_filter   = sum(skipped.values()),
            skipped_by_reason   = dict(skipped),
        )

    async def vault_ids(self) -> List[int]:
        """
        Every vault, for scheduled enforcement.

        Returns:
            Vault ids, ascending.
        """

        vaults = await VaultRepository(self.session).list(order_by=[Vault.id])

        return [vault.id for vault in vaults]
