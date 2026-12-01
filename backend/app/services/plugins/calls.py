"""
Calling plugin handlers (`docs/plugins/security.md`).

A call runs only for an enabled plugin, for a contribution it declares,
with the permission that contribution needs granted by the user. The
handler runs in its own process (`app.core.plugins.host`) and its reply
is untrusted: each kind of reply is checked here before Phantom uses it.
Failures are counted per plugin; after `FAILURE_LIMIT` in a row the
plugin is disabled (`disabled_reason = failures`) and the user sees the
last error, so a broken plugin cannot keep failing on every request.
Plugins are the user's tools: agents cannot call them.
"""

import base64
import binascii
import fnmatch
import json
import logging

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Awaitable, Callable, Dict, List, Optional, Tuple

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError, PermissionDeniedError, PluginFailedError
from app.core.plugins.adapters import AdapterError, adapter_issue, adapter_request, credential
from app.core.plugins.host import Call, PluginFailure, run
from app.core.trackers import Issue, Request
from app.core.redaction import in_agent_call
from app.models.plugin import InstalledPlugin
from app.services.plugins.registry import KINDS, PluginRegistry, manifest_of, required_permission


logger = logging.getLogger(__name__)

FAILURE_LIMIT = 3
MAX_REPORT_BYTES = 32 * 1_048_576
MAX_RENDER_CHARS = 2_000_000
MAX_IMPORT_ENTRIES = 100_000


