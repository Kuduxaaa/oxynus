"""
Intercept use cases: switch and options, held messages and decisions.
"""

import base64
import binascii

from dataclasses import asdict, replace
from typing import Optional
from urllib.parse import urlsplit

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.events import EventBus
from app.core.exceptions import InvalidValueError
from app.core.proxy.intercept import Action, Decision, HeldItem, Message, ReleaseReason
from app.runtime.intercept import INTERCEPT_SETTING, InterceptRuntime, item_detail
from app.schemas.intercept import (
    InterceptEdit,
    InterceptItemDetail,
    InterceptReleased,
    InterceptReleaseResult,
    InterceptState,
    InterceptUpdate,
)
from app.services.base import BaseService
from app.services.setting_service import SettingService


class InterceptService(BaseService):
    """
    Control interception and decide on held messages.
    """

    def __init__(self, session: AsyncSession, bus: EventBus, intercept: InterceptRuntime):
        super().__init__(session, bus)

        self.intercept = intercept

    def state(self) -> InterceptState:
        """
        Switch, options and held messages.

        Returns:
            InterceptState.
        """

        return self.intercept.state()

    async def update(self, payload: InterceptUpdate) -> InterceptState:
        """
        Change the switch or options; options are persisted.

        Args:
            payload: Fields to change.

        Returns:
            New state.
        """

        current = self.intercept.options
        changes = payload.model_dump(exclude_none=True, exclude={'enabled'})
        options = replace(current, **changes)

        if options != current:
            await SettingService(self.session, self.bus).set(INTERCEPT_SETTING, asdict(options))

        enabled = self.intercept.enabled if payload.enabled is None else payload.enabled

        return await self.intercept.apply(enabled, options)

    def item(self, item_id: int) -> InterceptItemDetail:
        """
        A held message with headers and body.

        Args:
            item_id: Item identifier.

        Returns:
            InterceptItemDetail.

        Raises:
            NotFoundError: If nothing with that id is held.
        """

        return item_detail(self.intercept.item(item_id))

    async def forward(self, item_id: int, payload: Optional[InterceptEdit] = None) -> InterceptReleased:
        """
        Forward a held message, edited or unchanged.

        An edit identical to the held message counts as unchanged.

        Args:
            item_id: Item identifier.
            payload: Changes to apply, or None to forward unchanged.

        Returns:
            The release record.

        Raises:
            NotFoundError: If the id is unknown.
            ConflictError: If the message was already released.
            InvalidValueError: If the edit does not fit the message.
        """

        item = self.intercept.pending(item_id)
        message = self._edited(item, payload) if payload is not None else None

        return await self.intercept.decide(item.id, Decision(Action.FORWARD, ReleaseReason.USER, message))

    async def drop(self, item_id: int) -> InterceptReleased:
        """
        Drop a held message; the client receives a 502.

        Args:
            item_id: Item identifier.

        Returns:
            The release record.

        Raises:
            NotFoundError: If the id is unknown.
            ConflictError: If the message was already released.
        """

        return await self.intercept.decide(item_id, Decision(Action.DROP, ReleaseReason.USER))

    async def release(self) -> InterceptReleaseResult:
        """
        Forward every held message unchanged.

        Returns:
            Number of released messages.
        """

        return InterceptReleaseResult(released=await self.intercept.release(ReleaseReason.RELEASE))

    def _edited(self, item: HeldItem, payload: InterceptEdit) -> Optional[Message]:
        """
        Apply an edit to a held message.

        Args:
            item: Held item.
            payload: Changes.

        Returns:
            The edited message, or None when nothing changed.

        Raises:
            InvalidValueError: If a field does not apply to this direction,
                the body is not editable, or the URL is not allowed.
        """

        original = item.message
        headers = original.headers if payload.headers is None else [(name, value) for name, value in payload.headers]
        body = original.body

        if payload.body is not None:
            if not original.body_complete:
                raise InvalidValueError(
                    'This body is larger than the body limit; only the start line and headers can be edited',
                    details = {'id': item.id},
                )

            body = self._decode_body(payload.body, payload.body_encoding)

        if item.direction == 'request':
            if payload.status_code is not None or payload.reason is not None:
                raise InvalidValueError('status_code and reason apply to responses only')

            edited = replace(
                original,
                method  = original.method if payload.method is None else payload.method.upper(),
                url     = original.url if payload.url is None else self._url(item, payload.url),
                headers = headers,
                body    = body,
            )

        else:
            if payload.method is not None or payload.url is not None:
                raise InvalidValueError('method and url apply to requests only')

            edited = replace(
                original,
                status_code = original.status_code if payload.status_code is None else payload.status_code,
                reason      = original.reason if payload.reason is None else payload.reason,
                headers     = headers,
                body        = body,
            )

        return None if edited == original else edited

    @staticmethod
    def _decode_body(content: str, encoding: str) -> bytes:
        """
        Decode an edited body.

        Args:
            content: Body as sent by the client.
            encoding: 'utf-8' or 'base64'.

        Returns:
            Body bytes.

        Raises:
            InvalidValueError: If base64 content is invalid.
        """

        if encoding == 'utf-8':
            return content.encode('utf-8')

        try:
            return base64.b64decode(content, validate=True)

        except (binascii.Error, ValueError) as error:
            raise InvalidValueError(f'Invalid base64 body: {error}') from error

    @staticmethod
    def _url(item: HeldItem, url: str) -> str:
        """
        Validate an edited request URL.

        Inside an HTTPS tunnel the upstream connection is already open, so
        only the path and query may change.

        Args:
            item: Held request.
            url: New URL.

        Returns:
            The URL.

        Raises:
            InvalidValueError: If it is not an absolute http(s) URL or it
                changes the origin of a tunnelled request.
        """

        parts = urlsplit(url)

        try:
            port = parts.port

        except ValueError as error:
            raise InvalidValueError(f'Invalid URL: {error}') from error

        if parts.scheme not in ('http', 'https') or not parts.hostname:
            raise InvalidValueError('url must be an absolute http or https URL')

        context = item.context
        default_port = 443 if parts.scheme == 'https' else 80

        same_origin = (
            parts.scheme == context.scheme
            and parts.hostname.lower() == context.host
            and (port or default_port) == context.port
        )

        if context.tunnel and not same_origin:
            raise InvalidValueError(
                'Inside an HTTPS tunnel only the path and query of the URL can change',
                details = {'origin': f'{context.scheme}://{context.host}:{context.port}'},
            )

        return url
