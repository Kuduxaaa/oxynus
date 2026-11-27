"""
HAR export of a vault's history.
"""

import re

from dataclasses import dataclass, replace
from datetime import datetime, timezone
from typing import Any, AsyncIterator, Dict, List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.events import EventBus
from app.core.exceptions import ConflictError, InvalidValueError
from app.core.har import build_entry, entry_text, har_document, head, tail, timestamp
from app.core.har.limits import EXPORT_PAGE, MAX_EXPORT_ENTRIES
from app.core.redaction import export_decision
from app.core.redaction.policy import EXPORT_SETTING
from app.core.websocket.limits import HAR_MESSAGES_MAX, MCP_HAR_MESSAGES
from app.models import AnnotationKind, FlowKind, ProxyFlow
from app.repositories import AnnotationMarkRepository, FlowFilter, ProxyFlowRepository, TagRepository, WsFrameRepository, WsSessionRepository
from app.services.base import BaseService
from app.services.har.exchange import HarOptions, SessionFrames, flow_exchange
from app.services.proxy_service import ProxyService
from app.services.setting_service import SettingService


@dataclass(frozen=True)
class HarExport:
    """
    A prepared, streamable export.

    Attributes:
        filename: Suggested file name.
        count: Entries the export contains.
        redacted: Credentials are masked.
        chunks: The document text, entry by entry.
    """

    filename: str
    count:    int
    redacted: bool
    chunks:   AsyncIterator[str]


def file_name(vault_name: str, moment: datetime) -> str:
    """
    A safe download name, e.g. `phantom-acme-2026-11-27.har`.
    """

    stem = re.sub(r'[^A-Za-z0-9._-]+', '-', vault_name).strip('-.')[:60].lower() or 'vault'

    return f'phantom-{stem}-{moment:%Y-%m-%d}.har'


