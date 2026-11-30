"""
Engagement rules of a vault and the decisions of the engagement gate
(`docs/design/engagement-safety.md`).
"""

from typing import List, Literal, Optional

from fastapi import APIRouter, Query, Request

from app.api.deps import Engagement
from app.api.v1.settings import refuse_agent_transport
from app.schemas.engagement import DecisionRead, EngagementInput, EngagementRead


router = APIRouter(tags=['engagement'])


@router.get('/vaults/{vault_id}/engagement', response_model=EngagementRead)
async def read_engagement(vault_id: int, engagement: Engagement) -> EngagementRead:
    """
    The vault's rules, their version, today's request count and whether
    active work would be refused right now.
    """

    return await engagement.read(vault_id)


@router.put('/vaults/{vault_id}/engagement', response_model=EngagementRead)
async def update_engagement(vault_id: int, payload: EngagementInput, request: Request, engagement: Engagement) -> EngagementRead:
    """
    Replace the vault's rules (user only); bumps the policy version and
    announces `engagement.updated`.
    """

    refuse_agent_transport(request, 'engagement', 'Engagement rules')

    return await engagement.update(vault_id, payload)


@router.get('/vaults/{vault_id}/engagement/decisions', response_model=List[DecisionRead])
async def list_decisions(
    vault_id:   int,
    engagement: Engagement,
    outcome:    Optional[Literal['allowed', 'refused']] = None,
    limit:      int = Query(default=100, ge=1, le=500),
) -> List[DecisionRead]:
    """
    The newest decisions of the engagement gate for the vault.
    """

    return await engagement.decisions(vault_id, outcome, limit)
