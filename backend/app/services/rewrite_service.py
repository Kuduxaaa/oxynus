"""
Match and replace use cases: read, replace and test the proxy's rules.
"""

from typing import List

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.events import EventBus
from app.core.exceptions import InvalidValueError
from app.core.proxy.intercept import RequestMessage, ResponseMessage
from app.core.proxy.rewrite import ReplaceRule, RewriteSet, RuleError
from app.runtime.intercept import InterceptRuntime
from app.runtime.rewrite import REWRITE_SETTING, build_rewrite, rewrite_read
from app.schemas.rewrite import (
    ReplaceRuleSpec,
    ReplaceRulesState,
    ReplaceRulesTest,
    ReplaceRulesTestResult,
    ReplaceRulesUpdate,
)
from app.services.base import BaseService
from app.services.intercept_service import InterceptService
from app.services.setting_service import SettingService


class RewriteService(BaseService):
    """
    The proxy's match and replace rules.
    """

    def __init__(self, session: AsyncSession, bus: EventBus, intercept: InterceptRuntime):
        super().__init__(session, bus)

        self.intercept = intercept

    def rules(self) -> ReplaceRulesState:
        """
        The saved rules, in the order they run.
        """

        return ReplaceRulesState(rules=[rewrite_read(rule) for rule in self.intercept.rewrites.rules])

    async def set_rules(self, payload: ReplaceRulesUpdate) -> ReplaceRulesState:
        """
        Replace every rule; they are saved and apply to the next message.

        Raises:
            InvalidValueError: When a rule is not acceptable; nothing is
                saved, and the details name the rule index and field.
        """

        rewrites = self._compile(payload.rules)

        if rewrites != self.intercept.rewrites:
            stored = [rewrite_read(rule).model_dump(mode='json') for rule in rewrites.rules]
            await SettingService(self.session, self.bus).set(REWRITE_SETTING, stored)

            self.intercept.rewrites = rewrites
            await self.bus.emit('proxy.match_replace', self.rules().model_dump(mode='json'))

        return self.rules()

    def test(self, payload: ReplaceRulesTest) -> ReplaceRulesTestResult:
        """
        Run rules on a sample message; nothing is changed.

        Raises:
            InvalidValueError: When a rule or a base64 body is not
                acceptable.
        """

        rewrites = self.intercept.rewrites if payload.rules is None else self._compile(payload.rules)
        sample = payload.sample
        body = b'' if sample.body is None else InterceptService._decode_body(sample.body, sample.body_encoding)
        direction = sample.direction or ('response' if sample.status_code is not None else 'request')

        if direction == 'response':
            message = ResponseMessage(
                status_code  = sample.status_code or 200,
                reason       = 'OK',
                http_version = 'HTTP/1.1',
                headers      = list(sample.headers),
                body         = body,
            )

        else:
            message = RequestMessage(method=sample.method, url=sample.url, http_version='HTTP/1.1', headers=list(sample.headers), body=body)

        result = rewrites.apply(direction, message, payload.in_scope)
        final = result or message

        if isinstance(final, ResponseMessage):
            first_line = f'{final.http_version} {final.status_code} {final.reason}'.strip()

        else:
            first_line = f'{final.method} {final.url} {final.http_version}'

        return ReplaceRulesTestResult(
            changed    = result is not None,
            first_line = first_line,
            headers    = [[name, value] for name, value in final.headers],
            body       = final.body.decode('utf-8', errors='replace'),
        )

    @staticmethod
    def _compile(specs: List[ReplaceRuleSpec]) -> RewriteSet:
        """
        Validate an ordered rule list.

        Raises:
            InvalidValueError: When a rule is not acceptable or two rules
                share an id.
        """

        rules: List[ReplaceRule] = []
        seen = set()

        for index, spec in enumerate(specs):
            try:
                rule = build_rewrite(spec)

            except RuleError as error:
                raise InvalidValueError(f'Rule {index}: {error.field}: {error.message}', details={'index': index, 'field': error.field}) from error

            if rule.id in seen:
                raise InvalidValueError(f'Rule {index}: id: duplicate id {rule.id}', details={'index': index, 'field': 'id'})

            seen.add(rule.id)
            rules.append(rule)

        return RewriteSet(tuple(rules))
