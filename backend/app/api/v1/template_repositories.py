"""
Template repositories (`docs/guides/signatures.md`, "Template
repositories"). User only: agents and requests with agent headers are
refused.
"""

from typing import List

from fastapi import APIRouter, Response, status

from app.api.deps import ContainerDep, SessionDep
from app.api.v1.connections.guard import UserOnly
from app.schemas.signature import RepositoryApprove, RepositoryCreate, RepositoryRead
from app.services.template_repositories import TemplateRepositoryService


router = APIRouter(prefix='/template-repositories', tags=['signatures'], dependencies=UserOnly)


def service(session: SessionDep, container: ContainerDep) -> TemplateRepositoryService:
    return TemplateRepositoryService(session, container.bus, getattr(container, 'template_transport', None))


@router.get('', response_model=List[RepositoryRead])
async def list_repositories(session: SessionDep, container: ContainerDep) -> List[RepositoryRead]:
    """
    Repositories with what is pinned and what waits for review.
    """

    return await service(session, container).list_repositories()


@router.post('', response_model=RepositoryRead, status_code=status.HTTP_201_CREATED)
async def add_repository(payload: RepositoryCreate, session: SessionDep, container: ContainerDep) -> RepositoryRead:
    """
    Add a repository and fetch its bundle for review; nothing is installed.
    """

    return await service(session, container).add(payload)


@router.post('/{repository_id}/check', response_model=RepositoryRead)
async def check_repository(repository_id: int, session: SessionDep, container: ContainerDep) -> RepositoryRead:
    """
    Fetch the bundle again; a different digest waits for review.
    """

    return await service(session, container).check(repository_id)


@router.get('/{repository_id}/review')
async def review_repository(repository_id: int, session: SessionDep, container: ContainerDep) -> dict:
    """
    The pending bundle's version, digest and changes.
    """

    return await service(session, container).pending_review(repository_id)


@router.post('/{repository_id}/approve', response_model=RepositoryRead)
async def approve_repository(repository_id: int, payload: RepositoryApprove, session: SessionDep, container: ContainerDep) -> RepositoryRead:
    """
    Install the reviewed bundle and pin it.
    """

    return await service(session, container).approve(repository_id, payload.sha256)


@router.post('/{repository_id}/discard', response_model=RepositoryRead)
async def discard_repository(repository_id: int, session: SessionDep, container: ContainerDep) -> RepositoryRead:
    """
    Drop the pending bundle; what is installed stays pinned.
    """

    return await service(session, container).discard(repository_id)


@router.delete('/{repository_id}', status_code=status.HTTP_204_NO_CONTENT)
async def remove_repository(repository_id: int, session: SessionDep, container: ContainerDep) -> Response:
    """
    Forget a repository; its signatures stay, deactivated.
    """

    await service(session, container).remove(repository_id)

    return Response(status_code=status.HTTP_204_NO_CONTENT)
