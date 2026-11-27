"""
Saved view endpoints: list, save, change and delete a vault's views.
"""

from typing import List, Optional

from fastapi import APIRouter, status

from app.api.deps import Annotations
from app.models import ViewModule
from app.schemas.annotations import ViewCreate, ViewRead, ViewUpdate


router = APIRouter(prefix='/vaults/{vault_id}', tags=['annotations'])


@router.get('/views', response_model=List[ViewRead])
async def list_views(vault_id: int, annotations: Annotations, module: Optional[ViewModule] = None) -> List[ViewRead]:
    """
    The vault's saved views, pinned first, optionally of one module.
    """

    return await annotations.views.list(vault_id, module)


@router.post('/views', response_model=ViewRead, status_code=status.HTTP_201_CREATED)
async def create_view(vault_id: int, payload: ViewCreate, annotations: Annotations) -> ViewRead:
    """
    Save a view; its versioned query is validated for its module.
    """

    return await annotations.views.create(vault_id, payload)


@router.patch('/views/{view_id}', response_model=ViewRead)
async def update_view(vault_id: int, view_id: int, payload: ViewUpdate, annotations: Annotations) -> ViewRead:
    """
    Rename, re-query, re-layout or (un)pin a view.
    """

    return await annotations.views.update(vault_id, view_id, payload)


@router.delete('/views/{view_id}', status_code=status.HTTP_204_NO_CONTENT)
async def delete_view(vault_id: int, view_id: int, annotations: Annotations) -> None:
    """
    Delete a view.
    """

    await annotations.views.delete(vault_id, view_id)
