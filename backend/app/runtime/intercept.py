"""
Intercept runtime.

Owns the intercept switch and its options, decides which exchanges are held
(the Interceptor contract used by the proxy handler), keeps the
InterceptQueue and announces held and released messages on the event bus:

- `intercept.held`: an InterceptItemSummary;
- `intercept.released`: an InterceptReleased;
- `intercept.updated`: the switch and options (InterceptState without
  `held`).

All three are global events, like `proxy.status`, and carry the capture
vault in their payload. The options are persisted under the
`proxy.intercept` setting. The switch itself is not persisted and always
starts off, so a restart never silently holds browser traffic.
"""

import base64

from dataclasses import asdict, dataclass
from typing import Any, Awaitable, Callable, Optional

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.events import EventBus
from app.core.exceptions import ConflictError, NotFoundError
from app.core.proxy.constants import HOLD_TIMEOUT
from app.core.proxy.framing import content_length
from app.core.proxy.intercept import (
    Action,
    Decision,
    Direction,
    FlowContext,
    HeldItem,
    InterceptPlan,
    InterceptQueue,
    Message,
    ReleaseReason,
    RequestMessage,
    ResponseMessage,
)
from app.models import Vault
from app.runtime.flows import present_body
from app.schemas.intercept import (
    InterceptItemDetail,
    InterceptItemSummary,
    InterceptReleased,
    InterceptState,
    RawBody,
)
from app.services.setting_service import SettingService
from app.utils.logger import logger


INTERCEPT_SETTING = 'proxy.intercept'


@dataclass(frozen=True)
class InterceptOptions:
    """
    Persisted intercept options.

    Attributes:
        requests: Hold requests.
        responses: Hold responses.
        in_scope_only: Hold only hosts in the capture vault's scope.
    """

    requests:      bool = True
    responses:     bool = False
    in_scope_only: bool = True


