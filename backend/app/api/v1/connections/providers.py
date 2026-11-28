"""
Model provider endpoints (`docs/agents/model-providers.md`): configure
providers, their credential, grants and budgets; test them, discover
models, preview what a conversation shares, read usage.

User-only, like every Connections route. No response ever carries a
credential: `has_secret` and its last four characters at most.
"""

from typing import List, Optional

from fastapi import APIRouter, Query, Response, status as http

from app.agents.providers import describe
from app.api.deps import ContainerDep, Providers
from app.api.v1.connections.guard import UserOnly
from app.core.agents.presets import describe as grant_presets
from app.schemas.providers import (
    DraftDiscover,
    ModelRead,
    PresetCatalog,
    PreviewRequest,
    ProviderCreate,
    ProviderGrantsUpdate,
    ProviderRead,
    ProviderUpdate,
    SecretSet,
    SharingPreview,
    TestResult,
    UsageSummary,
)


router = APIRouter(prefix='/connections/providers', tags=['connections'], dependencies=UserOnly)

NO_STORE = {'Cache-Control': 'no-store'}


@router.get('', response_model=List[ProviderRead])
async def list_providers(providers: Providers) -> List[ProviderRead]:
    """
    Every provider, oldest first.
    """

    return await providers.providers.list()


@router.get('/catalog', response_model=PresetCatalog)
async def provider_catalog() -> PresetCatalog:
    """
    Provider presets (kind, usual base URL, remote or local) and the
    grant presets.
    """

    return PresetCatalog(presets=describe(), grant_presets=grant_presets())


@router.get('/usage', response_model=UsageSummary)
async def provider_usage(providers: Providers, days: int = Query(default=30, ge=1, le=365), provider_id: Optional[int] = Query(default=None, ge=1)) -> UsageSummary:
    """
    Usage of the last days: tokens as reported and estimated cost, per
    provider, day and conversation.
    """

    return await providers.usage.summary(days, provider_id)


@router.post('/discover', response_model=TestResult)
async def discover_models(payload: DraftDiscover, response: Response, providers: Providers) -> TestResult:
    """
    The models of a provider being added or edited, before it is saved:
    the endpoint is checked as on save, nothing is stored.
    """

    response.headers.update(NO_STORE)

    return await providers.discovery.discover(payload)


@router.post('', response_model=ProviderRead, status_code=http.HTTP_201_CREATED)
async def create_provider(payload: ProviderCreate, response: Response, providers: Providers) -> ProviderRead:
    """
    Configure a provider (read-only grants by default). Announces
    `ai.provider.updated`.
    """

    response.headers.update(NO_STORE)

    return await providers.providers.create(payload)


@router.get('/{provider_id}', response_model=ProviderRead)
async def get_provider(provider_id: int, providers: Providers) -> ProviderRead:
    """
    One provider.
    """

    return await providers.providers.get(provider_id)


@router.patch('/{provider_id}', response_model=ProviderRead)
async def update_provider(provider_id: int, payload: ProviderUpdate, providers: Providers) -> ProviderRead:
    """
    Change settings, limits, pricing or budgets; a new local host or port
    needs `local_confirmed`. Disabling stops the provider's work.
    """

    return await providers.providers.update(provider_id, payload)


@router.delete('/{provider_id}', status_code=http.HTTP_204_NO_CONTENT)
async def delete_provider(provider_id: int, providers: Providers) -> Response:
    """
    Remove a provider and its credential; conversations and usage stay.
    """

    await providers.providers.delete(provider_id)

    return Response(status_code=http.HTTP_204_NO_CONTENT)


@router.put('/{provider_id}/secret', response_model=ProviderRead)
async def set_provider_secret(provider_id: int, payload: SecretSet, response: Response, providers: Providers) -> ProviderRead:
    """
    Store or replace the credential; it is never returned.
    """

    response.headers.update(NO_STORE)

    return await providers.providers.set_secret(provider_id, payload.value.get_secret_value())


@router.delete('/{provider_id}/secret', response_model=ProviderRead)
async def clear_provider_secret(provider_id: int, providers: Providers) -> ProviderRead:
    """
    Forget the credential.
    """

    return await providers.providers.clear_secret(provider_id)


@router.put('/{provider_id}/grants', response_model=ProviderRead)
async def update_provider_grants(provider_id: int, payload: ProviderGrantsUpdate, providers: Providers) -> ProviderRead:
    """
    The provider agent's grants and what it may do without asking.
    """

    return await providers.providers.update_grants(provider_id, payload)


@router.post('/{provider_id}/test', response_model=TestResult)
async def test_provider(provider_id: int, providers: Providers) -> TestResult:
    """
    Reach the provider with its credential and list its models.
    """

    return await providers.connection.test(provider_id)


@router.get('/{provider_id}/models', response_model=List[ModelRead])
async def provider_models(provider_id: int, providers: Providers) -> List[ModelRead]:
    """
    The models the provider offers now.
    """

    return await providers.connection.models(provider_id)


@router.post('/{provider_id}/preview', response_model=SharingPreview)
async def preview_sharing(provider_id: int, payload: PreviewRequest, providers: Providers, container: ContainerDep) -> SharingPreview:
    """
    What a message would share with the provider: destination, redacted
    context view, references (sensitive ones flagged), functions offered.
    """

    return await providers.preview.preview(provider_id, payload, container.bridge.state)
