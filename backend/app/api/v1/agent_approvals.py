"""
Agent approvals (`docs/guides/agent-approvals.md`): the user's interface
decides them; agents only cause requests by trying to start work.
"""

from typing import List, Optional

from fastapi import APIRouter, Query

from app.api.deps import ContainerDep, SessionDep
from app.api.v1.connections.guard import UserOnly
from app.schemas.agent_approval import AgentApprovalRead, ApprovalDecision, ApprovalMode
from app.services.agent_approvals import AgentApprovalService


router = APIRouter(tags=['agent-approvals'], dependencies=UserOnly)


def service(session: SessionDep, container: ContainerDep) -> AgentApprovalService:
    return AgentApprovalService(session, container.bus, container.settings.AGENT_APPROVALS)


@router.get('/agent-approvals/mode', response_model=ApprovalMode)
async def approval_mode(session: SessionDep, container: ContainerDep) -> ApprovalMode:
    """
    Whether agents ask before starting scans and attacks.
    """

    return await service(session, container).mode()


@router.put('/agent-approvals/mode', response_model=ApprovalMode)
async def set_approval_mode(payload: ApprovalMode, session: SessionDep, container: ContainerDep) -> ApprovalMode:
    """
    Change it (user only).
    """

    return await service(session, container).set_mode(payload)


@router.get('/agent-approvals', response_model=List[AgentApprovalRead])
async def list_approvals(session: SessionDep, container: ContainerDep, status: Optional[str] = Query(default=None, max_length=12)) -> List[AgentApprovalRead]:
    """
    Requests, newest first; `status=pending` for those waiting.
    """

    return await service(session, container).list(status)


@router.post('/agent-approvals/{approval_id}/decision', response_model=AgentApprovalRead)
async def decide_approval(approval_id: int, payload: ApprovalDecision, session: SessionDep, container: ContainerDep) -> AgentApprovalRead:
    """
    Approve or deny a pending request: an approval lets that agent start
    that operation against that host once, within an hour.
    """

    return await service(session, container).decide(approval_id, payload.approve)
