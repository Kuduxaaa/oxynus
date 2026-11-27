"""
The two payload route trees and the scope each one serves.

- `/payloads/...` is the global library: only global collections.
- `/vaults/{vault_id}/payloads/...` is a vault's view: its own collections
  plus the global ones. Collections created here belong to the vault.

Both trees expose the same routes and handlers; only the scope differs, so
a vault collection is never reachable from another vault's routes or from
the global tree.
"""

from typing import Annotated

from fastapi import Depends

from app.api.deps import Payloads
from app.services.payloads import PayloadScope


async def global_scope() -> PayloadScope:
    """
    Scope of the global library routes.
    """

    return PayloadScope(None)


async def vault_scope(vault_id: int, payloads: Payloads) -> PayloadScope:
    """
    Scope of a vault's payload routes; the vault must exist.
    """

    return await payloads.scope(vault_id)


GlobalScope = Annotated[PayloadScope, Depends(global_scope)]

VaultScope = Annotated[PayloadScope, Depends(vault_scope)]
