"""
Outgoing webhooks (`docs/guides/webhooks.md`): the user creates,
changes, tests and removes them and reads their delivery log. Agents
cannot manage webhooks, since a webhook sends workspace events out of
the machine.
"""

from typing import List

from fastapi import APIRouter, Depends, Query, Request, Response, status

from app.api.deps import ContainerDep, SessionDep
from app.api.v1.settings import refuse_agent_transport
from app.core.webhooks import EVENTS
from app.runtime.webhooks import refused_ports
from app.schemas.webhook import DeliveryRead, WebhookCreate, WebhookEventRead, WebhookRead, WebhookSecret, WebhookUpdate
from app.services.webhooks.service import WebhookService


def user_only(request: Request) -> None:
    """
    Refuse requests that arrive through an agent transport.
    """

    refuse_agent_transport(request, 'webhooks', 'Webhooks')


router = APIRouter(prefix='/webhooks', tags=['webhooks'], dependencies=[Depends(user_only)])


def service(session: SessionDep, container: ContainerDep) -> WebhookService:
    return WebhookService(session, container.settings, refused_ports(container))


def wake(container) -> None:
    """
    Send what is due now instead of at the next tick.
    """

    event = getattr(container, 'webhook_wake', None)

    if event is not None:
        event.set()


@router.get('/events', response_model=List[WebhookEventRead])
async def webhook_events() -> List[WebhookEventRead]:
    """
    The events a webhook can subscribe to.
    """

    return [WebhookEventRead(type=name, description=text) for name, text in EVENTS.items()]


@router.get('', response_model=List[WebhookRead])
async def list_webhooks(session: SessionDep, container: ContainerDep) -> List[WebhookRead]:
    return await service(session, container).list()


@router.post('', response_model=WebhookSecret, status_code=status.HTTP_201_CREATED)
async def create_webhook(payload: WebhookCreate, session: SessionDep, container: ContainerDep) -> WebhookSecret:
    """
    Create a webhook; the answer holds its signing secret, shown once.
    """

    return await service(session, container).create(payload)


@router.patch('/{webhook_id}', response_model=WebhookRead)
async def update_webhook(webhook_id: int, payload: WebhookUpdate, session: SessionDep, container: ContainerDep) -> WebhookRead:
    return await service(session, container).update(webhook_id, payload)


@router.post('/{webhook_id}/rotate', response_model=WebhookSecret)
async def rotate_secret(webhook_id: int, session: SessionDep, container: ContainerDep) -> WebhookSecret:
    """
    A new signing secret, shown once; the old one stops working.
    """

    return await service(session, container).rotate(webhook_id)


@router.delete('/{webhook_id}', status_code=status.HTTP_204_NO_CONTENT)
async def delete_webhook(webhook_id: int, session: SessionDep, container: ContainerDep) -> Response:
    await service(session, container).delete(webhook_id)

    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get('/{webhook_id}/deliveries', response_model=List[DeliveryRead])
async def list_deliveries(webhook_id: int, session: SessionDep, container: ContainerDep, limit: int = Query(default=50, ge=1, le=200)) -> List[DeliveryRead]:
    """
    The newest deliveries with their status, attempts and payload.
    """

    return await service(session, container).deliveries(webhook_id, limit)


@router.post('/{webhook_id}/deliveries/{delivery_id}/redeliver', response_model=DeliveryRead)
async def redeliver(webhook_id: int, delivery_id: int, session: SessionDep, container: ContainerDep) -> DeliveryRead:
    """
    Send a delivery again now, with the same delivery id.
    """

    result = await service(session, container).redeliver(webhook_id, delivery_id)
    wake(container)

    return result


@router.post('/{webhook_id}/ping', response_model=DeliveryRead, status_code=status.HTTP_202_ACCEPTED)
async def ping(webhook_id: int, session: SessionDep, container: ContainerDep) -> DeliveryRead:
    """
    Queue a signed `ping` delivery to test the receiver.
    """

    result = await service(session, container).ping(webhook_id)
    wake(container)

    return result
