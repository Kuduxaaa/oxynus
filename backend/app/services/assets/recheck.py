"""
Scheduled active re-check of a vault's assets (`docs/guides/assets.md`,
"Re-check on a schedule").

A vault can ask for its in-scope hosts to be checked again every few
hours with the active discovery steps it chooses: Scan ports, Collect
certificates, Probe web services and Find WebSockets. Each run goes
through exactly the same code as the buttons in Assets › Discover, so
the scope, the excluded networks, the engagement rules and the
emergency stop are checked at that moment, host by host; nothing
authorised when the plan was saved carries over. A step that is
refused or fails is recorded with the reason and the next step still
runs. Assets new to the inventory after a run raise one notification.
The plan and the last run are kept per vault as an app setting; turning
the re-check on, changing it and running it now are the user's.
"""

import asyncio

from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Dict, List, Optional

from sqlalchemy import func, select

from app.core.agents.context import in_agent_call
from app.core.exceptions import NotFoundError, PermissionDeniedError, PhantomError
from app.models import AppSetting
from app.models.research_asset import ResearchAsset
from app.repositories import AppSettingRepository
from app.schemas.assets.recheck import RecheckOutcome, RecheckPlan, RecheckRead, RecheckRun
from app.services.assets.certificates import collect as collect_certificates
from app.services.assets.facade import AssetServices
from app.services.assets.ports import scan_vault
from app.services.assets.probe import probe_hosts
from app.services.assets.websockets import find_websockets
from app.services.notifications import notify
from app.services.proxy_service import ProxyService
from app.utils.logger import logger


PREFIX = 'assets.recheck.'

TICK_SECONDS = 300


def key(vault_id: int) -> str:
    return f'{PREFIX}{vault_id}'


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def parse(value: Optional[Dict[str, Any]]) -> RecheckRead:
    """
    The stored plan and last run, or an empty plan when nothing (valid)
    is stored.
    """

    try:
        return RecheckRead.model_validate(value or {})

    except ValueError:
        logger.warning('A stored asset re-check plan is not valid any more; it is off')

        return RecheckRead()


def next_run(plan: RecheckRead, after: Optional[datetime]) -> Optional[datetime]:
    """
    When the plan runs next: off when every_hours is 0, now when it never
    ran.
    """

    if plan.every_hours <= 0:
        return None

    if after is None:
        return utc_now()

    if after.tzinfo is None:
        after = after.replace(tzinfo=timezone.utc)

    return after + timedelta(hours=plan.every_hours)


async def read_plan(session: Any, vault_id: int) -> RecheckRead:
    """
    A vault's re-check plan, when it runs next and its last run.
    """

    setting = await AppSettingRepository(session).get_by_key(key(vault_id))
    plan = parse(setting.value if setting is not None else None)
    plan.next_run_at = next_run(plan, plan.last_run.started_at if plan.last_run else None)

    return plan


async def save(session: Any, vault_id: int, plan: RecheckRead) -> None:
    value = plan.model_dump(mode='json', exclude={'next_run_at'})
    await AppSettingRepository(session).put(key(vault_id), value)
    await session.commit()


async def set_plan(session: Any, vault_id: int, payload: RecheckPlan) -> RecheckRead:
    """
    Save a vault's plan, keeping its last run.

    Raises:
        PermissionDeniedError: An agent asked.
    """

    if in_agent_call():
        raise PermissionDeniedError('Scheduling active discovery is a decision for the user', details={'action': 'asset_recheck'})

    current = await read_plan(session, vault_id)
    plan = RecheckRead(every_hours=payload.every_hours, steps=list(dict.fromkeys(payload.steps)), last_run=current.last_run)
    await save(session, vault_id, plan)

    return await read_plan(session, vault_id)


async def count_assets(session: Any, vault_id: int) -> int:
    return int((await session.execute(select(func.count(ResearchAsset.id)).where(ResearchAsset.vault_id == vault_id))).scalar_one())


