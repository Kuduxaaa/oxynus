"""
File attachment endpoints (`docs/design/file-attachments.md`): the files
attached to a finding or report, attach, change, detach, and where one
file is attached.
"""

from typing import List

from fastapi import APIRouter, Query, Response, status as http

from app.api.deps import Files
from app.schemas.files import AttachmentCreate, AttachmentKind, AttachmentRead, AttachmentUpdate


router = APIRouter(prefix='/vaults/{vault_id}', tags=['files'])


@router.get('/attachments', response_model=List[AttachmentRead])
async def list_attachments(
    vault_id:  int,
    files:     Files,
    kind:      AttachmentKind,
    object_id: int = Query(ge=1),
) -> List[AttachmentRead]:
    """
    The files attached to one finding or report, newest first.
    """

    return await files.attachments.of_object(vault_id, kind, object_id)


@router.post('/attachments', response_model=AttachmentRead, status_code=http.HTTP_201_CREATED)
async def attach_file(vault_id: int, payload: AttachmentCreate, files: Files, response: Response) -> AttachmentRead:
    """
    Attach a file, pinning its current revision; 200 when the file was
    already attached there and is re-pinned. Announces
    `attachment.updated`.
    """

    attachment, created = await files.attachments.attach(vault_id, payload)

    if not created:
        response.status_code = http.HTTP_200_OK

    return attachment


@router.patch('/attachments/{attachment_id}', response_model=AttachmentRead)
async def update_attachment(vault_id: int, attachment_id: int, payload: AttachmentUpdate, files: Files) -> AttachmentRead:
    """
    Change an attachment's note, or pin the file's current revision.
    """

    return await files.attachments.update(vault_id, attachment_id, payload)


@router.delete('/attachments/{attachment_id}', status_code=http.HTTP_204_NO_CONTENT)
async def detach_file(vault_id: int, attachment_id: int, files: Files) -> Response:
    """
    Detach a file; the file stays. Announces `attachment.deleted`.
    """

    await files.attachments.detach(vault_id, attachment_id)

    return Response(status_code=http.HTTP_204_NO_CONTENT)


@router.get('/files/{file_id}/attachments', response_model=List[AttachmentRead])
async def file_attachments(vault_id: int, file_id: int, files: Files) -> List[AttachmentRead]:
    """
    Where a file is attached, newest first.
    """

    return await files.attachments.of_file(vault_id, file_id)
