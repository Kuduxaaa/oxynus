"""
Scheduled active re-check endpoints (`docs/guides/assets.md`, "Re-check
on a schedule"). Reading the plan is open to agents; saving it and
running it now are the user's.
"""

from fastapi import APIRouter

from app.api.deps import Assets, ContainerDep
from app.api.v1.connections.guard import UserOnly
from app.runtime.safety import refuse_if_halted
from app.schemas.assets.recheck import RecheckPlan, RecheckRead
from app.services.assets.recheck import read_plan, run_recheck, set_plan


router = APIRouter(prefix='/vaults/{vault_id}/assets', tags=['assets'])


@router.get('/recheck', response_model=RecheckRead)
async def get_recheck(vault_id: int, assets: Assets) -> RecheckRead:
    """
    The vault's re-check plan, when it runs next and its last run.
    """

    await assets.inventory.vault(vault_id)

    return await read_plan(assets.session, vault_id)


@router.put('/recheck', response_model=RecheckRead, dependencies=UserOnly)
async def put_recheck(vault_id: int, payload: RecheckPlan, assets: Assets) -> RecheckRead:
    """
    Turn the re-check on or off, or change how often and with what.
    """

    await assets.inventory.vault(vault_id)

    return await set_plan(assets.session, vault_id, payload)


@router.post('/recheck/run', response_model=RecheckRead, dependencies=UserOnly)
async def run_recheck_now(vault_id: int, assets: Assets, container: ContainerDep) -> RecheckRead:
    """
    Run the plan's steps once now, under the scope and engagement rules.
    """

    refuse_if_halted(container.safety, 'scan')

    return await run_recheck(assets.session, container, vault_id, 'manual')
