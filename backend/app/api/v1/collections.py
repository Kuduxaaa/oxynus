"""
Request collections of a vault (`docs/guides/collections.md`).
"""

from typing import List

from fastapi import APIRouter, Response

from app.api.deps import Collections
from app.schemas.collections import CollectionCreate, CollectionDetail, CollectionExport, RequestCollectionRead, CollectionUpdate, ItemInput, CollectionItemRead, ItemUpdate


router = APIRouter(prefix='/vaults/{vault_id}/collections', tags=['collections'])


@router.get('', response_model=List[RequestCollectionRead])
async def list_collections(vault_id: int, collections: Collections) -> List[RequestCollectionRead]:
    """
    The vault's collections, by name.
    """

    return await collections.list(vault_id)


@router.post('', response_model=RequestCollectionRead, status_code=201)
async def create_collection(vault_id: int, payload: CollectionCreate, collections: Collections) -> RequestCollectionRead:
    """
    Create a collection (at most 200 per vault).
    """

    return await collections.create(vault_id, payload)


@router.post('/import', response_model=RequestCollectionRead, status_code=201)
async def import_collection(vault_id: int, payload: CollectionExport, collections: Collections) -> RequestCollectionRead:
    """
    Create a new collection from an export (`phantom.collection/1`).
    """

    return await collections.import_collection(vault_id, payload)


@router.get('/{collection_id}', response_model=CollectionDetail)
async def get_collection(vault_id: int, collection_id: int, collections: Collections) -> CollectionDetail:
    """
    A collection with its requests in order.
    """

    return await collections.get(vault_id, collection_id)


@router.patch('/{collection_id}', response_model=RequestCollectionRead)
async def update_collection(vault_id: int, collection_id: int, payload: CollectionUpdate, collections: Collections) -> RequestCollectionRead:
    """
    Rename a collection or change its description.
    """

    return await collections.update(vault_id, collection_id, payload)


@router.delete('/{collection_id}', status_code=204)
async def delete_collection(vault_id: int, collection_id: int, collections: Collections) -> Response:
    """
    Delete a collection and its requests.
    """

    await collections.remove(vault_id, collection_id)

    return Response(status_code=204)


@router.get('/{collection_id}/export', response_model=CollectionExport)
async def export_collection(vault_id: int, collection_id: int, collections: Collections) -> CollectionExport:
    """
    The collection as JSON to import elsewhere: definitions only, no ids.
    """

    return await collections.export(vault_id, collection_id)


@router.post('/{collection_id}/items', response_model=CollectionItemRead, status_code=201)
async def add_item(vault_id: int, collection_id: int, payload: ItemInput, collections: Collections) -> CollectionItemRead:
    """
    Add a request definition at the end (at most 500 per collection).
    """

    return await collections.add_item(vault_id, collection_id, payload)


@router.patch('/{collection_id}/items/{item_id}', response_model=CollectionItemRead)
async def update_item(vault_id: int, collection_id: int, item_id: int, payload: ItemUpdate, collections: Collections) -> CollectionItemRead:
    """
    Change a request definition, or move it with `position`.
    """

    return await collections.update_item(vault_id, collection_id, item_id, payload)


@router.delete('/{collection_id}/items/{item_id}', status_code=204)
async def remove_item(vault_id: int, collection_id: int, item_id: int, collections: Collections) -> Response:
    """
    Remove a request definition.
    """

    await collections.remove_item(vault_id, collection_id, item_id)

    return Response(status_code=204)
