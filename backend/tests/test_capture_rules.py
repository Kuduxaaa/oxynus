"""
Capture filter logic: rule validation and bounds, operators, the static
preset and how scope, preset and rules combine.
"""

import time

import pytest

from app.core.capture import CaptureFilter, CaptureRule, CaptureSample, is_static, path_extension
from app.core.proxy.intercept_rules import MAX_VALUE_LENGTH, RuleError


def rule(field: str, operator: str, value: str, action: str = 'exclude', **options) -> CaptureRule:
    """
    Build an enabled rule.
    """

    return CaptureRule(id='r', enabled=options.pop('enabled', True), action=action, field=field, operator=operator, value=value, **options)


def sample(path: str = '/', host: str = 'app.test', method: str = 'GET', mime: str = None) -> CaptureSample:
    """
    Exchange parts for a test.
    """

    return CaptureSample(method=method, host=host, path=path, mime=mime)


def test_rules_are_validated_when_built() -> None:
    """
    Unknown fields and operators, over-long values, broken regexes and
    empty lists are rejected naming the attribute.
    """

    cases = [
        ({'field': 'status', 'operator': 'equals', 'value': '200'}, 'field'),
        ({'field': 'host', 'operator': 'like', 'value': 'x'}, 'operator'),
        ({'field': 'host', 'operator': 'equals', 'value': 'x' * (MAX_VALUE_LENGTH + 1)}, 'value'),
        ({'field': 'path', 'operator': 'regex', 'value': '(unclosed'}, 'value'),
        ({'field': 'extension', 'operator': 'one_of', 'value': ' , ,'}, 'value'),
    ]

    for attributes, field in cases:
        with pytest.raises(RuleError) as caught:
            rule(**attributes)

        assert caught.value.field == field

    with pytest.raises(RuleError):
        rule('host', 'equals', 'x', action='hold')


def test_operators_and_case_rules() -> None:
    """
    Host, method, extension and mime ignore case; path does not, except
    with the wildcard operator.
    """

    assert rule('host', 'equals', 'CDN.Example.com').matches(sample(host='cdn.example.com'))
    assert rule('host', 'ends_with', '.example.com').matches(sample(host='a.example.com'))
    assert rule('host', 'wildcard', '*.example.com').matches(sample(host='a.example.com'))
    assert rule('method', 'one_of', 'options, head').matches(sample(method='OPTIONS'))
    assert rule('path', 'starts_with', '/static/').matches(sample('/static/app.js'))
    assert not rule('path', 'contains', '/Static').matches(sample('/static/app.js'))
    assert rule('path', 'wildcard', '/STATIC/*').matches(sample('/static/app.js'))
    assert rule('path', 'regex', r'^/api/v\d+/health$').matches(sample('/api/v2/health'))
    assert rule('extension', 'one_of', '.PNG, jpg').matches(sample('/a/b.png'))
    assert not rule('extension', 'one_of', 'png').matches(sample('/a/png'))
    assert rule('mime', 'starts_with', 'image/').matches(sample(mime='Image/PNG'))
    assert not rule('mime', 'contains', 'image').matches(sample())
    assert rule('mime', 'contains', 'image', negate=True).matches(sample())


def test_regex_input_and_time_are_bounded() -> None:
    """
    A catastrophic pattern on a long path stops at the timeout, counts as
    no match and is recorded on the rule.
    """

    slow = rule('path', 'regex', r'(a+)+$')
    started = time.monotonic()

    assert slow.matches(sample('/' + 'a' * 5000 + '!')) is False
    assert time.monotonic() - started < 2
    assert slow.timeouts == 1


def test_static_preset() -> None:
    """
    The preset covers image, font, style sheet and media extensions and
    media types; other content is recorded.
    """

    assert path_extension('/img/logo.PNG') == 'png' and path_extension('/a.b/c') == '' and path_extension('/.env') == ''

    assert is_static('/img/logo.png', None)
    assert is_static('/fonts/a.woff2', None)
    assert is_static('/theme.css', 'text/plain')
    assert is_static('/avatar', 'image/jpeg')
    assert is_static('/stream', 'video/mp4')
    assert is_static('/font', 'application/vnd.ms-fontobject')
    assert not is_static('/app.js', 'application/javascript')
    assert not is_static('/api/users', 'application/json')


def test_filter_combines_scope_preset_and_rules() -> None:
    """
    Scope is checked first, then the preset, then exclude and include
    rules with intercept semantics; disabled rules never apply.
    """

    capture = CaptureFilter(
        in_scope_only  = True,
        exclude_static = True,
        rules          = (
            rule('path', 'starts_with', '/health'),
            rule('host', 'ends_with', 'app.test', action='include'),
            rule('method', 'equals', 'GET', enabled=False),
        ),
    )

    assert capture.skip_reason(sample('/x', host='other.test'), in_scope=False) == 'out_of_scope'
    assert capture.skip_reason(sample('/logo.png'), in_scope=True) == 'static'
    assert capture.skip_reason(sample('/health'), in_scope=True) == 'excluded'
    assert capture.skip_reason(sample('/x', host='api.other.test'), in_scope=True) == 'not_included'
    assert capture.skip_reason(sample('/x'), in_scope=True) is None


def test_intercepted_exchanges_and_empty_filters_record_everything() -> None:
    """
    An exchange held in intercept is always recorded; a filter with no
    option and no enabled rule records everything.
    """

    strict = CaptureFilter(in_scope_only=True, rules=(rule('host', 'wildcard', '*'),))

    assert strict.skip_reason(sample(), in_scope=False, intercepted=True) is None
    assert strict.skip_reason(sample(), in_scope=True) == 'excluded'

    assert CaptureFilter(rules=(rule('host', 'wildcard', '*', enabled=False),)).records_everything
    assert CaptureFilter().skip_reason(sample(), in_scope=False) is None
