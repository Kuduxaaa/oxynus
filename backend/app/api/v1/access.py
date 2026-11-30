"""
Signing in to an exposed workstation with its access token
(`docs/reference/access.md`). These routes stay open so the interface can
ask whether a token is needed and send it.
"""

import hmac

from fastapi import APIRouter, Request, Response
from fastapi.responses import JSONResponse

from app.api.access import COOKIE, session_value
from app.api.deps import ContainerDep
from app.api.errors import error_body
from app.schemas.access import AccessSession, SignIn


router = APIRouter(prefix='/access', tags=['access'])


def configured(container) -> str | None:
    token = container.settings.ACCESS_TOKEN

    return token.get_secret_value() if token else None


def signed_in(request: Request, token: str | None) -> bool:
    if token is None:
        return True

    cookie = request.cookies.get(COOKIE)

    return cookie is not None and hmac.compare_digest(cookie.encode(), session_value(token).encode())


@router.get('/session', response_model=AccessSession)
async def access_session(request: Request, container: ContainerDep) -> AccessSession:
    """
    Whether this workstation needs its access token, and whether this
    browser has signed in.
    """

    token = configured(container)

    return AccessSession(required=token is not None, signed_in=signed_in(request, token))


@router.post('/session', response_model=AccessSession)
async def sign_in(payload: SignIn, request: Request, response: Response, container: ContainerDep) -> AccessSession | JSONResponse:
    """
    Sign in with the access token: sets an HttpOnly, SameSite=Strict
    session cookie. Ten failed attempts from one address within ten
    minutes are answered with 429 until the window passes.
    """

    token = configured(container)
    client = request.client.host if request.client else 'unknown'
    attempts = request.app.state.access_attempts

    if token is None:
        return AccessSession(required=False, signed_in=True)

    if attempts.blocked(client):
        return JSONResponse(status_code=429, content=error_body('too_many_attempts', 'Too many failed sign-ins from this address; wait ten minutes'))

    if not hmac.compare_digest(payload.token.encode('utf-8'), token.encode('utf-8')):
        attempts.failed(client)

        return JSONResponse(status_code=401, content=error_body('invalid_token', 'That is not this workstation\'s access token'))

    attempts.cleared(client)
    response.set_cookie(COOKIE, session_value(token), httponly=True, samesite='strict', secure=request.url.scheme == 'https', path='/')

    return AccessSession(required=True, signed_in=True)


@router.delete('/session', status_code=204)
async def sign_out() -> Response:
    """
    Forget this browser's session cookie.
    """

    response = Response(status_code=204)
    response.delete_cookie(COOKIE, path='/')

    return response
