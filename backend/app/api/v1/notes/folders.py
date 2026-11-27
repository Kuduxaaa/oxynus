"""
Note folder endpoints.

Registered before `/notes/{note_id}`, so `/notes/folders` is not read as
an id.
"""

from typing import List

from fastapi import APIRouter, Response, status as http

from app.api.deps import Notes
from app.schemas.notes import FolderCreate, FolderRead, FolderUpdate


router = APIRouter(prefix='/vaults/{vault_id}/notes/folders', tags=['notes'])


@router.get('', response_model=List[FolderRead])
async def list_folders(vault_id: int, notes: Notes) -> List[FolderRead]:
    """
    Every folder of the vault by name, with `parent_id` to build the tree
    and the active notes each holds directly.
    """

    return await notes.folders.list(vault_id)


@router.post('', response_model=FolderRead, status_code=http.HTTP_201_CREATED)
async def create_folder(vault_id: int, payload: FolderCreate, notes: Notes) -> FolderRead:
    """
    Create a folder; names are unique among siblings (409 otherwise).
    """

    return await notes.folders.create(vault_id, payload)


@router.patch('/{folder_id}', response_model=FolderRead)
async def update_folder(vault_id: int, folder_id: int, payload: FolderUpdate, notes: Notes) -> FolderRead:
    """
    Rename a folder or move it with everything inside it.
    """

    return await notes.folders.update(vault_id, folder_id, payload)


@router.delete('/{folder_id}', status_code=http.HTTP_204_NO_CONTENT)
async def delete_folder(vault_id: int, folder_id: int, notes: Notes) -> Response:
    """
    Delete a folder; its notes and subfolders move to its parent.
    """

    await notes.folders.delete(vault_id, folder_id)

    return Response(status_code=http.HTTP_204_NO_CONTENT)
