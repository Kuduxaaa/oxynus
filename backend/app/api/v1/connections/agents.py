"""
Agent endpoints: the registry, rename and disconnect.
"""

from typing import List

from fastapi import APIRouter

from app.api.deps import Connections
from app.api.v1.connections.guard import UserOnly
from app.schemas.connections import AgentRead, AgentRename


router = APIRouter(prefix='/connections/agents', tags=['connections'], dependencies=UserOnly)


@router.get('', response_model=List[AgentRead])
async def list_agents(connections: Connections) -> List[AgentRead]:
    """
    Every agent, most recently seen first, with declared and granted
    capabilities and its status from real activity.
    """

    return await connections.registry.list()


@router.get('/{agent_id}', response_model=AgentRead)
async def get_agent(agent_id: str, connections: Connections) -> AgentRead:
    """
    One agent.
    """

    return await connections.registry.get(agent_id)


@router.patch('/{agent_id}', response_model=AgentRead)
async def rename_agent(agent_id: str, payload: AgentRename, connections: Connections) -> AgentRead:
    """
    Change an agent's display name.
    """

    return await connections.registry.rename(agent_id, payload)


@router.post('/{agent_id}/disconnect', response_model=AgentRead)
async def disconnect_agent(agent_id: str, connections: Connections) -> AgentRead:
    """
    Mark an agent disconnected and close its open streams. Its next
    request reconnects it; revoke the token to keep it out.
    """

    return await connections.registry.disconnect(agent_id)
