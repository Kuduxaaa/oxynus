"""
The audit trail, the permission model and the connection status.
"""

from typing import Literal, Optional

from fastapi import APIRouter, Query

from app.api.deps import Connections
from app.api.v1.connections.guard import UserOnly
from app.core.agents.permissions import applicable_matrix
from app.core.agents.presets import DEFAULT_PRESET, describe
from app.core.agents.rules import HARD_RULES
from app.repositories import AuditFilter
from app.schemas.connections import AuditPage, ConnectionsStatus, PermissionModel, PresetRead


router = APIRouter(prefix='/connections', tags=['connections'], dependencies=UserOnly)


@router.get('/status', response_model=ConnectionsStatus)
async def connection_status(connections: Connections) -> ConnectionsStatus:
    """
    Authentication mode (`dev_mode` drives the interface banner), token,
    agent and stream counts, audited operations of the last 24 hours.
    """

    return await connections.registry.status()


@router.get('/permissions', response_model=PermissionModel)
async def permission_model() -> PermissionModel:
    """
    Grantable actions per resource, the presets and the hard rules.
    """

    return PermissionModel(
        applicable     = applicable_matrix(),
        presets        = [PresetRead.model_validate(item) for item in describe()],
        default_preset = DEFAULT_PRESET,
        hard_rules     = list(HARD_RULES),
    )


@router.get('/activity', response_model=AuditPage)
async def activity(
    connections: Connections,
    agent_id:    Optional[str] = Query(default=None, max_length=24),
    token_id:    Optional[int] = Query(default=None, ge=1),
    vault_id:    Optional[int] = Query(default=None, ge=1),
    outcome:     Optional[Literal['ok', 'denied', 'error']] = None,
    before:      Optional[int] = Query(default=None, ge=1),
    limit:       int = Query(default=50, ge=1, le=200),
) -> AuditPage:
    """
    Audited operations, newest first; `next_before` continues the page.
    """

    agent = await connections.registry.agent(agent_id) if agent_id else None

    return await connections.audit.page(AuditFilter(
        agent_id  = agent.id if agent is not None else None,
        token_id  = token_id,
        vault_id  = vault_id,
        outcome   = outcome,
        before_id = before,
        limit     = limit,
    ))
