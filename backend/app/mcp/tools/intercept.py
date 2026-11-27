"""
Intercept tools: hold traffic in the proxy, inspect it, edit it, forward
or drop it.

Decisions made here release the same held messages the interface shows;
the browser waiting on a held request gets the answer at once.
"""

from typing import Annotated, Any, Dict, List, Optional, Tuple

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
    InterceptRuleRead,
    InterceptRulesUpdate,
    InterceptRuleTest,
    InterceptRuleTestResult,
    InterceptState,
    InterceptUpdate,
)


RULE_FORMAT = (
    'Rule object: {id?: uuid, enabled: bool = true, action: "include"|"exclude", '
    'target: "request"|"response"|"both", field: "host"|"method"|"path"|"url"|"query"|"header"|"status"|"mime"|"body", '
    'header_name?: str (required for field "header"), operator: "equals"|"contains"|"starts_with"|"ends_with"|"wildcard"|"regex", '
    'value: str (<= 512 chars), negate: bool = false, note?: str}. status and mime need target "response".'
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
            {enabled, requests, responses, in_scope_only, timeout, rules: [rule], held: [item]}.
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

    @toolkit.tool('intercept_rules_get', read_only=True)
    async def intercept_rules_get() -> List[InterceptRuleRead]:
        """
        The intercept filter rules, in order.

        A message is held only if it matches no enabled exclude rule and,
        when enabled include rules target its direction, at least one of
        them; this is on top of the switch, the requests/responses options
        and in_scope_only.

        Returns:
            [{id, enabled, action, target, field, header_name, operator,
            value, negate, note}].
        """

        async with toolkit.services() as services:
            return services.intercept.rules()

    @toolkit.tool('intercept_rules_set', idempotent=True)
    async def intercept_rules_set(
        rules: Annotated[List[Dict[str, Any]], Field(description=f'The full ordered list (max 200); [] removes every rule. {RULE_FORMAT}')],
    ) -> InterceptState:
        """
        Replace every intercept filter rule with a new ordered list; the rules are saved.

        Held messages the new rules no longer select are forwarded unchanged.
        Fails with "invalid_value" when a rule is not acceptable and saves
        nothing: details are [{field: "rules.<index>.<attribute>", message}]
        for a wrong type or unknown value, and {index, field} for a rule
        that does not fit together (status/mime without target "response",
        header without header_name, a regex that does not compile,
        duplicate id).

        Returns:
            New intercept state, including `rules`.
        """

        payload = InterceptRulesUpdate.model_validate({'rules': rules})

        async with toolkit.services() as services:
            return await services.intercept.set_rules(payload)

    @toolkit.tool('intercept_rules_test', read_only=True)
    async def intercept_rules_test(
        sample: Annotated[Dict[str, Any], Field(description='Message to test: {direction?, method, url, headers: [[name, value]], status_code?, mime?, body?, body_encoding?}. direction defaults to "response" when status_code is given; headers and body are those of the tested message.')],
        rule:   Annotated[Optional[Dict[str, Any]], Field(description=f'One rule to test. {RULE_FORMAT}')] = None,
        rules:  Annotated[Optional[List[Dict[str, Any]]], Field(description='A rule list to test; omit rule and rules to test the saved rules.')] = None,
    ) -> InterceptRuleTestResult:
        """
        Check which rules match a sample message and whether the rules would hold it; nothing changes.

        `held` reflects the rules only, not the switch, options or scope.

        Returns:
            {direction, held, verdict: "excluded"|"included"|"not_included"|"no_include_rules",
            results: [{index, id, action, applies, matched}]}.
        """

        payload = InterceptRuleTest.model_validate({'rule': rule, 'rules': rules, 'sample': sample})

        async with toolkit.services() as services:
            return services.intercept.test_rules(payload)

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
