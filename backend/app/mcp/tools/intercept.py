"""
Intercept tools: hold traffic in the proxy, inspect it, edit it, forward
or drop it.

Decisions made here release the same held messages the interface shows;
the browser waiting on a held request gets the answer at once.
"""

from typing import Annotated, List, Optional, Tuple

from pydantic import Field

from app.mcp.toolkit import Toolkit
from app.mcp.tools.params import ItemId
from app.schemas.intercept import (
    BodyEncoding,
    InterceptEdit,
    InterceptItemDetail,
    InterceptItemSummary,
    InterceptReleased,
    InterceptReleaseResult,
    InterceptState,
    InterceptUpdate,
)


def register(toolkit: Toolkit) -> None:
    """
    Register the intercept tools.

    Args:
        toolkit: Tool registry bound to the runtime.
    """

    @toolkit.tool('intercept_get', read_only=True)
    async def intercept_get() -> InterceptState:
        """
        Intercept switch, options and the messages waiting for a decision.

        Messages are held only while the proxy runs (proxy_start) and the
        switch is on. A held message is forwarded unchanged after `timeout`
        seconds without a decision.

        Returns:
            {enabled, requests, responses, in_scope_only, timeout, held: [item]}.
        """

        async with toolkit.services() as services:
            return services.intercept.state()

    @toolkit.tool('intercept_update', idempotent=True)
    async def intercept_update(
        enabled:       Annotated[Optional[bool], Field(description='Hold matching traffic. Turning it off forwards everything held, unchanged.')] = None,
        requests:      Annotated[Optional[bool], Field(description='Hold requests before they go upstream.')] = None,
        responses:     Annotated[Optional[bool], Field(description='Hold responses before they reach the client.')] = None,
        in_scope_only: Annotated[Optional[bool], Field(description='Hold only traffic to hosts in the capture vault scope.')] = None,
    ) -> InterceptState:
        """
        Turn interception on or off and change its options; omitted arguments keep their value.

        Options are saved; the switch itself always starts off after a restart.

        Returns:
            New intercept state.
        """

        payload = InterceptUpdate(enabled=enabled, requests=requests, responses=responses, in_scope_only=in_scope_only)

        async with toolkit.services() as services:
            return await services.intercept.update(payload)

    @toolkit.tool('intercept_list', read_only=True)
    async def intercept_list() -> List[InterceptItemSummary]:
        """
        Messages currently held, oldest first.

        Returns:
            [{id, direction, vault_id, method, url, host, port, in_scope,
            status_code, body_size, body_editable, created_at, expires_at}].
        """

        async with toolkit.services() as services:
            return services.intercept.state().held

    @toolkit.tool('intercept_get_item', read_only=True)
    async def intercept_get_item(item_id: ItemId) -> InterceptItemDetail:
        """
        One held message with headers and body.

        `body` is prepared for reading (codings removed); `raw_body` holds the
        exact bytes that will be sent (UTF-8 or base64) and is what an edit
        replaces. For a held response, request_headers / request_body show
        the request that was sent.

        Returns:
            Held item with http_version, reason, headers, body, raw_body,
            request_headers, request_body.
        """

        async with toolkit.services() as services:
            return services.intercept.item(item_id)

    @toolkit.tool('intercept_forward')
    async def intercept_forward(
        item_id:       ItemId,
        method:        Annotated[Optional[str], Field(description='Requests only: new method.')] = None,
        url:           Annotated[Optional[str], Field(description='Requests only: new absolute URL. Inside an HTTPS tunnel only path and query may change.')] = None,
        status_code:   Annotated[Optional[int], Field(description='Responses only: new status (200-599).')] = None,
        reason:        Annotated[Optional[str], Field(description='Responses only: new reason phrase.')] = None,
        headers:       Annotated[Optional[List[Tuple[str, str]]], Field(description='New ordered [[name, value]] list, replaces all headers. Content-Length / Transfer-Encoding are recomputed.')] = None,
        body:          Annotated[Optional[str], Field(description='New body in body_encoding; replaces raw_body exactly.')] = None,
        body_encoding: Annotated[BodyEncoding, Field(description='"utf-8" text or "base64" bytes.')] = 'utf-8',
    ) -> InterceptReleased:
        """
        Forward a held message, unchanged or edited.

        Give only the fields to change. Edits identical to the held message
        count as unchanged. Fails with "invalid_value" when a field does not
        apply to the direction or the body is too large to edit, and
        "conflict" when the message was already released.

        Returns:
            {id, direction, vault_id, decision "forward", reason, edited}.
        """

        changes = {
            key: value
            for key, value in {
                'method':      method,
                'url':         url,
                'status_code': status_code,
                'reason':      reason,
                'headers':     headers,
                'body':        body,
            }.items()
            if value is not None
        }

        payload = InterceptEdit.model_validate({**changes, 'body_encoding': body_encoding}) if changes else None

        async with toolkit.services() as services:
            return await services.intercept.forward(item_id, payload)

    @toolkit.tool('intercept_drop', destructive=True)
    async def intercept_drop(item_id: ItemId) -> InterceptReleased:
        """
        Drop a held message; the client receives a 502 and nothing is sent on.

        Returns:
            {id, direction, vault_id, decision "drop", reason, edited}.
        """

        async with toolkit.services() as services:
            return await services.intercept.drop(item_id)

    @toolkit.tool('intercept_release_all')
    async def intercept_release_all() -> InterceptReleaseResult:
        """
        Forward every held message unchanged (the switch stays as it is).

        Returns:
            {released: number of messages}.
        """

        async with toolkit.services() as services:
            return await services.intercept.release()
