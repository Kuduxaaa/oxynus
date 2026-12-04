"""
DNS resolution of a vault's names (`docs/guides/assets.md`, "Resolve
names").

Phantom asks the system resolver what each in-scope domain and subdomain
of the vault resolves to (A and AAAA, and the canonical name when it
differs), writes the answers as zone records and imports them like a
DNS zone: the addresses become `discovered` IP assets linked to their
names (`resolves_to`), scope-labelled like every other asset. Only the
resolver is asked; nothing is sent to the targets. At most MAX_NAMES
names per run, LOOKUPS at a time, each bounded by TIMEOUT. Resolving is
the user's: agents read the result in the inventory.
"""

import asyncio
import ipaddress
import socket

from dataclasses import dataclass, field
from typing import Iterable, List, Optional, Tuple

from sqlalchemy import select

from app.core.assets.types import AssetType
from app.models.research_asset import ResearchAsset
from app.schemas.assets import ImportRequest, ImportResult


MAX_NAMES = 200
LOOKUPS = 16
TIMEOUT = 5.0


@dataclass
class Resolution:
    """
    What a run resolved.

    Attributes:
        zone: Zone records of every answer.
        resolved: Names with at least one address.
        failed: Names that did not resolve.
    """

    zone:     List[str] = field(default_factory=list)
    resolved: List[str] = field(default_factory=list)
    failed:   List[str] = field(default_factory=list)


def lookup(name: str) -> Tuple[Optional[str], List[str]]:
    """
    The canonical name and addresses of a name, from the system resolver.
    """

    try:
        answers = socket.getaddrinfo(name, None, proto=socket.IPPROTO_TCP, flags=socket.AI_CANONNAME)

    except (OSError, UnicodeError):
        return None, []

    canonical = next((entry[3] for entry in answers if entry[3]), None)
    addresses = sorted({str(entry[4][0]).split('%', 1)[0] for entry in answers})

    return (canonical.rstrip('.').lower() if canonical else None), addresses


async def resolve(names: Iterable[str]) -> Resolution:
    """
    Resolve names a few at a time and write their records.
    """

    result = Resolution()
    gate = asyncio.Semaphore(LOOKUPS)

    async def one(name: str) -> Tuple[str, Optional[str], List[str]]:
        async with gate:
            try:
                canonical, addresses = await asyncio.wait_for(asyncio.to_thread(lookup, name), timeout=TIMEOUT)

            except TimeoutError:
                return name, None, []

            return name, canonical, addresses

    for name, canonical, addresses in await asyncio.gather(*(one(name) for name in names)):
        if not addresses:
            result.failed.append(name)
            continue

        result.resolved.append(name)

        if canonical and canonical != name:
            result.zone.append(f'{name}. CNAME {canonical}.')

        for address in addresses:
            kind = 'AAAA' if ipaddress.ip_address(address).version == 6 else 'A'
            result.zone.append(f'{canonical if canonical and canonical != name else name}. {kind} {address}')

    return result


async def in_scope_names(session, vault_id: int, wanted: Optional[List[str]]) -> List[str]:
    """
    The vault's in-scope domain and subdomain names to resolve: those
    asked for, or all of them; at most MAX_NAMES.
    """

    rows = await session.execute(
        select(ResearchAsset.value)
        .where(ResearchAsset.vault_id == vault_id)
        .where(ResearchAsset.asset_type.in_([AssetType.DOMAIN.value, AssetType.SUBDOMAIN.value]))
        .where(ResearchAsset.scope == 'in')
    )
    names = sorted({str(value).strip('.').lower() for (value,) in rows.all() if value and not str(value).startswith('*')})

    if wanted is not None:
        allowed = set(names)
        names = [name for name in dict.fromkeys(item.strip('.').lower() for item in wanted) if name in allowed]

    return names[:MAX_NAMES]


async def resolve_vault(facade, vault_id: int, wanted: Optional[List[str]]) -> Tuple[Resolution, Optional[ImportResult]]:
    """
    Resolve a vault's names and import the answers.
    """

    names = await in_scope_names(facade.session, vault_id, wanted)
    resolution = await resolve(names)

    if not resolution.zone:
        return resolution, None

    imported = await facade.imports.run(vault_id, ImportRequest(format='dns', content='\n'.join(resolution.zone), dry_run=False, review='discovered'))

    return resolution, imported
