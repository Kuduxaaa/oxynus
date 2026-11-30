"""
In-app notifications (`docs/guides/notifications.md`). Reading and
marking them is for the user's own interface.
"""

from typing import List, Optional

from fastapi import APIRouter, Query

from app.api.deps import ContainerDep, SessionDep
from app.api.v1.connections.guard import UserOnly
from app.schemas.notification import MarkRead, NotificationRead, QuietHours
from app.services.notifications import NotificationService


router = APIRouter(tags=['notifications'], dependencies=UserOnly)


def service(session: SessionDep, container: ContainerDep) -> NotificationService:
    return NotificationService(session, container.bus)


@router.get('/notifications', response_model=List[NotificationRead])
async def list_notifications(session: SessionDep, container: ContainerDep, unread: Optional[bool] = Query(default=None), limit: int = Query(default=100, ge=1, le=500)) -> List[NotificationRead]:
    """
    Newest first; `unread=true` for unread only.
    """

    return await service(session, container).list(unread, limit)


@router.get('/notifications/unread-count')
async def unread_count(session: SessionDep, container: ContainerDep) -> dict:
    """
    How many notifications are unread.
    """

    return {'unread': await service(session, container).unread_count()}


@router.post('/notifications/read')
async def mark_read(payload: MarkRead, session: SessionDep, container: ContainerDep) -> dict:
    """
    Mark the given notifications read, or every unread one.
    """

    return {'marked': await service(session, container).mark_read(payload.ids)}


@router.get('/notifications/quiet', response_model=QuietHours)
async def get_quiet(session: SessionDep, container: ContainerDep) -> QuietHours:
    """
    The pause and the daily maintenance window.
    """

    return await service(session, container).quiet()


@router.put('/notifications/quiet', response_model=QuietHours)
async def set_quiet(payload: QuietHours, session: SessionDep, container: ContainerDep) -> QuietHours:
    """
    Pause notifications until a moment, and set or clear the daily window.
    """

    return await service(session, container).set_quiet(payload)