class HarExportService(BaseService):
    """
    Write flows as HAR 1.2.

    The REST export streams every matching flow (up to
    `MAX_EXPORT_ENTRIES`) under the export redaction policy; the MCP
    export returns a bounded document whose redaction the caller decided
    under the MCP policy.
    """

    def __init__(self, session: AsyncSession, bus: EventBus):
        super().__init__(session, bus)

        self.proxy = ProxyService(session, bus)
        self.settings = SettingService(session, bus)
        self.flows = ProxyFlowRepository(session)

    async def export(self, vault_id: int, criteria: FlowFilter, decoded: bool, reveal: Optional[bool]) -> HarExport:
        """
        Prepare a streamed export. Every check happens here, so errors are
        raised before the first byte is sent.

        Args:
            vault_id: Exported vault.
            criteria: History filters (or ids) selecting the flows.
            decoded: Write bodies without content codings.
            reveal: The user's choice for this export, if any.

        Returns:
            HarExport with a lazy chunk iterator, oldest flow first.

        Raises:
            NotFoundError: The vault or the saved view does not exist.
            ConflictError: The policy asks and no choice was given.
            PermissionDeniedError: An unredacted export was requested
                while the policy always redacts.
            InvalidValueError: More flows match than one export allows.
        """

        vault = await self.proxy.vaults.get(vault_id)
        criteria = await self.proxy.resolve(vault_id, criteria)
        decision = export_decision((await self.settings.redaction()).export.mode, reveal)

        if decision == 'ask':
            raise ConflictError(
                'Choose whether this export includes secrets',
                details = {'policy': EXPORT_SETTING, 'confirm': 'reveal=true or reveal=false'},
            )

        count = await self.flows.count_matching(vault_id, criteria)

        if count > MAX_EXPORT_ENTRIES:
            raise InvalidValueError(
                f'{count:,} flows match; one export holds at most {MAX_EXPORT_ENTRIES:,}. '
                'Narrow it with filters (host, status, tag, saved view) or select flows by id.',
                details = {'limit': MAX_EXPORT_ENTRIES, 'matching': count},
            )

        options = HarOptions(redact=decision == 'redact', decoded=decoded)
        now = datetime.now(timezone.utc)
        meta = self.meta(vault_id, options, now)

        async def chunks() -> AsyncIterator[str]:
            """
            The document, one entry at a time.
            """

            yield head(settings.VERSION, meta)

            first = True

            async for item in self.entries(vault_id, criteria, options, count):
                yield entry_text(item, first)

                first = False

            yield tail()

        return HarExport(file_name(vault.name, now), count, options.redact, chunks())

    async def document(self, vault_id: int, criteria: FlowFilter, options: HarOptions) -> Dict[str, Any]:
        """
        A whole HAR document of the newest `criteria.limit` matching
        flows, oldest first.

        Args:
            vault_id: Exported vault.
            criteria: History filters; `limit` bounds the entries.
            options: Redaction, decoding and per-body clipping.

        Returns:
            HAR document with `log._phantom.count` and `.more`.

        Raises:
            NotFoundError: The vault or the saved view does not exist.
        """

        await self.proxy.vaults.get(vault_id)
        criteria = await self.proxy.resolve(vault_id, criteria)

        newest = await self.flows.page_for_vault(vault_id, replace(criteria, limit=criteria.limit + 1))
        flows = list(reversed(newest[:criteria.limit]))
        entries = await self.build(vault_id, flows, options, await self.tag_names(vault_id))

        meta = {**self.meta(vault_id, options, datetime.now(timezone.utc)), 'count': len(entries), 'more': len(newest) > criteria.limit}

        return har_document(settings.VERSION, meta, entries)

    async def entries(self, vault_id: int, criteria: FlowFilter, options: HarOptions, count: int) -> AsyncIterator[Dict[str, Any]]:
        """
        HAR entries of the matching flows, oldest first, read one page at
        a time.

        Args:
            vault_id: Exported vault.
            criteria: Resolved history filters.
            options: Export options.
            count: Entries to write at most (the count taken when the
                export was prepared; flows captured later are left out).

        Yields:
            HAR entries.
        """

        tags = await self.tag_names(vault_id)
        cursor = replace(criteria, before_id=None, after_id=None, oldest_first=True, limit=EXPORT_PAGE)
        remaining = count

        while remaining > 0:
            flows = await self.flows.page_for_vault(vault_id, replace(cursor, limit=min(EXPORT_PAGE, remaining)))

            if not flows:
                break

            for item in await self.build(vault_id, flows, options, tags):
                yield item

            cursor = replace(cursor, after_id=flows[-1].id)
            remaining -= len(flows)

    async def build(self, vault_id: int, flows: List[ProxyFlow], options: HarOptions, tags: Dict[int, str]) -> List[Dict[str, Any]]:
        """
        HAR entries of one page of flows, with their marks read in one
        query.
        """

        marks = await AnnotationMarkRepository(self.session).marks(vault_id, AnnotationKind.FLOW, [flow.id for flow in flows])
        websockets = await self.websockets(flows, options)

        return [build_entry(flow_exchange(flow, marks.get(flow.id), tags, options, websockets.get(flow.id))) for flow in flows]

    async def websockets(self, flows: List[ProxyFlow], options: HarOptions) -> Dict[int, SessionFrames]:
        """
        Session summaries and frames of the WebSocket flows of a page.

        A REST export writes up to `HAR_MESSAGES_MAX` messages per
        session, an MCP export (clipped) `MCP_HAR_MESSAGES`.
        """

        ids = [flow.id for flow in flows if flow.kind == FlowKind.WEBSOCKET.value]

        if not ids:
            return {}

        limit = MCP_HAR_MESSAGES if options.clip is not None else HAR_MESSAGES_MAX
        sessions = await WsSessionRepository(self.session).for_flows(ids)
        frames = await WsFrameRepository(self.session).for_flows(ids, limit)

        return {flow_id: (sessions.get(flow_id), frames.get(flow_id, [])) for flow_id in ids}

    async def tag_names(self, vault_id: int) -> Dict[int, str]:
        """
        The vault's tag names by id.
        """

        return {tag.id: tag.name for tag in await TagRepository(self.session).list_for_vault(vault_id)}

    def meta(self, vault_id: int, options: HarOptions, now: datetime) -> Dict[str, Any]:
        """
        The log's `_phantom` field.
        """

        return {
            'vault_id':    vault_id,
            'exported_at': timestamp(now),
            'redacted':    options.redact,
            'decoded':     options.decoded,
        }
