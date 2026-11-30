"""
Signature endpoints.

Validation always runs through the backend engine; the client never
implements its own rules.
"""

from typing import List, Optional

from fastapi import APIRouter, Query, status

from app.api.deps import Signatures
from app.services.signature_revisions import SignatureRevisionService
from app.models import SignatureSource
from app.schemas.signature import (
    SignatureRevisionRead,
    SignatureCreate,
    SignatureDetail,
    SignatureRead,
    SignatureUpdate,
    SignatureValidate,
    ValidationReport,
)


router = APIRouter(prefix='/signatures', tags=['signatures'])


@router.get('', response_model=List[SignatureRead])
async def list_signatures(
    signatures: Signatures,
    search:     Optional[str] = Query(default=None, max_length=255),
    category:   Optional[str] = Query(default=None, max_length=100),
    source:     Optional[SignatureSource] = None,
    active:     Optional[bool] = None,
) -> List[SignatureRead]:
    """
    List signatures.
    """

    return await signatures.list(search, category, source, active)


@router.post('/validate', response_model=ValidationReport)
async def validate_signature(payload: SignatureValidate, signatures: Signatures) -> ValidationReport:
    """
    Parse and validate a template without saving it.
    """

    return signatures.validate(payload.template)


@router.post('', response_model=SignatureDetail, status_code=status.HTTP_201_CREATED)
async def create_signature(payload: SignatureCreate, signatures: Signatures) -> SignatureDetail:
    """
    Create a user signature.
    """

    return await signatures.create(payload)


@router.get('/{signature_pk}', response_model=SignatureDetail)
async def get_signature(signature_pk: int, signatures: Signatures) -> SignatureDetail:
    """
    Get a signature with its template.
    """

    return SignatureDetail.model_validate(await signatures.get(signature_pk))


@router.patch('/{signature_pk}', response_model=SignatureDetail)
async def update_signature(signature_pk: int, payload: SignatureUpdate, signatures: Signatures) -> SignatureDetail:
    """
    Edit a user signature or toggle any signature.
    """

    return await signatures.update(signature_pk, payload)


@router.get('/{signature_pk}/revisions', response_model=List[SignatureRevisionRead])
async def signature_revisions(signature_pk: int, signatures: Signatures) -> List[SignatureRevisionRead]:
    """
    Earlier templates of the signature, newest first.
    """

    return await SignatureRevisionService(signatures.session, signatures.bus).revisions(signature_pk)


@router.post('/{signature_pk}/revisions/{revision_id}/restore', response_model=SignatureDetail)
async def restore_signature_revision(signature_pk: int, revision_id: int, signatures: Signatures) -> SignatureDetail:
    """
    Put an earlier template back into a user signature; the template it
    replaces is kept first.
    """

    return await SignatureRevisionService(signatures.session, signatures.bus).restore(signature_pk, revision_id)


@router.delete('/{signature_pk}', status_code=status.HTTP_204_NO_CONTENT)
async def delete_signature(signature_pk: int, signatures: Signatures) -> None:
    """
    Delete a user signature.
    """

    await signatures.delete(signature_pk)
