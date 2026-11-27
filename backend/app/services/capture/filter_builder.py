"""
Building a capture filter from saved or submitted settings.
"""

import uuid

from typing import List, Optional, Set

from pydantic import ValidationError

from app.core.capture import CaptureFilter, CaptureRule
from app.core.exceptions import InvalidValueError
from app.core.proxy.intercept_rules import RuleError
from app.schemas.capture import CaptureRuleRead, CaptureRuleSpec, CaptureSettingsUpdate
from app.utils.logger import logger


def build_rule(spec: CaptureRuleSpec) -> CaptureRule:
    """
    Validate and compile one rule.

    Args:
        spec: Rule as sent by a client.

    Returns:
        CaptureRule.

    Raises:
        RuleError: If the rule is not acceptable.
    """

    return CaptureRule(
        id       = str(spec.id or uuid.uuid4()),
        enabled  = spec.enabled,
        action   = spec.action,
        field    = spec.field,
        operator = spec.operator,
        value    = spec.value,
        negate   = spec.negate,
        note     = spec.note,
    )


def build_filter(settings: CaptureSettingsUpdate) -> CaptureFilter:
    """
    Build the filter of submitted settings, rejecting the first bad rule.

    Args:
        settings: Submitted settings.

    Returns:
        CaptureFilter.

    Raises:
        InvalidValueError: Naming the index and field of a bad rule, or a
            duplicate id.
    """

    rules: List[CaptureRule] = []
    seen: Set[str] = set()

    for index, spec in enumerate(settings.rules):
        try:
            rule = build_rule(spec)

        except RuleError as error:
            raise InvalidValueError(
                f'Rule {index}: {error.field}: {error.message}',
                details = {'index': index, 'field': error.field},
            ) from error

        if rule.id in seen:
            raise InvalidValueError(f'Rule {index}: id: duplicate id {rule.id}', details={'index': index, 'field': 'id'})

        seen.add(rule.id)
        rules.append(rule)

    return CaptureFilter(
        in_scope_only  = settings.in_scope_only,
        exclude_static = settings.exclude_static,
        rules          = tuple(rules),
    )


def load_settings(value: Optional[dict]) -> CaptureSettingsUpdate:
    """
    Read saved settings, dropping what no longer validates.

    A saved value that does not validate as a whole falls back to the
    defaults (record everything); a single bad rule is dropped and logged.

    Args:
        value: Stored JSON value, or None.

    Returns:
        Settings whose rules all build.
    """

    if not isinstance(value, dict):
        return CaptureSettingsUpdate()

    rules = value.get('rules') if isinstance(value.get('rules'), list) else []

    try:
        settings = CaptureSettingsUpdate.model_validate({**value, 'rules': []})

    except ValidationError:
        logger.warning('Ignoring saved capture settings that no longer validate')

        return CaptureSettingsUpdate()

    kept: List[CaptureRuleSpec] = []
    seen: Set[str] = set()

    for index, entry in enumerate(rules):
        try:
            spec = CaptureRuleSpec.model_validate(entry)
            rule = build_rule(spec)

        except (ValidationError, RuleError) as error:
            logger.warning('Ignoring saved capture rule %d: %s', index, error)

            continue

        if rule.id not in seen:
            seen.add(rule.id)
            kept.append(spec.model_copy(update={'id': uuid.UUID(rule.id)}))

    return settings.model_copy(update={'rules': kept})


def rule_read(rule: CaptureRule) -> CaptureRuleRead:
    """
    API representation of a rule.

    Args:
        rule: Built rule.

    Returns:
        CaptureRuleRead.
    """

    return CaptureRuleRead(
        id       = rule.id,
        enabled  = rule.enabled,
        action   = rule.action,
        field    = rule.field,
        operator = rule.operator,
        value    = rule.value,
        negate   = rule.negate,
        note     = rule.note,
    )
