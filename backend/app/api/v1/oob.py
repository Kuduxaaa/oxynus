"""
Out-of-band callbacks (`docs/guides/oob.md`).

`/oob/{token}` (and anything below it) is the public callback endpoint:
it needs no sign-in, because the target's server calls it. It records
the request when the token was minted here, answers `200 ok` either way,
and never says whether a token exists. The management routes are for
the user: mint a URL, list them, read what reached one, forget it.
"""

import time

from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Request
from fastapi.responses import PlainTextResponse

from app.api.deps import ContainerDep
from app.api.v1.connections.guard import UserOnly
from app.core.exceptions import NotFoundError, ServiceUnavailableError
from app.core.oob import MAX_BODY, Interaction, OobStore, TokenEntry
from app.schemas.oob import OobInteractionRead, OobStatus, OobTokenCreate, OobTokenDetail, OobTokenRead


router = APIRouter(tags=['oob'])

METHODS = ['GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'HEAD', 'OPTIONS']

MAX_HEADERS = 100


def moment(value: float) -> datetime:
    return datetime.fromtimestamp(value, tz=timezone.utc)


def token_read(store: OobStore, token: str, entry: TokenEntry) -> OobTokenRead:
    return OobTokenRead(
        token        = token,
        url          = store.url(token),
        label        = entry.label,
        created_at   = moment(entry.created),
        interactions = len(entry.interactions),
        last_at      = moment(entry.interactions[-1].at) if entry.interactions else None,
    )


async def capture(request: Request, store: OobStore, token: str, rest: str) -> PlainTextResponse:
    """
    Record a callback for a minted token; answer the same either way.
    """

    if store.known(token):
        body = b''

        async for chunk in request.stream():
            body += chunk

            if len(body) >= MAX_BODY:
                break

        path = '/' + rest if rest else '/'

        if request.url.query:
            path += '?' + request.url.query

        store.record(Interaction(
            token    = token,
            protocol = request.headers.get('x-forwarded-proto') or request.url.scheme,
            method   = request.method,
            path     = path,
            headers  = tuple((name, value) for name, value in request.headers.items()[:MAX_HEADERS]),
            body     = body[:MAX_BODY].decode('utf-8', 'replace'),
            remote   = request.headers.get('x-forwarded-for', '').split(',')[0].strip() or (request.client.host if request.client else ''),
            at       = time.time(),
        ))

    return PlainTextResponse('ok')


@router.api_route('/oob/{token}', methods=METHODS, include_in_schema=False)
async def callback(token: str, request: Request, container: ContainerDep) -> PlainTextResponse:
    return await capture(request, container.oob, token, '')


@router.api_route('/oob/{token}/{rest:path}', methods=METHODS, include_in_schema=False)
async def callback_path(token: str, rest: str, request: Request, container: ContainerDep) -> PlainTextResponse:
    return await capture(request, container.oob, token, rest)


@router.get('/oob-status', response_model=OobStatus)
async def oob_status(container: ContainerDep) -> OobStatus:
    """
    Whether out-of-band callbacks can reach Phantom.
    """

    return OobStatus(available=container.oob.available, base_url=container.oob.public_url)


@router.post('/oob-tokens', response_model=OobTokenRead, status_code=201, dependencies=UserOnly)
async def mint(payload: OobTokenCreate, container: ContainerDep) -> OobTokenRead:
    """
    A new callback URL.
    """

    store = container.oob

    if not store.available:
        raise ServiceUnavailableError('Set PHANTOM_OOB_URL to the public address of Phantom to receive callbacks')

    token = store.mint(payload.label)

    return token_read(store, token, dict(store.tokens())[token])


@router.get('/oob-tokens', response_model=List[OobTokenRead], dependencies=UserOnly)
async def tokens(container: ContainerDep) -> List[OobTokenRead]:
    """
    Open callback URLs, newest first.
    """

    store = container.oob

    if not store.available:
        return []

    return [token_read(store, token, entry) for token, entry in reversed(store.tokens())]


@router.get('/oob-tokens/{token}', response_model=OobTokenDetail, dependencies=UserOnly)
async def token_detail(token: str, container: ContainerDep) -> OobTokenDetail:
    """
    A callback URL and every request that reached it.
    """

    store = container.oob
    entry = dict(store.tokens()).get(token)

    if entry is None:
        raise NotFoundError('Callback URL', token)

    items = [
        OobInteractionRead(
            protocol = item.protocol,
            method   = item.method,
            path     = item.path,
            headers  = [[name, value] for name, value in item.headers],
            body     = item.body,
            remote   = item.remote,
            at       = moment(item.at),
        )
        for item in entry.interactions
    ]

    return OobTokenDetail(**token_read(store, token, entry).model_dump(), items=items)


@router.delete('/oob-tokens/{token}', status_code=204, dependencies=UserOnly)
async def forget(token: str, container: ContainerDep) -> None:
    """
    Forget a callback URL; later requests to it are no longer kept.
    """

    container.oob.forget(token)
