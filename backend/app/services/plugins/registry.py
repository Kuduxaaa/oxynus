"""
Plugin lifecycle: install, update, consent, disable, pin, uninstall
(`docs/plugins/lifecycle.md`).

Installing never runs plugin code. A new plugin is stored disabled; it
runs only after the user grants every permission it asks for. An update
keeps the user's decisions when it asks for nothing new, and is disabled
again when it asks for more (no permission is ever gained by updating).
A pinned plugin refuses updates; an older version than the installed one
is refused. Files are unpacked to a new version folder before the row
changes, and the old folder is removed after, so a failed update leaves
the installed version working.
"""

import logging
import shutil

from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, InvalidValueError, NotFoundError
from app.core.plugins.manifest import DESCRIPTIONS, REQUIRED, Manifest, Permission, version_key
from app.core.plugins.package import Package, PackageError, read_package, unpack
from app.models.plugin import InstalledPlugin
from app.schemas.plugin import PluginContribution, PluginPermission, PluginRead
from app.services.plugins.publishers import Publishers, Signer


logger = logging.getLogger(__name__)

KINDS = {'report_formats': 'report_format', 'importers': 'importer', 'renderers': 'renderer', 'service_adapters': 'service_adapter'}


def manifest_of(plugin: InstalledPlugin) -> Manifest:
    """
    The stored, already validated manifest.
    """

    return Manifest.model_validate(plugin.manifest)


def contributions_of(plugin: InstalledPlugin) -> List[PluginContribution]:
    """
    Everything a plugin contributes, flat.
    """

    manifest = manifest_of(plugin)
    items: List[PluginContribution] = []

    for field, kind in KINDS.items():
        for item in getattr(manifest.contributes, field):
            data = item.model_dump(exclude={'handler', 'parse', 'auth_header'})
            items.append(PluginContribution(plugin=plugin.plugin_id, plugin_name=plugin.name, kind=kind, **data))

    return items


def plugin_read(plugin: InstalledPlugin) -> PluginRead:
    """
    The API view of a plugin.
    """

    manifest = manifest_of(plugin)
    granted = set(plugin.granted or [])

    return PluginRead(
        id               = plugin.id,
        plugin_id        = plugin.plugin_id,
        name             = plugin.name,
        version          = plugin.version,
        previous_version = plugin.previous_version,
        description      = manifest.description,
        author           = manifest.author,
        license          = manifest.license,
        homepage         = manifest.homepage,
        sdk              = manifest.sdk,
        digest           = plugin.digest,
        size             = plugin.size,
        enabled          = plugin.enabled,
        disabled_reason  = plugin.disabled_reason,
        pinned           = plugin.pinned,
        permissions      = [PluginPermission(id=item, description=DESCRIPTIONS[item], granted=item.value in granted) for item in manifest.permissions],
        contributions    = contributions_of(plugin),
        failures         = plugin.failures,
        last_error       = plugin.last_error,
        last_error_at    = plugin.last_error_at,
        last_used_at     = plugin.last_used_at,
        installed_at     = plugin.installed_at,
        signed_by        = plugin.signed_by,
        signer_key       = plugin.signer_key,
        updated_at       = plugin.updated_at,
    )


