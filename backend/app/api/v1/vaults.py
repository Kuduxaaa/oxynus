"""
Vault and target endpoints.

Targets are nested under their vault: the vault is the context of every
research resource, which makes ownership checks explicit in the URL.
"""

from typing import List, Optional

from fastapi import APIRouter, Query, status

from app.api.deps import ContainerDep, SessionDep, Targets, Vaults
from app.api.v1.connections.guard import UserOnly
from app.services.vault_data_policy import VaultDataPolicyService
from app.models import TargetStatus
from app.schemas.target import TargetCreate, TargetRead, TargetUpdate
from app.schemas.vault import VaultCreate, VaultDataPolicy, VaultRead, VaultUpdate


router = APIRouter(prefix='/vaults', tags=['vaults'])


@router.get('', response_model=List[VaultRead])
async def list_vaults(vaults: Vaults) -> List[VaultRead]:
    """
    List vaults with statistics.
    """

    return await vaults.list()


@router.post('', response_model=VaultRead, status_code=status.HTTP_201_CREATED)
async def create_vault(payload: VaultCreate, vaults: Vaults) -> VaultRead:
    """
    Create a vault.
    """

    return await vaults.create(payload)


@router.get('/{vault_id}', response_model=VaultRead)
async def get_vault(vault_id: int, vaults: Vaults) -> VaultRead:
    """
    Get one vault with statistics.
    """

    return await vaults.read(await vaults.get(vault_id))


@router.patch('/{vault_id}', response_model=VaultRead)
async def update_vault(vault_id: int, payload: VaultUpdate, vaults: Vaults) -> VaultRead:
    """
    Update a vault.
    """

    return await vaults.update(vault_id, payload)


@router.delete('/{vault_id}', status_code=status.HTTP_204_NO_CONTENT)
async def delete_vault(vault_id: int, vaults: Vaults) -> None:
    """
    Delete a vault and all of its data.
    """

    await vaults.delete(vault_id)


@router.get('/{vault_id}/targets', response_model=List[TargetRead])
async def list_targets(
    vault_id:      int,
    targets:       Targets,
    target_status: Optional[TargetStatus] = Query(default=None, alias='status'),
    search:        Optional[str] = Query(default=None, max_length=255),
) -> List[TargetRead]:
    """
    List the targets of a vault.
    """

    return await targets.list(vault_id, target_status, search)


@router.post('/{vault_id}/targets', response_model=TargetRead, status_code=status.HTTP_201_CREATED)
async def create_target(vault_id: int, payload: TargetCreate, targets: Targets) -> TargetRead:
    """
    Add a target; rejected with 422 when it is outside the vault scope.
    """

    return await targets.create(vault_id, payload)


@router.patch('/{vault_id}/targets/{target_id}', response_model=TargetRead)
async def update_target(vault_id: int, target_id: int, payload: TargetUpdate, targets: Targets) -> TargetRead:
    """
    Update a target.
    """

    return await targets.update(vault_id, target_id, payload)


@router.delete('/{vault_id}/targets/{target_id}', status_code=status.HTTP_204_NO_CONTENT)
async def delete_target(vault_id: int, target_id: int, targets: Targets) -> None:
    """
    Delete a target with its scans and findings.
    """

    await targets.delete(vault_id, target_id)


@router.get('/{vault_id}/data-policy', response_model=VaultDataPolicy)
async def get_data_policy(vault_id: int, session: SessionDep, container: ContainerDep) -> VaultDataPolicy:
    """
    The vault's retention and secure deletion settings.
    """

    return await VaultDataPolicyService(session, container.bus, container.files.storage).read(vault_id)


@router.put('/{vault_id}/data-policy', response_model=VaultDataPolicy, dependencies=UserOnly)
async def set_data_policy(vault_id: int, payload: VaultDataPolicy, session: SessionDep, container: ContainerDep) -> VaultDataPolicy:
    """
    Change the vault's data policy (user only); its retention applies at
    once.
    """

    return await VaultDataPolicyService(session, container.bus, container.files.storage).change(vault_id, payload)