async def run_step(step: str, facade: AssetServices, vault: Any, container: Any) -> RecheckOutcome:
    """
    One discovery step, the same call the Discover menu makes.
    """

    container.safety.check('scan')

    if step == 'ports':
        result, _imported = await scan_vault(facade, vault, container.engagement, None)

        return RecheckOutcome(step='ports', done=len(result.scanned), skipped=[f'{host}: {reason}' for host, reason in result.skipped])

    if step == 'certificates':
        result = await collect_certificates(facade, vault, container.engagement, None)

        return RecheckOutcome(step='certificates', done=len(result['certificates']), skipped=[f'{item["host"]}: {item["reason"]}' for item in result['skipped']])

    if step == 'websockets':
        result = await find_websockets(facade, vault, container.engagement, None)

        return RecheckOutcome(step='websockets', done=len(result['found']), skipped=[f'{item["host"]}: {item["reason"]}' for item in result['skipped']])

    proxy = ProxyService(facade.session, facade.bus, container.safety, container.engagement)
    probe, _synced = await probe_hosts(proxy, facade, vault.id, None)

    return RecheckOutcome(step='probe', done=len(probe.answered), skipped=[f'{host}: {reason}' for host, reason in probe.failed])


async def run_recheck(session: Any, container: Any, vault_id: int, trigger: str) -> RecheckRead:
    """
    Run a vault's plan once and record the run.

    Raises:
        PermissionDeniedError: An agent asked for a manual run.
        NotFoundError: The vault does not exist.
    """

    if trigger == 'manual' and in_agent_call():
        raise PermissionDeniedError('Running active discovery is a decision for the user', details={'action': 'asset_recheck'})

    facade = AssetServices(session, container.bus)
    vault = await facade.inventory.vault(vault_id)
    plan = await read_plan(session, vault_id)
    run = RecheckRun(started_at=utc_now(), trigger=trigger)
    before = await count_assets(session, vault_id)

    for step in plan.steps:
        try:
            run.outcomes.append(await run_step(step, facade, vault, container))

        except PhantomError as error:
            await session.rollback()
            await session.refresh(vault)
            run.outcomes.append(RecheckOutcome(step=step, error=str(error)))

        except Exception as error:
            logger.exception('Asset re-check step %s of vault %s failed', step, vault_id)
            await session.rollback()
            await session.refresh(vault)
            run.outcomes.append(RecheckOutcome(step=step, error=f'{type(error).__name__}: the step failed'))

    run.created = max(0, await count_assets(session, vault_id) - before)
    plan.last_run = run
    await save(session, vault_id, plan)

    if run.created:
        await notify(session, container.bus, vault_id, 'new_assets', f'{run.created} new asset{"s" if run.created != 1 else ""} found by the re-check', 'Found by the scheduled active re-check; review them in Assets.', '/assets?review=discovered', f'assets:{vault_id}')
        await session.commit()

    return await read_plan(session, vault_id)


async def due_vaults(session: Any, moment: datetime) -> List[int]:
    """
    Vaults whose plan is on and due.
    """

    rows = (await session.execute(select(AppSetting.key, AppSetting.value).where(AppSetting.key.like(f'{PREFIX}%')))).all()
    due: List[int] = []

    for name, value in rows:
        try:
            vault_id = int(name[len(PREFIX):])

        except ValueError:
            continue

        plan = parse(value)

        if plan.every_hours <= 0:
            continue

        when = next_run(plan, plan.last_run.started_at) if plan.last_run else None

        if when is None or when <= moment:
            due.append(vault_id)

    return sorted(due)


async def recheck_due(container: Any, clock: Callable[[], datetime] = utc_now) -> int:
    """
    Run every due plan once; how many ran. The plan of a vault that no
    longer exists is removed.
    """

    async with container.session_factory() as session:
        ids = await due_vaults(session, clock())

    ran = 0

    for vault_id in ids:
        try:
            async with container.session_factory() as session:
                await run_recheck(session, container, vault_id, 'schedule')

            ran += 1

        except NotFoundError:
            async with container.session_factory() as session:
                setting = await AppSettingRepository(session).get_by_key(key(vault_id))

                if setting is not None:
                    await session.delete(setting)
                    await session.commit()

        except Exception:
            logger.exception('Scheduled asset re-check of vault %s failed', vault_id)

    return ran


async def follow_asset_recheck(container: Any) -> None:
    """
    Look for due plans every few minutes.
    """

    while True:
        await asyncio.sleep(TICK_SECONDS)
        await recheck_due(container)
