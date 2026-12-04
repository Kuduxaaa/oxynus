"""
Stored match and replace rules.

The rules are persisted as one list under the `proxy.match_replace`
setting and live in the intercept runtime as one immutable RewriteSet, so
a message is always rewritten by either the old or the new rules.
"""

import uuid

from typing import Any, List

from app.core.proxy.rewrite import ReplaceRule, RewriteSet, RuleError
from app.schemas.rewrite import ReplaceRuleRead, ReplaceRuleSpec
from app.utils.logger import logger


REWRITE_SETTING = 'proxy.match_replace'


def build_rewrite(spec: ReplaceRuleSpec) -> ReplaceRule:
    """
    Turn a client rule into a rule the proxy runs.

    Raises:
        RuleError: When the rule is not acceptable.
    """

    return ReplaceRule(
        id            = str(spec.id or uuid.uuid4()),
        target        = spec.target,
        part          = spec.part,
        match         = spec.match,
        replace       = spec.replace,
        regex         = spec.regex,
        enabled       = spec.enabled,
        in_scope_only = spec.in_scope_only,
        comment       = spec.comment,
    )


def rewrite_read(rule: ReplaceRule) -> ReplaceRuleRead:
    """
    A rule as clients read it.
    """

    return ReplaceRuleRead(
        id            = uuid.UUID(rule.id),
        enabled       = rule.enabled,
        target        = rule.target,
        part          = rule.part,
        match         = rule.match,
        replace       = rule.replace,
        regex         = rule.regex,
        in_scope_only = rule.in_scope_only,
        comment       = rule.comment,
    )


def parse_rewrites(value: Any) -> RewriteSet:
    """
    Rebuild stored rules, skipping invalid ones instead of failing startup.

    Args:
        value: Stored JSON value, normally a list of rule objects.

    Returns:
        RewriteSet.
    """

    if not isinstance(value, list):
        return RewriteSet()

    rules: List[ReplaceRule] = []

    for item in value:
        try:
            rules.append(build_rewrite(ReplaceRuleSpec.model_validate(item)))

        except (ValueError, RuleError):
            logger.warning('Skipping a stored match and replace rule that is no longer valid')

    try:
        return RewriteSet(tuple(rules))

    except RuleError:
        logger.warning('Stored match and replace rules are not usable; starting without them')

        return RewriteSet()
