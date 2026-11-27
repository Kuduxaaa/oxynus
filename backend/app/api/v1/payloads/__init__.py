"""
Payload collection endpoints, served on two route trees with one set of
handlers: `/payloads/...` (global library) and
`/vaults/{vault_id}/payloads/...` (a vault's own collections plus the
global ones). See `app.api.v1.payloads.scope`.
"""

from typing import Any, Tuple

from fastapi import APIRouter

from app.api.v1.payloads import collections, items, transfer
from app.api.v1.payloads.scope import GlobalScope, VaultScope


def build(prefix: str, Scope: Any) -> APIRouter:
    """
    Build one route tree.

    Args:
        prefix: Path prefix of the tree.
        Scope: Annotated scope dependency of the tree.

    Returns:
        Router with every payload route.
    """

    router = APIRouter(prefix=prefix, tags=['payloads'])

    for group in (collections, items, transfer):
        group.add_routes(router, Scope)

    return router


routers: Tuple[APIRouter, ...] = (
    build('/payloads', GlobalScope),
    build('/vaults/{vault_id}/payloads', VaultScope),
)
