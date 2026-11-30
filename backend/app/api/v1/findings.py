"""
Finding endpoints.
"""

from typing import List, Optional

from fastapi import APIRouter, Query, status

from app.api.deps import Findings
from app.models import FindingStatus, Severity
from app.repositories import FindingFilter
from app.schemas.finding import FindingBatch, FindingBatchResult, FindingCreate, FindingEventRead, FindingRead, FindingUpdate


router = APIRouter(prefix='/vaults/{vault_id}/findings', tags=['findings'])


@router.get('', response_model=List[FindingRead])
async def list_findings(
    vault_id:  int,
    findings:  Findings,
    severity:  List[Severity] = Query(default_factory=list),
    state:     List[FindingStatus] = Query(default_factory=list, alias='status'),
    target_id: Optional[int] = None,
    search:    Optional[str] = Query(default=None, max_length=255),
    assignee:  Optional[str] = Query(default=None, max_length=80),
) -> List[FindingRead]:
    """
    List findings, most severe first; `assignee=-` lists the unassigned
    ones.
    """

    criteria = FindingFilter(
        severities = severity,
        statuses   = state,
        target_id  = target_id,
        search     = search,
        assignee   = assignee,
    )

    return await findings.list(vault_id, criteria)


@router.post('', response_model=FindingRead, status_code=status.HTTP_201_CREATED)
async def create_finding(vault_id: int, payload: FindingCreate, findings: Findings) -> FindingRead:
    """
    Record a finding manually.
    """

    return await findings.create(vault_id, payload)


@router.post('/batch', response_model=FindingBatchResult)
async def batch_findings(vault_id: int, payload: FindingBatch, findings: Findings) -> FindingBatchResult:
    """
    Set one status or severity on up to 500 findings of the vault.
    """

    return FindingBatchResult(updated=await findings.batch(vault_id, payload))


@router.get('/{finding_id}', response_model=FindingRead)
async def get_finding(vault_id: int, finding_id: int, findings: Findings) -> FindingRead:
    """
    Get one finding.
    """

    return findings.serialize(await findings.get(vault_id, finding_id))


@router.get('/{finding_id}/history', response_model=List[FindingEventRead])
async def finding_history(vault_id: int, finding_id: int, findings: Findings) -> List[FindingEventRead]:
    """
    The finding's changes of status, severity, CVSS and severity
    rationale, with who made them, oldest first.
    """

    return await findings.history(vault_id, finding_id)


@router.patch('/{finding_id}', response_model=FindingRead)
async def update_finding(vault_id: int, finding_id: int, payload: FindingUpdate, findings: Findings) -> FindingRead:
    """
    Triage or edit a finding.
    """

    return await findings.update(vault_id, finding_id, payload)


@router.delete('/{finding_id}', status_code=status.HTTP_204_NO_CONTENT)
async def delete_finding(vault_id: int, finding_id: int, findings: Findings) -> None:
    """
    Delete a finding.
    """

    await findings.delete(vault_id, finding_id)
