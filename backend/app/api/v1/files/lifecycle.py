"""
File trash endpoints: delete (to the trash), restore and purge.
"""

from fastapi import APIRouter, Response, status as http

from app.api.deps import Files
from app.schemas.files import FileRead


router = APIRouter(prefix='/vaults/{vault_id}/files/{file_id}', tags=['files'])


@router.delete('', response_model=FileRead)
async def trash_file(vault_id: int, file_id: int, files: Files) -> FileRead:
    """
    Move a file to the trash, where it keeps its revisions until it is
    restored or purged.
    """

    return await files.lifecycle.trash(vault_id, file_id)


@router.post('/restore', response_model=FileRead)
async def restore_file(vault_id: int, file_id: int, files: Files) -> FileRead:
    """
    Bring a file back from the trash (as `name (2)` when its name was
    taken meanwhile).
    """

    return await files.lifecycle.restore(vault_id, file_id)


@router.post('/purge', status_code=http.HTTP_204_NO_CONTENT)
async def purge_file(vault_id: int, file_id: int, files: Files) -> Response:
    """
    Delete a trashed file for good, with its revisions; contents nothing
    else references are removed from storage. Announces `file.deleted`.
    """

    await files.lifecycle.purge(vault_id, file_id)

    return Response(status_code=http.HTTP_204_NO_CONTENT)
