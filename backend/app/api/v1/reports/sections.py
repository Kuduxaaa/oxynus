"""
Report section endpoints: add, change, remove, reorder, refresh, and the
section history (list kept versions, restore one). Every change refuses a
final report with `409`.
"""

from typing import List

from fastapi import APIRouter, Response, status as http

from app.api.deps import Reports
from app.schemas.reports import ReportRead, SectionCreate, SectionOrder, SectionRead, SectionUpdate
from app.schemas.reports.revision import RevisionRead


router = APIRouter(prefix='/vaults/{vault_id}/reports/{report_id}/sections', tags=['reports'])


@router.post('', response_model=SectionRead, status_code=http.HTTP_201_CREATED)
async def add_section(vault_id: int, report_id: int, payload: SectionCreate, reports: Reports) -> SectionRead:
    """
    Add a section at `position` (default: the end). A finding section
    needs `finding_id`; `note_id` embeds a note by reference.
    """

    return await reports.sections.add(vault_id, report_id, payload)


@router.put('/order', response_model=ReportRead)
async def reorder_sections(vault_id: int, report_id: int, payload: SectionOrder, reports: Reports) -> ReportRead:
    """
    Put the sections in a new order; every section id exactly once.
    """

    return await reports.sections.reorder(vault_id, report_id, payload)


@router.patch('/{section_id}', response_model=SectionRead)
async def update_section(vault_id: int, report_id: int, section_id: int, payload: SectionUpdate, reports: Reports) -> SectionRead:
    """
    Change a section's title, body, inclusion, embedded note or evidence.
    """

    return await reports.sections.change(vault_id, report_id, section_id, payload)


@router.post('/{section_id}/refresh', response_model=SectionRead)
async def refresh_section(vault_id: int, report_id: int, section_id: int, reports: Reports) -> SectionRead:
    """
    Take a finding section's title from its finding again and add
    requests newly linked to the finding to its evidence.
    """

    return await reports.sections.refresh(vault_id, report_id, section_id)


@router.get('/{section_id}/revisions', response_model=List[RevisionRead])
async def section_revisions(vault_id: int, report_id: int, section_id: int, reports: Reports) -> List[RevisionRead]:
    """
    The section's kept versions, newest first.
    """

    return await reports.revisions.list(vault_id, report_id, section_id)


@router.post('/{section_id}/revisions/{revision_id}/restore', response_model=SectionRead)
async def restore_revision(vault_id: int, report_id: int, section_id: int, revision_id: int, reports: Reports) -> SectionRead:
    """
    Put a kept version back; the text it replaces is kept first.
    """

    return await reports.revisions.restore(vault_id, report_id, section_id, revision_id)


@router.delete('/{section_id}', status_code=http.HTTP_204_NO_CONTENT)
async def delete_section(vault_id: int, report_id: int, section_id: int, reports: Reports) -> Response:
    """
    Delete a section and its comments.
    """

    await reports.sections.remove(vault_id, report_id, section_id)

    return Response(status_code=http.HTTP_204_NO_CONTENT)