class InterceptRuntime:
    """
    Intercept switch, options and held messages of the embedded proxy.

    Attributes:
        queue: Held messages.
        enabled: The intercept switch.
        options: Current options.
        on_change: Coroutine called whenever the switch or the number of
            held messages changes (the proxy runtime announces its status).
    """

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        bus:             EventBus,
        vault_id:        Callable[[], Optional[int]],
        timeout:         float = HOLD_TIMEOUT,
    ):
        self._session_factory = session_factory
        self._bus = bus
        self._vault_id = vault_id

        self.queue = InterceptQueue(timeout=timeout, observer=self)
        self.enabled = False
        self.options = InterceptOptions()
        self.on_change: Optional[Callable[[], Awaitable[None]]] = None

    def state(self) -> InterceptState:
        """
        Switch, options and held messages.

        Returns:
            InterceptState.
        """

        return InterceptState(
            enabled       = self.enabled,
            requests      = self.options.requests,
            responses     = self.options.responses,
            in_scope_only = self.options.in_scope_only,
            timeout       = self.queue.timeout,
            held          = [item_summary(item) for item in self.queue.items()],
        )

    async def load(self) -> None:
        """
        Apply the saved options, if any.
        """

        try:
            async with self._session_factory() as session:
                saved = await SettingService(session, self._bus).get(INTERCEPT_SETTING)

        except SQLAlchemyError:
            logger.warning('Cannot read saved intercept options; using defaults', exc_info=True)

            return

        options = self.parse_options(saved)

        if options is not None:
            self.options = options

    @staticmethod
    def parse_options(value: Any) -> Optional[InterceptOptions]:
        """
        Validate a stored options value.

        Args:
            value: Stored JSON value.

        Returns:
            InterceptOptions, or None when the value has the wrong shape.
        """

        if not isinstance(value, dict):
            return None

        fields = asdict(InterceptOptions())

        if any(not isinstance(value.get(name, default), bool) for name, default in fields.items()):
            return None

        return InterceptOptions(**{name: value.get(name, default) for name, default in fields.items()})

    async def apply(self, enabled: bool, options: InterceptOptions) -> InterceptState:
        """
        Change the switch and options.

        Held messages the new settings would no longer hold (all of them
        when the switch is turned off) are forwarded unchanged with reason
        'disabled'.

        Args:
            enabled: New switch state.
            options: New options.

        Returns:
            New state.
        """

        changed = (enabled, options) != (self.enabled, self.options)

        self.enabled = enabled
        self.options = options

        for item in self.queue.items():
            if not self._wanted(item.direction, item.context.in_scope):
                await self.queue.decide(item.id, Decision(Action.FORWARD, ReleaseReason.DISABLED))

        state = self.state()

        if changed:
            await self._bus.emit('intercept.updated', state.model_dump(mode='json', exclude={'held'}))
            await self._changed()

        return state

    def _wanted(self, direction: Direction, in_scope: bool) -> bool:
        """
        Whether the current settings hold a message.

        Args:
            direction: 'request' or 'response'.
            in_scope: Whether its host is in scope.

        Returns:
            True when it would be held.
        """

        if not self.enabled:
            return False

        if self.options.in_scope_only and not in_scope:
            return False

        return self.options.requests if direction == 'request' else self.options.responses

    async def plan(self, scheme: str, host: str, port: int, tunnel: bool) -> Optional[InterceptPlan]:
        """
        Interceptor contract: decide which sides of an exchange are held.

        The vault scope is read when the switch is on, so scope changes
        apply to the next exchange.

        Args:
            scheme: http or https.
            host: Upstream host.
            port: Upstream port.
            tunnel: Whether the exchange runs inside a CONNECT tunnel.

        Returns:
            A plan, or None when nothing is held.
        """

        if not self.enabled or not (self.options.requests or self.options.responses):
            return None

        vault_id = self._vault_id()
        in_scope = await self._in_scope(vault_id, host)

        requests = self._wanted('request', in_scope)
        responses = self._wanted('response', in_scope)

        if not (requests or responses):
            return None

        context = FlowContext(
            scheme   = scheme,
            host     = host,
            port     = port,
            in_scope = in_scope,
            tunnel   = tunnel,
            vault_id = vault_id,
        )

        return InterceptPlan(requests=requests, responses=responses, context=context)

    async def _in_scope(self, vault_id: Optional[int], host: str) -> bool:
        """
        Check a host against the capture vault's scope.

        Args:
            vault_id: Capture vault.
            host: Upstream host.

        Returns:
            True when the vault exists and its scope allows the host.
        """

        if vault_id is None:
            return False

        async with self._session_factory() as session:
            vault = await session.get(Vault, vault_id)

            return vault is not None and vault.scope.allows(host)

    async def hold(
        self,
        direction: Direction,
        plan:      InterceptPlan,
        request:   RequestMessage,
        response:  Optional[ResponseMessage] = None,
    ) -> Decision:
        """
        Interceptor contract: hold a message until it is released.

        Args:
            direction: Which message is held.
            plan: Plan of the exchange.
            request: The request.
            response: The response, for response items.

        Returns:
            The decision.
        """

        return await self.queue.hold(direction, plan.context, request, response)

    def item(self, item_id: int) -> HeldItem:
        """
        A held message.

        Args:
            item_id: Item identifier.

        Returns:
            The item.

        Raises:
            NotFoundError: If nothing with that id is held.
        """

        item = self.queue.get(item_id)

        if item is None:
            raise NotFoundError('Intercepted message', item_id)

        return item

    def pending(self, item_id: int) -> HeldItem:
        """
        A held message that can still be decided.

        Args:
            item_id: Item identifier.

        Returns:
            The item.

        Raises:
            ConflictError: If it was already released.
            NotFoundError: If the id is unknown.
        """

        item = self.queue.get(item_id)

        if item is not None:
            return item

        decision = self.queue.decided(item_id)

        if decision is not None:
            raise ConflictError(
                f'Intercepted message {item_id} was already released ({decision.action.value}, {decision.reason.value})',
                details = {'id': item_id, 'decision': decision.action.value, 'reason': decision.reason.value},
            )

        raise NotFoundError('Intercepted message', item_id)

    async def decide(self, item_id: int, decision: Decision) -> InterceptReleased:
        """
        Release a held message.

        Args:
            item_id: Item identifier.
            decision: How to release it.

        Returns:
            The release record.

        Raises:
            ConflictError: If it was already released.
            NotFoundError: If the id is unknown.
        """

        item = self.pending(item_id)
        await self.queue.decide(item.id, decision)

        return released_record(item, decision)

    async def release(self, reason: ReleaseReason) -> int:
        """
        Forward every held message unchanged.

        Args:
            reason: Why they are released.

        Returns:
            Number of released messages.
        """

        return await self.queue.release(reason)

    async def held(self, item: HeldItem) -> None:
        """
        Queue observer: announce a held message.

        Args:
            item: The new item.
        """

        await self._bus.emit('intercept.held', item_summary(item).model_dump(mode='json'))
        await self._changed()

    async def released(self, item: HeldItem, decision: Decision) -> None:
        """
        Queue observer: announce a released message.

        Args:
            item: The released item.
            decision: How it was released.
        """

        if decision.reason is ReleaseReason.TIMEOUT:
            logger.info('Intercepted %s %d timed out and was forwarded unchanged', item.direction, item.id)

        await self._bus.emit('intercept.released', released_record(item, decision).model_dump(mode='json'))
        await self._changed()

    async def _changed(self) -> None:
        """
        Notify the owner that the state changed.
        """

        if self.on_change is not None:
            await self.on_change()


