"""
Session profiles of a vault (`docs/guides/session-profiles.md`).
"""

from typing import List

from fastapi import APIRouter, Response

from app.api.deps import SessionProfiles
from app.schemas.session_profiles import SessionProfileCreate, SessionProfileRead, SessionProfileUpdate


router = APIRouter(prefix='/vaults/{vault_id}/session-profiles', tags=['session-profiles'])


@router.get('', response_model=List[SessionProfileRead])
async def list_profiles(vault_id: int, profiles: SessionProfiles) -> List[SessionProfileRead]:
    """
    The vault's test identities, by name: header names, cookie scopes and
    health; values never, hints of long values for the user only.
    """

    return await profiles.list(vault_id)


@router.post('', response_model=SessionProfileRead, status_code=201)
async def create_profile(vault_id: int, payload: SessionProfileCreate, profiles: SessionProfiles) -> SessionProfileRead:
    """
    Add a test identity (user only); values are encrypted at rest.
    """

    return await profiles.create(vault_id, payload)


@router.get('/{profile_id}', response_model=SessionProfileRead)
async def get_profile(vault_id: int, profile_id: int, profiles: SessionProfiles) -> SessionProfileRead:
    """
    One profile, without its values.
    """

    return await profiles.get(vault_id, profile_id)


@router.patch('/{profile_id}', response_model=SessionProfileRead)
async def update_profile(vault_id: int, profile_id: int, payload: SessionProfileUpdate, profiles: SessionProfiles) -> SessionProfileRead:
    """
    Change a profile (user only); a header or cookie sent with a null
    value keeps its stored value.
    """

    return await profiles.update(vault_id, profile_id, payload)


@router.delete('/{profile_id}', status_code=204)
async def delete_profile(vault_id: int, profile_id: int, profiles: SessionProfiles) -> Response:
    """
    Delete a profile (user only); tabs using it send without one.
    """

    await profiles.remove(vault_id, profile_id)

    return Response(status_code=204)


@router.post('/{profile_id}/check', response_model=SessionProfileRead)
async def check_profile(vault_id: int, profile_id: int, profiles: SessionProfiles) -> SessionProfileRead:
    """
    Send the profile's check request (scope and engagement rules apply,
    recorded in history) and record whether the identity still works.
    """

    return await profiles.check(vault_id, profile_id)