class PluginRegistry:
    """
    Installed plugins and the user's decisions about them.
    """

    def __init__(self, session: AsyncSession, root: Path):
        self.session = session
        self.root = root

    def folder(self, plugin_id: str, version: str) -> Path:
        """
        Where one version of a plugin is unpacked.
        """

        return self.root / plugin_id / version

    async def get(self, plugin_id: str) -> InstalledPlugin:
        """
        One plugin by its manifest id.

        Raises:
            NotFoundError: Not installed.
        """

        plugin = (await self.session.execute(select(InstalledPlugin).where(InstalledPlugin.plugin_id == plugin_id))).scalar_one_or_none()

        if plugin is None:
            raise NotFoundError('Plugin', plugin_id)

        return plugin

    async def all(self) -> List[InstalledPlugin]:
        """
        Every installed plugin, by name.
        """

        return list((await self.session.execute(select(InstalledPlugin).order_by(InstalledPlugin.name, InstalledPlugin.plugin_id))).scalars())

    async def list(self) -> List[PluginRead]:
        return [plugin_read(plugin) for plugin in await self.all()]

    async def contributions(self, kind: Optional[str] = None) -> List[PluginContribution]:
        """
        What the enabled plugins contribute, optionally of one kind.
        """

        items = [item for plugin in await self.all() if plugin.enabled for item in contributions_of(plugin)]

        return [item for item in items if kind is None or item.kind == kind]

    async def install(self, data: bytes, signature: Optional[str] = None) -> PluginRead:
        """
        Install a package, or update the installed plugin with its id.

        Raises:
            InvalidValueError: The package is refused.
            ConflictError: The plugin is pinned, or the package is older
                than the installed version.
        """

        try:
            package = read_package(data)

        except PackageError as error:
            raise InvalidValueError(str(error)) from error

        manifest = package.manifest
        signer = await Publishers(self.session).signer(signature, package.digest)
        existing = (await self.session.execute(select(InstalledPlugin).where(InstalledPlugin.plugin_id == manifest.id))).scalar_one_or_none()

        if existing is None:
            return await self._create(package, signer)

        if existing.digest == package.digest:
            return plugin_read(existing)

        if existing.signer_key and (signer is None or signer.key != existing.signer_key):
            raise ConflictError(
                f'{existing.name} is signed by {existing.signed_by}; an update must be signed by the same publisher',
                details = {'signed_by': existing.signed_by, 'fingerprint': existing.signer_key},
            )

        if existing.pinned:
            raise ConflictError(f'{existing.name} is pinned to {existing.version}; unpin it to update', details={'pinned': existing.version})

        if version_key(manifest.version) < version_key(existing.version):
            raise ConflictError(
                f'{existing.name} {existing.version} is installed; uninstall it to go back to {manifest.version}',
                details = {'installed': existing.version, 'package': manifest.version},
            )

        if manifest.version == existing.version:
            raise ConflictError(f'{existing.name} {manifest.version} is installed with different contents; raise the version to update', details={'installed': existing.version})

        return await self._update(existing, package, signer)

    async def _create(self, package: Package, signer: Optional[Signer] = None) -> PluginRead:
        """
        A new plugin, disabled until the user consents.
        """

        manifest = package.manifest
        unpack(package, self.folder(manifest.id, manifest.version))

        plugin = InstalledPlugin(
            plugin_id       = manifest.id,
            name            = manifest.name,
            version         = manifest.version,
            manifest        = manifest.model_dump(mode='json'),
            digest          = package.digest,
            size            = package.size,
            enabled         = False,
            disabled_reason = 'new',
            granted         = [],
            signed_by       = signer.name if signer else None,
            signer_key      = signer.key if signer else None,
        )

        self.session.add(plugin)
        await self.session.commit()
        await self.session.refresh(plugin)

        logger.info('Installed plugin %s %s (%s), disabled until consent', manifest.id, manifest.version, package.digest[:12])

        return plugin_read(plugin)

    async def _update(self, plugin: InstalledPlugin, package: Package, signer: Optional[Signer] = None) -> PluginRead:
        """
        A newer version of an installed plugin.
        """

        manifest = package.manifest
        old_folder = self.folder(plugin.plugin_id, plugin.version)
        unpack(package, self.folder(manifest.id, manifest.version))

        asked = {item.value for item in manifest.permissions}
        widened = not asked <= set(plugin.granted or [])

        plugin.previous_version = plugin.version
        plugin.version = manifest.version
        plugin.name = manifest.name
        plugin.manifest = manifest.model_dump(mode='json')
        plugin.digest = package.digest
        plugin.size = package.size
        plugin.signed_by = signer.name if signer else None
        plugin.signer_key = signer.key if signer else None
        plugin.granted = [item for item in plugin.granted or [] if item in asked]
        plugin.failures = 0
        plugin.last_error = None
        plugin.updated_at = datetime.now(timezone.utc)

        if widened:
            plugin.enabled = False
            plugin.disabled_reason = 'permissions'

        elif plugin.disabled_reason == 'failures':
            plugin.disabled_reason = 'user'

        await self.session.commit()
        await self.session.refresh(plugin)
        shutil.rmtree(old_folder, ignore_errors=True)

        logger.info('Updated plugin %s %s -> %s%s', manifest.id, plugin.previous_version, manifest.version, ' (new permissions, disabled)' if widened else '')

        return plugin_read(plugin)

    async def enable(self, plugin_id: str, permissions: List[Permission]) -> PluginRead:
        """
        The user's consent: grant every permission asked for and enable.

        Raises:
            InvalidValueError: Not every permission asked for is granted,
                or one that is not asked for is.
        """

        plugin = await self.get(plugin_id)
        asked = {item.value for item in manifest_of(plugin).permissions}
        given = {item.value for item in permissions}

        if given != asked:
            raise InvalidValueError(
                'Grant exactly the permissions the plugin asks for',
                details = {'asked': sorted(asked), 'missing': sorted(asked - given), 'extra': sorted(given - asked)},
            )

        plugin.granted = sorted(given)
        plugin.enabled = True
        plugin.disabled_reason = None
        plugin.failures = 0
        plugin.updated_at = datetime.now(timezone.utc)

        await self.session.commit()
        await self.session.refresh(plugin)

        return plugin_read(plugin)

    async def disable(self, plugin_id: str) -> PluginRead:
        """
        Stop a plugin from running; its grants are kept for re-enabling.
        """

        plugin = await self.get(plugin_id)
        plugin.enabled = False
        plugin.disabled_reason = 'user'
        plugin.updated_at = datetime.now(timezone.utc)

        await self.session.commit()
        await self.session.refresh(plugin)

        return plugin_read(plugin)

    async def pin(self, plugin_id: str, pinned: bool) -> PluginRead:
        """
        Pin a plugin to its version, or allow updates again.
        """

        plugin = await self.get(plugin_id)
        plugin.pinned = pinned
        plugin.updated_at = datetime.now(timezone.utc)

        await self.session.commit()
        await self.session.refresh(plugin)

        return plugin_read(plugin)

    async def uninstall(self, plugin_id: str) -> None:
        """
        Remove a plugin and its files.
        """

        plugin = await self.get(plugin_id)
        folder = self.root / plugin.plugin_id

        await self.session.delete(plugin)
        await self.session.commit()
        shutil.rmtree(folder, ignore_errors=True)

        logger.info('Uninstalled plugin %s', plugin_id)


def required_permission(kind: str) -> Permission:
    """
    The permission a contribution kind needs.
    """

    return REQUIRED[next(field for field, value in KINDS.items() if value == kind)]
