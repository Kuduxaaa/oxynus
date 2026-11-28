"""
Deleting chosen flows from a vault's history (`docs/guides/proxy/index.md`).

Registered before the proxy router, so `POST /vaults/{id}/flows/delete`
is never read as a flow id. The whole history is cleared with
`DELETE /vaults/{id}/flows` (proxy router).
"""

from fastapi import APIRouter

from app.api.deps import FlowDeletes
from app.schemas.proxy import FlowDeleteRequest, FlowDeleteResult


router = APIRouter(tags=['proxy'])


@router.post('/vaults/{vault_id}/flows/delete', response_model=FlowDeleteResult)
async def delete_flows(vault_id: int, payload: FlowDeleteRequest, flows: FlowDeletes) -> FlowDeleteResult:
    """
    Delete up to 1000 flows of a vault with their annotations and
    WebSocket frames. Ids of other vaults or unknown ids are ignored.
    """

    return await flows.delete(vault_id, payload.ids)


@router.delete('/vaults/{vault_id}/flows/{flow_id}', response_model=FlowDeleteResult)
async def delete_flow(vault_id: int, flow_id: int, flows: FlowDeletes) -> FlowDeleteResult:
    """
    Delete one flow of a vault with its annotations and WebSocket frames;
    404 when the flow is not in this vault.
    """

    return await flows.delete_one(vault_id, flow_id)
