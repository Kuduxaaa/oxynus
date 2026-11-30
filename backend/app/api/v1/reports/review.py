"""
Review endpoints: reviewer comments and snapshots.
"""

from typing import Annotated, List, Optional

from fastapi import APIRouter, Body, Response, status as http

from app.api.deps import Reports
from app.schemas.reports import CommentCreate, CommentRead, CommentUpdate, SnapshotCreate, SnapshotRead, SnapshotSummary, StatusEventRead


router = APIRouter(prefix='/vaults/{vault_id}/reports/{report_id}', tags=['reports'])


@router.get('/history', response_model=List[StatusEventRead])
async def approval_history(vault_id: int, report_id: int, reports: Reports) -> List[StatusEventRead]:
    """
    The report's approval history: each move through review with who made
    it, whether finalising was forced, and the reviewer's note.
    """

    return await reports.review.history(vault_id, report_id)


@router.get('/comments', response_model=List[CommentRead])
async def list_comments(
    vault_id:   int,
    report_id:  int,
    reports:    Reports,
    section_id: Optional[int] = None,
    resolved:   Optional[bool] = None,
) -> List[CommentRead]:
    """
    A report's comments, oldest first; of one section or resolution
    state when given.
    """

    return await reports.review.comment_list(vault_id, report_id, section_id, resolved)


@router.post('/comments', response_model=CommentRead, status_code=http.HTTP_201_CREATED)
async def add_comment(vault_id: int, report_id: int, payload: CommentCreate, reports: Reports) -> CommentRead:
    """
    Add a reviewer comment on the report or one section; allowed on a
    final report.
    """

    return await reports.review.comment_add(vault_id, report_id, payload)


@router.patch('/comments/{comment_id}', response_model=CommentRead)
async def update_comment(vault_id: int, report_id: int, comment_id: int, payload: CommentUpdate, reports: Reports) -> CommentRead:
    """
    Edit a comment, resolve (`resolved: true`) or reopen it.
    """

    return await reports.review.comment_change(vault_id, report_id, comment_id, payload)


@router.delete('/comments/{comment_id}', status_code=http.HTTP_204_NO_CONTENT)
async def delete_comment(vault_id: int, report_id: int, comment_id: int, reports: Reports) -> Response:
    """
    Delete a comment.
    """

    await reports.review.comment_remove(vault_id, report_id, comment_id)

    return Response(status_code=http.HTTP_204_NO_CONTENT)


@router.get('/snapshots', response_model=List[SnapshotSummary])
async def list_snapshots(vault_id: int, report_id: int, reports: Reports) -> List[SnapshotSummary]:
    """
    A report's snapshots without their content, newest first.
    """

    return await reports.review.snapshot_list(vault_id, report_id)


@router.post('/snapshots', response_model=SnapshotRead, status_code=http.HTTP_201_CREATED)
async def create_snapshot(
    vault_id:  int,
    report_id: int,
    reports:   Reports,
    payload:   Annotated[Optional[SnapshotCreate], Body()] = None,
) -> SnapshotRead:
    """
    Freeze the report as it renders now: document, Markdown, checksum.
    The body (`{label}`) is optional.
    """

    return await reports.review.snapshot_create(vault_id, report_id, payload or SnapshotCreate())


@router.get('/snapshots/{snapshot_id}', response_model=SnapshotRead)
async def get_snapshot(vault_id: int, report_id: int, snapshot_id: int, reports: Reports) -> SnapshotRead:
    """
    One snapshot with its Markdown.
    """

    return await reports.review.snapshot_get(vault_id, report_id, snapshot_id)
