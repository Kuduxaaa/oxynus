"""
Typed scope entries of a vault (`docs/guides/vaults.md`).
"""

from typing import List

from fastapi import APIRouter, Response

from app.api.deps import Scope
from app.schemas.scope import ScopeEntryInput, ScopeEntryPatch, ScopeEntryRead


router = APIRouter(tags=['scope'])


@router.get('/vaults/{vault_id}/scope/entries', response_model=List[ScopeEntryRead])
async def list_entries(vault_id: int, scope: Scope) -> List[ScopeEntryRead]:
    """
    Every scope entry of the vault, each with whether it applies today.
    """

    return await scope.list(vault_id)


@router.post('/vaults/{vault_id}/scope/entries', response_model=ScopeEntryRead, status_code=201)
async def add_entry(vault_id: int, payload: ScopeEntryInput, scope: Scope) -> ScopeEntryRead:
    """
    Add an entry; the scope in effect is recomputed and the policy
    version bumped when it changes. Agents may add exclusions only.
    """

    return await scope.add(vault_id, payload)


@router.patch('/vaults/{vault_id}/scope/entries/{entry_id}', response_model=ScopeEntryRead)
async def update_entry(vault_id: int, entry_id: int, payload: ScopeEntryPatch, scope: Scope) -> ScopeEntryRead:
    """
    Change an entry (user only).
    """

    return await scope.update(vault_id, entry_id, payload)


@router.delete('/vaults/{vault_id}/scope/entries/{entry_id}', status_code=204)
async def remove_entry(vault_id: int, entry_id: int, scope: Scope) -> Response:
    """
    Remove an entry. Agents may remove inclusions only.
    """

    await scope.remove(vault_id, entry_id)

    return Response(status_code=204)