def _body_size(message: Message) -> int:
    """
    Size of a held body.

    Args:
        message: Held message.

    Returns:
        Its length, or the declared Content-Length when only a part of a
        larger body is held.
    """

    if message.body_complete:
        return len(message.body)

    return max(len(message.body), content_length(message.headers))


def _raw_body(message: Message) -> Optional[RawBody]:
    """
    Editable bytes of a held body.

    Args:
        message: Held message.

    Returns:
        RawBody, or None for an empty or non-editable body.
    """

    if not message.body or not message.body_complete:
        return None

    try:
        return RawBody(encoding='utf-8', content=message.body.decode('utf-8'), size=len(message.body))

    except UnicodeDecodeError:
        return RawBody(encoding='base64', content=base64.b64encode(message.body).decode('ascii'), size=len(message.body))


def item_summary(item: HeldItem) -> InterceptItemSummary:
    """
    Serialise a held message for lists and events.

    Args:
        item: Held item.

    Returns:
        InterceptItemSummary.
    """

    message = item.message

    return InterceptItemSummary(
        id            = item.id,
        direction     = item.direction,
        vault_id      = item.context.vault_id,
        method        = item.request.method,
        url           = item.request.url,
        scheme        = item.context.scheme,
        host          = item.context.host,
        port          = item.context.port,
        in_scope      = item.context.in_scope,
        status_code   = item.response.status_code if item.response is not None else None,
        body_size     = _body_size(message),
        body_editable = message.body_complete,
        created_at    = item.created_at,
        expires_at    = item.expires_at,
    )


def item_detail(item: HeldItem) -> InterceptItemDetail:
    """
    Serialise a held message with headers and body.

    Args:
        item: Held item.

    Returns:
        InterceptItemDetail.
    """

    message = item.message
    headers = list(message.headers)
    is_response = item.response is not None and item.direction == 'response'

    request_headers = list(item.request.headers) if is_response else []
    request_body = None

    if is_response:
        request_body = present_body(
            item.request.body,
            _body_size(item.request),
            not item.request.body_complete,
            request_headers,
        )

    return InterceptItemDetail(
        **item_summary(item).model_dump(),
        http_version    = message.http_version,
        reason          = item.response.reason if is_response else None,
        headers         = headers,
        body            = present_body(message.body, _body_size(message), not message.body_complete, headers),
        raw_body        = _raw_body(message),
        request_headers = request_headers,
        request_body    = request_body,
    )


def released_record(item: HeldItem, decision: Decision) -> InterceptReleased:
    """
    Describe how a held message was released.

    Args:
        item: Released item.
        decision: Its decision.

    Returns:
        InterceptReleased.
    """

    return InterceptReleased(
        id        = item.id,
        direction = item.direction,
        vault_id  = item.context.vault_id,
        decision  = decision.action.value,
        reason    = decision.reason.value,
        edited    = decision.edited,
    )
