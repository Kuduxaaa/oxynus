"""
Plugin catalogs the user added (`docs/plugins/catalog.md`).

Phantom ships with no catalog: the user adds the address of each one
they want to browse. Catalogs and packages are fetched over https
through the egress guard (never to this machine's network), with size
limits. An entry shows trust indicators computed here, not claimed by
the catalog: whether its signature verifies against one of the user's
trusted publishers, and whether that plugin is installed and at which
version. Installing downloads the package, refuses it unless its
SHA-256 is the catalog's, and hands it to the registry, with the
signature when a trusted publisher's key verifies it (otherwise as
unsigned), so consent, signing rules and pinning apply as for a file.
"""

import hashlib

from datetime import datetime, timezone
from typing import Any, FrozenSet, List, Optional

import httpx

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.providers.transport import guarded_client
from app.core.agents.egress import EgressRule
from app.core.exceptions import ConflictError, EgressRefusedError, InvalidValueError, NotFoundError, ProviderFailedError
from app.core.plugins.catalog import MAX_INDEX, CatalogError, Entry, read_index
from app.core.plugins.package import MAX_ARCHIVE
from app.core.plugins.signing import verify
from app.models.plugin import InstalledPlugin, PluginCatalog, PluginPublisher
from app.schemas.plugin import CatalogCreate, CatalogEntryRead, CatalogRead, PluginRead
from app.services.plugins.registry import PluginRegistry


TIMEOUT_SECONDS = 20.0


class Catalogs:
    """
    Add, refresh, browse and install from plugin catalogs.
    """

    def __init__(self, session: AsyncSession, root: Any, refused_ports: FrozenSet[int], transport: Optional[httpx.AsyncBaseTransport] = None):
        self.session = session
        self.root = root
        self.refused_ports = refused_ports
        self.transport = transport

    async def fetch(self, url: str, limit: int) -> bytes:
        """
        One https download, at most `limit` bytes.

        Raises:
            ProviderFailedError: Refused, unreachable, not a success, or
                too large.
        """

        rule = EgressRule('remote', refused_ports=self.refused_ports)

        try:
            client = httpx.AsyncClient(transport=self.transport, timeout=TIMEOUT_SECONDS, follow_redirects=False) if self.transport is not None else guarded_client(url, rule, TIMEOUT_SECONDS)

            async with client:
                async with client.stream('GET', url, headers={'User-Agent': 'Phantom-Plugins/1', 'Accept': 'application/json, application/zip'}) as response:
                    if response.status_code != 200:
                        raise ProviderFailedError(f'{url} answered {response.status_code}', code='bad_request')

                    data = bytearray()

                    async for chunk in response.aiter_bytes():
                        data += chunk

                        if len(data) > limit:
                            raise ProviderFailedError(f'{url} is larger than {limit // 1_048_576 or 1} MiB', code='bad_request')

                    return bytes(data)

        except EgressRefusedError as refused:
            raise ProviderFailedError(refused.message, code='bad_request') from refused

        except httpx.HTTPError as error:
            raise ProviderFailedError(f'{url} could not be reached: {type(error).__name__}', code='unavailable') from error

    async def get(self, catalog_id: int) -> PluginCatalog:
        row = await self.session.get(PluginCatalog, catalog_id)

        if row is None:
            raise NotFoundError('Catalog', catalog_id)

        return row

    async def read(self, row: PluginCatalog) -> CatalogRead:
        """
        A catalog with each entry's trust indicators.
        """

        keys = list((await self.session.execute(select(PluginPublisher))).scalars())
        installed = {plugin.plugin_id: plugin.version for plugin in (await self.session.execute(select(InstalledPlugin))).scalars()}
        entries: List[CatalogEntryRead] = []

        for raw in row.entries or []:
            entry = Entry.model_validate(raw)
            signer = next((key.name for key in keys if entry.signature and verify(key.public_key, entry.signature, entry.sha256)), None)
            entries.append(CatalogEntryRead(**entry.model_dump(mode='json'), signed_by=signer, installed_version=installed.get(entry.id)))

        return CatalogRead(id=row.id, name=row.name, url=row.url, fetched_at=row.fetched_at, error=row.error, entries=entries)

    async def list(self) -> List[CatalogRead]:
        rows = (await self.session.execute(select(PluginCatalog).order_by(PluginCatalog.name, PluginCatalog.id))).scalars()

        return [await self.read(row) for row in rows]

    async def add(self, payload: CatalogCreate) -> CatalogRead:
        """
        Add a catalog by its https address and read it once.

        Raises:
            InvalidValueError: Not https, or not a catalog.
            ConflictError: The address is added already.
        """

        url = payload.url.strip()

        if not url.startswith('https://'):
            raise InvalidValueError('A catalog address must use https', details={'field': 'url'})

        if (await self.session.execute(select(PluginCatalog).where(PluginCatalog.url == url))).scalar_one_or_none() is not None:
            raise ConflictError('This catalog is added already', details={'field': 'url'})

        index = await self.index(url)
        row = PluginCatalog(name=index.name, url=url, entries=[entry.model_dump(mode='json') for entry in index.plugins], fetched_at=datetime.now(timezone.utc))

        self.session.add(row)
        await self.session.commit()
        await self.session.refresh(row)

        return await self.read(row)

    async def index(self, url: str):
        try:
            return read_index(await self.fetch(url, MAX_INDEX))

        except CatalogError as error:
            raise InvalidValueError(str(error), details={'field': 'url'}) from error

    async def refresh(self, catalog_id: int) -> CatalogRead:
        """
        Read the catalog again; a failure is kept on it and the last
        good entries stay.
        """

        row = await self.get(catalog_id)

        try:
            index = await self.index(row.url)
            row.name = index.name
            row.entries = [entry.model_dump(mode='json') for entry in index.plugins]
            row.error = None

        except (InvalidValueError, ProviderFailedError) as error:
            row.error = error.message[:300]

        row.fetched_at = datetime.now(timezone.utc)
        await self.session.commit()
        await self.session.refresh(row)

        return await self.read(row)

    async def remove(self, catalog_id: int) -> None:
        await self.session.delete(await self.get(catalog_id))
        await self.session.commit()

    async def install(self, catalog_id: int, plugin_id: str) -> PluginRead:
        """
        Download an entry's package and install it.

        Raises:
            NotFoundError: The catalog has no such plugin.
            InvalidValueError: The download is not the published package.
        """

        row = await self.get(catalog_id)
        raw = next((item for item in row.entries or [] if item.get('id') == plugin_id), None)

        if raw is None:
            raise NotFoundError(f'Plugin in {row.name}', plugin_id)

        entry = Entry.model_validate(raw)
        data = await self.fetch(entry.package, MAX_ARCHIVE)

        if hashlib.sha256(data).hexdigest() != entry.sha256:
            raise InvalidValueError(f'The downloaded package of {entry.name} is not the one {row.name} published (SHA-256 differs); nothing was installed', details={'plugin': entry.id})

        keys = (await self.session.execute(select(PluginPublisher))).scalars()
        trusted = entry.signature if entry.signature and any(verify(key.public_key, entry.signature, entry.sha256) for key in keys) else None

        return await PluginRegistry(self.session, self.root).install(data, trusted)
