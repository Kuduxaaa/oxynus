"""
Vault and target endpoints.

Targets are nested under their vault: the vault is the context of every
research resource, which makes ownership checks explicit in the URL.
"""

from typing import List, Optional

from fastapi import APIRouter, Query, Response, status
from pydantic import BaseModel, Field

from app.api.deps import ContainerDep, SessionDep, Targets, Vaults
from app.api.v1.connections.guard import UserOnly
from app.services.sample_vault import SampleVaultService
from app.services.executive_summary import ExecutiveSummary, ExecutiveSummaryService, summary_markdown
from app.services.vault_avatars import VaultAvatarService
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


@router.post('/sample', response_model=VaultRead, status_code=status.HTTP_201_CREATED, dependencies=UserOnly)
async def create_sample_vault(session: SessionDep, container: ContainerDep, vaults: Vaults) -> VaultRead:
    """
    Build the sample lab vault (scope on this machine's lab names only, a
    target, three findings, a linked note and a report draft) to explore
    Phantom; 409 when it already exists.
    """

    vault = await SampleVaultService(session, container.bus).create()

    return await vaults.read(await vaults.get(vault.id))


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


class AvatarUpload(BaseModel):
    """
    A picture as base64 or a `data:` URL; PNG, JPEG, WebP or GIF, at most
    256 KB once decoded.
    """

    data: str = Field(min_length=8, max_length=360_000)


@router.get('/{vault_id}/avatar')
async def get_avatar(vault_id: int, session: SessionDep, container: ContainerDep) -> Response:
    """
    The vault's picture; its address carries `?v=<avatar_version>`, so it
    is cached until it changes.
    """

    data, mime = await VaultAvatarService(session, container.bus).read(vault_id)

    return Response(data, media_type=mime, headers={
        'Cache-Control': 'private, max-age=31536000, immutable',
        'X-Content-Type-Options': 'nosniff',
        'Content-Security-Policy': "default-src 'none'",
    })


@router.put('/{vault_id}/avatar', response_model=VaultRead, dependencies=UserOnly)
async def set_avatar(vault_id: int, payload: AvatarUpload, session: SessionDep, container: ContainerDep) -> VaultRead:
    """
    Set an uploaded picture (user only).
    """

    return await VaultAvatarService(session, container.bus).upload(vault_id, payload.data)


@router.post('/{vault_id}/avatar/program', response_model=VaultRead, dependencies=UserOnly)
async def avatar_from_program(vault_id: int, session: SessionDep, container: ContainerDep) -> VaultRead:
    """
    Take the picture of the program linked to the vault, downloaded once
    over HTTPS (user only); `404` when there is none.
    """

    return await VaultAvatarService(session, container.bus).from_program(vault_id, getattr(container, 'avatar_transport', None))


@router.delete('/{vault_id}/avatar', response_model=VaultRead, dependencies=UserOnly)
async def delete_avatar(vault_id: int, session: SessionDep, container: ContainerDep) -> VaultRead:
    """
    Remove the picture; the vault shows its colour or initials again.
    """

    return await VaultAvatarService(session, container.bus).remove(vault_id)


@router.get('/{vault_id}/executive-summary', response_model=ExecutiveSummary)
async def executive_summary(vault_id: int, session: SessionDep, container: ContainerDep) -> ExecutiveSummary:
    """
    Open risk, the twelve-week trend, remediation progress, coverage and
    scope of a vault, computed from its records now.
    """

    return await ExecutiveSummaryService(session, container.bus).summary(vault_id)


@router.get('/{vault_id}/executive-summary/export')
async def export_executive_summary(vault_id: int, session: SessionDep, container: ContainerDep) -> Response:
    """
    The executive summary as a Markdown document.
    """

    summary = await ExecutiveSummaryService(session, container.bus).summary(vault_id)

    return Response(
        content    = summary_markdown(summary).encode('utf-8'),
        media_type = 'text/markdown; charset=utf-8',
        headers    = {'Content-Disposition': f'attachment; filename="executive-summary-{vault_id}.md"', 'X-Content-Type-Options': 'nosniff', 'Cache-Control': 'no-store'},
    )