class PluginCalls:
    """
    Runs report formats, importers, renderers and service adapters of
    enabled plugins.
    """

    def __init__(self, session: AsyncSession, root: Path):
        self.session = session
        self.registry = PluginRegistry(session, root)

    async def call(self, plugin_id: str, kind: str, contribution_id: str, payload: Dict[str, Any]) -> Any:
        """
        Run one handler and return its raw result.

        Raises:
            NotFoundError: The plugin or contribution does not exist.
            ConflictError: The plugin is disabled.
            PermissionDeniedError: An agent called it, or the permission
                is not granted.
            PluginFailedError: The handler failed.
        """

        if in_agent_call():
            raise PermissionDeniedError('Plugins run only for the user')

        plugin = await self.registry.get(plugin_id)

        if not plugin.enabled:
            raise ConflictError(f'{plugin.name} is disabled', details={'reason': plugin.disabled_reason})

        manifest = manifest_of(plugin)
        field = next(name for name, value in KINDS.items() if value == kind)
        contribution = next((item for item in getattr(manifest.contributes, field) if item.id == contribution_id), None)

        if contribution is None:
            raise NotFoundError(f'{kind.replace("_", " ").capitalize()} of {plugin.name}', contribution_id)

        if required_permission(kind).value not in (plugin.granted or []):
            raise PermissionDeniedError(f'{plugin.name} was not granted {required_permission(kind).value}')

        call = Call(self.registry.folder(plugin.plugin_id, plugin.version), manifest.entry, contribution.handler, payload)

        try:
            result = await run(call)

        except PluginFailure as error:
            await self.failed(plugin, str(error))

            raise PluginFailedError(f'{plugin.name}: {error}', details={'plugin': plugin.plugin_id, 'disabled': not plugin.enabled}) from error

        return result

    async def failed(self, plugin: InstalledPlugin, message: str) -> None:
        """
        Record a failure; disable the plugin after too many in a row.
        """

        plugin.failures = (plugin.failures or 0) + 1
        plugin.last_error = message[:1000]
        plugin.last_error_at = datetime.now(timezone.utc)

        if plugin.failures >= FAILURE_LIMIT:
            plugin.enabled = False
            plugin.disabled_reason = 'failures'
            logger.warning('Disabled plugin %s after %d failures in a row: %s', plugin.plugin_id, plugin.failures, message)

        await self.session.commit()

    async def succeeded(self, plugin_id: str) -> None:
        """
        Reset the failure count after a usable reply.
        """

        plugin = await self.registry.get(plugin_id)
        plugin.failures = 0
        plugin.last_used_at = datetime.now(timezone.utc)

        await self.session.commit()

    async def refused(self, plugin_id: str, message: str) -> PluginFailedError:
        """
        A reply Phantom cannot use counts as a failure.
        """

        plugin = await self.registry.get(plugin_id)
        await self.failed(plugin, message)

        return PluginFailedError(f'{plugin.name}: {message}', details={'plugin': plugin_id, 'disabled': not plugin.enabled})

    async def report(self, plugin_id: str, format_id: str, document: Dict[str, Any], view: str, redacted: bool) -> Tuple[bytes, str, str]:
        """
        A report rendered by a plugin format.

        Returns:
            (file bytes, extension, media type).
        """

        result = await self.call(plugin_id, 'report_format', format_id, {'report': document, 'view': view, 'redacted': redacted})
        data = None

        if isinstance(result, dict) and isinstance(result.get('content'), str):
            data = result['content'].encode('utf-8')

        elif isinstance(result, dict) and isinstance(result.get('content_base64'), str):
            try:
                data = base64.b64decode(result['content_base64'], validate=True)

            except (binascii.Error, ValueError):
                data = None

        if data is None:
            raise await self.refused(plugin_id, 'a report format must return {"content": text} or {"content_base64": base64}')

        if len(data) > MAX_REPORT_BYTES:
            raise await self.refused(plugin_id, f'the report is larger than {MAX_REPORT_BYTES // 1_048_576} MiB')

        await self.succeeded(plugin_id)

        item = next(entry for entry in manifest_of(await self.registry.get(plugin_id)).contributes.report_formats if entry.id == format_id)

        return data, item.extension, item.media_type

    async def har(self, plugin_id: str, importer_id: str, filename: str, data: bytes) -> bytes:
        """
        A file turned into a HAR document by a plugin importer; the
        caller imports it through the normal HAR checks.
        """

        result = await self.call(plugin_id, 'importer', importer_id, {'filename': filename, 'content_base64': base64.b64encode(data).decode('ascii')})
        entries = result.get('entries') if isinstance(result, dict) else None

        if not isinstance(entries, list) or not all(isinstance(entry, dict) for entry in entries):
            raise await self.refused(plugin_id, 'an importer must return {"entries": [HAR entries]}')

        if len(entries) > MAX_IMPORT_ENTRIES:
            raise await self.refused(plugin_id, f'more than {MAX_IMPORT_ENTRIES} entries')

        await self.succeeded(plugin_id)
        plugin = await self.registry.get(plugin_id)

        document = {'log': {'version': '1.2', 'creator': {'name': f'{plugin.name} (Phantom plugin)', 'version': plugin.version}, 'entries': entries}}

        return json.dumps(document).encode('utf-8')

    async def render(self, plugin_id: str, renderer_id: str, media_type: str, body: bytes, headers: List[List[str]], masked: bool) -> str:
        """
        A body shown as plain text by a plugin renderer.

        Raises:
            ConflictError: The renderer does not handle this media type.
        """

        plugin = await self.registry.get(plugin_id)
        renderer = next((item for item in manifest_of(plugin).contributes.renderers if item.id == renderer_id), None)

        if renderer is not None and not any(fnmatch.fnmatch(media_type, pattern) for pattern in renderer.media_types):
            raise ConflictError(f'{renderer.label} does not show {media_type or "untyped"} bodies', details={'media_types': renderer.media_types})

        payload = {
            'media_type':  media_type,
            'body':        body.decode('utf-8', 'replace'),
            'body_base64': base64.b64encode(body).decode('ascii'),
            'headers':     headers,
            'masked':      masked,
        }

        result = await self.call(plugin_id, 'renderer', renderer_id, payload)
        text = result.get('text') if isinstance(result, dict) else None

        if not isinstance(text, str):
            raise await self.refused(plugin_id, 'a renderer must return {"text": text}')

        await self.succeeded(plugin_id)

        return text[:MAX_RENDER_CHARS]

    async def adapter(self, plugin_id: str, adapter_id: str, payload: Dict[str, Any], answer: Callable[[Request], Awaitable[Dict[str, Any]]], base: str, token: str, account: Optional[str]) -> Issue:
        """
        Send a reviewed ticket with a plugin service adapter: the plugin
        builds the request, Phantom checks it, adds the credential and
        sends it with `answer`, and the plugin reads the issue from the
        reply.

        Raises:
            PluginFailedError: The plugin's request or reading is refused.
        """

        plugin = await self.registry.get(plugin_id)
        spec = next((item for item in manifest_of(plugin).contributes.service_adapters if item.id == adapter_id), None)

        if spec is None:
            raise NotFoundError(f'Service adapter of {plugin.name}', adapter_id)

        built = await self.call(plugin_id, 'service_adapter', adapter_id, payload)

        try:
            request = adapter_request(built, base, credential(spec.auth, spec.auth_header, token, account))

        except AdapterError as error:
            raise await self.refused(plugin_id, f'build: {error}') from error

        reply = await answer(request)
        plugin = await self.registry.get(plugin_id)
        call = Call(self.registry.folder(plugin.plugin_id, plugin.version), manifest_of(plugin).entry, spec.parse, {'status': 200, 'json': reply, 'config': payload.get('config', {})})

        try:
            issue = adapter_issue(await run(call))

        except PluginFailure as error:
            await self.failed(plugin, str(error))

            raise PluginFailedError(f'{plugin.name}: {error}', details={'plugin': plugin.plugin_id, 'disabled': not plugin.enabled}) from error

        except AdapterError as error:
            raise await self.refused(plugin_id, f'parse: {error}') from error

        await self.succeeded(plugin_id)

        return issue
