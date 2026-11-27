"""
Intercept filter rule tests: the pure matcher, rule validation, regex
bounds, include/exclude semantics and tolerant loading of stored rules.
"""

import time

from typing import Any

import pytest

from app.core.proxy.intercept import RequestMessage, ResponseMessage
from app.core.proxy.intercept_rules import (
    MAX_VALUE_LENGTH,
    PATTERN_WINDOW,
    REGEX_TIMEOUT,
    InterceptRule,
    RuleError,
    RuleSet,
    Sample,
)
from app.runtime.intercept import InterceptRuntime


REQUEST = Sample(
    direction = 'request',
    method    = 'POST',
    url       = 'https://API.Example.com:8443/v1/Users?id=7&debug=1',
    headers   = (('Content-Type', 'application/json'), ('X-Token', 'Secret'), ('X-Token', 'other')),
    body      = b'{"name": "Alice"}',
)

RESPONSE = Sample(
    direction   = 'response',
    method      = 'POST',
    url         = 'https://api.example.com/v1/users?id=7',
    headers     = (('Content-Type', 'Application/JSON; charset=utf-8'), ('Server', 'nginx')),
    body        = b'{"ok": true}',
    status_code = 404,
)


def rule(field: str = 'host', operator: str = 'equals', value: str = 'api.example.com', **changes: Any) -> InterceptRule:
    """
    Build a rule with defaults.

    Args:
        field: Tested field.
        operator: Comparison.
        value: Value.
        **changes: Other attributes.

    Returns:
        InterceptRule.
    """

    attributes = {
        'id':       changes.pop('id', f'{field}-{operator}-{value}'),
        'enabled':  True,
        'action':   'include',
        'target':   'both' if field not in ('status', 'mime') else 'response',
        'field':    field,
        'operator': operator,
        'value':    value,
        **changes,
    }

    return InterceptRule(**attributes)


@pytest.mark.parametrize(('field', 'operator', 'value', 'expected'), [
    ('host',   'equals',      'api.example.com',      True),
    ('host',   'equals',      'API.EXAMPLE.COM',      True),
    ('host',   'ends_with',   '.example.com',         True),
    ('host',   'wildcard',    '*.EXAMPLE.com',        True),
    ('host',   'equals',      'example.com',          False),
    ('method', 'equals',      'post',                 True),
    ('method', 'regex',       '^(GET|POST)$',         True),
    ('path',   'equals',      '/v1/Users',            True),
    ('path',   'equals',      '/v1/users',            False),
    ('path',   'starts_with', '/v1/',                 True),
    ('path',   'contains',    'users',                False),
    ('path',   'wildcard',    '/v1/users',            True),
    ('path',   'regex',       'users',                False),
    ('path',   'regex',       '(?i)users',            True),
    ('query',  'contains',    'debug=1',              True),
    ('query',  'equals',      'id=7&debug=1',         True),
    ('query',  'starts_with', '?',                    False),
    ('url',    'starts_with', 'https://API.Example',  True),
    ('url',    'ends_with',   'debug=1',              True),
    ('url',    'wildcard',    'https://*/v1/*',       True),
    ('body',   'contains',    '"Alice"',              True),
    ('body',   'contains',    'alice',                False),
    ('body',   'regex',       r'"name":\s*"A',        True),
])
def test_request_fields_and_operators(field: str, operator: str, value: str, expected: bool) -> None:
    """
    Every request field with every operator, including case rules: host
    and method ignore case, path/query/url/body do not, wildcard always
    ignores case.
    """

    assert rule(field, operator, value).matches(REQUEST) is expected


def test_header_rules() -> None:
    """
    Header names ignore case, values do not, any duplicate may match and
    a negated rule matches an absent header.
    """

    assert rule('header', 'equals', 'Secret', header_name='x-token').matches(REQUEST)
    assert rule('header', 'equals', 'other', header_name='X-TOKEN').matches(REQUEST)
    assert not rule('header', 'equals', 'secret', header_name='x-token').matches(REQUEST)
    assert rule('header', 'wildcard', 'sec*', header_name='x-token').matches(REQUEST)
    assert not rule('header', 'contains', '', header_name='x-missing').matches(REQUEST)
    assert rule('header', 'contains', '', header_name='x-missing', negate=True).matches(REQUEST)
    assert not rule('header', 'equals', 'Secret', header_name='x-token', negate=True).matches(REQUEST)


def test_response_fields() -> None:
    """
    status and mime read the response; mime ignores case and parameters;
    request-line fields read the originating request; header and body
    read the response itself.
    """

    assert rule('status', 'equals', '404').matches(RESPONSE)
    assert rule('status', 'starts_with', '4').matches(RESPONSE)
    assert rule('status', 'wildcard', '4??').matches(RESPONSE)
    assert not rule('status', 'regex', '^5').matches(RESPONSE)

    assert rule('mime', 'equals', 'application/json').matches(RESPONSE)
    assert rule('mime', 'ends_with', '/JSON').matches(RESPONSE)
    assert not rule('mime', 'contains', 'charset').matches(RESPONSE)

    assert rule('method', 'equals', 'POST').matches(RESPONSE)
    assert rule('path', 'equals', '/v1/users').matches(RESPONSE)
    assert rule('header', 'equals', 'nginx', header_name='server').matches(RESPONSE)
    assert rule('body', 'contains', '"ok"').matches(RESPONSE)
    assert not rule('body', 'contains', 'Alice').matches(RESPONSE)

    assert not rule('status', 'equals', '404').matches(REQUEST)
    assert rule('mime', 'equals', 'text/html', negate=True).matches(REQUEST)


def test_sample_from_messages() -> None:
    """
    A response sample keeps the request line of the request that was sent
    and the headers and body of the response.
    """

    request = RequestMessage('GET', 'http://shop.test/cart?x=1', 'HTTP/1.1', [('Cookie', 'a=b')], b'req')
    response = ResponseMessage(302, 'Found', 'HTTP/1.1', [('Content-Type', 'text/html')], b'resp')

    held_request = Sample.of('request', request)
    held_response = Sample.of('response', request, response)

    assert held_request.headers == (('Cookie', 'a=b'),)
    assert held_request.body == b'req'
    assert held_response.method == 'GET'
    assert held_response.status_code == 302
    assert held_response.body == b'resp'
    assert rule('host', 'equals', 'shop.test').matches(held_response)
    assert rule('query', 'equals', 'x=1').matches(held_response)
    assert not rule('header', 'contains', '', header_name='cookie').matches(held_response)


def test_url_edge_cases_and_body_decoding() -> None:
    """
    Empty paths read as '/', IPv6 hosts lose their brackets, and invalid
    UTF-8 in a body is replaced instead of failing.
    """

    bare = Sample(direction='request', method='GET', url='http://[::1]:8080', body=b'caf\xc3\xa9 \xff end')

    assert rule('path', 'equals', '/').matches(bare)
    assert rule('host', 'equals', '::1').matches(bare)
    assert rule('query', 'equals', '').matches(bare)
    assert rule('body', 'contains', 'café � end').matches(bare)


def test_negate_inverts_every_operator() -> None:
    """
    negate flips the outcome.
    """

    for operator, value in (('equals', 'api.example.com'), ('contains', 'example'), ('regex', 'example')):
        assert rule('host', operator, value).matches(REQUEST)
        assert not rule('host', operator, value, negate=True).matches(REQUEST)


@pytest.mark.parametrize(('attributes', 'field'), [
    ({'field': 'status', 'operator': 'equals', 'value': '200', 'target': 'both'},    'target'),
    ({'field': 'mime',   'operator': 'equals', 'value': 'x/y', 'target': 'request'}, 'target'),
    ({'field': 'header', 'operator': 'equals', 'value': 'x'},                        'header_name'),
    ({'field': 'path',   'operator': 'equals', 'value': 'x', 'header_name': 'a'},    'header_name'),
    ({'field': 'path',   'operator': 'regex',  'value': '(unclosed'},                'value'),
    ({'field': 'path',   'operator': 'regex',  'value': '[z-a]'},                    'value'),
    ({'field': 'body',   'operator': 'regex',  'value': '*leading'},                 'value'),
    ({'field': 'path',   'operator': 'equals', 'value': 'x' * (MAX_VALUE_LENGTH + 1)}, 'value'),
    ({'field': 'path',   'operator': 'like',   'value': 'x'},                        'operator'),
    ({'field': 'cookie', 'operator': 'equals', 'value': 'x'},                        'field'),
    ({'field': 'path',   'operator': 'equals', 'value': 'x', 'action': 'hold'},      'action'),
])
def test_invalid_rules_are_rejected(attributes: dict, field: str) -> None:
    """
    Response-only fields, header names, operators and regexes are checked
    when the rule is built, naming the offending attribute.
    """

    attributes = {'target': 'both', **attributes}

    with pytest.raises(RuleError) as raised:
        rule(**attributes)

    assert raised.value.field == field


def test_regex_syntax_and_value_length() -> None:
    """
    Python regex syntax works, including atomic groups and possessive
    quantifiers; a value of exactly the maximum length is accepted.
    """

    sample = Sample('request', 'GET', 'http://h/api/v2/items')

    assert rule('path', 'regex', r'^/api/v\d+/').matches(sample)
    assert rule('path', 'regex', '(?>/[a-z0-9]+)+$').matches(sample)
    assert rule('path', 'regex', '(?:/[a-z0-9]++)+$').matches(sample)
    assert not rule('path', 'regex', '^/API').matches(sample)
    assert rule('host', 'regex', '^H$').matches(sample)
    assert rule('path', 'equals', 'x' * MAX_VALUE_LENGTH).value


def test_regex_and_wildcard_see_a_bounded_window() -> None:
    """
    Patterns only see the first PATTERN_WINDOW characters; text operators
    see everything.
    """

    body = b'a' * PATTERN_WINDOW + b'NEEDLE'
    sample = Sample(direction='request', method='POST', url='http://h/', body=body)

    assert not rule('body', 'regex', 'NEEDLE').matches(sample)
    assert not rule('body', 'wildcard', '*NEEDLE').matches(sample)
    assert rule('body', 'regex', '^a{1000}').matches(sample)
    assert rule('body', 'contains', 'NEEDLE').matches(sample)
    assert rule('body', 'ends_with', 'NEEDLE').matches(sample)


@pytest.mark.parametrize('pattern', ['(a+)+$', '.*a.*b', r'(\w+\s?)*$'])
def test_catastrophic_regex_is_stopped_by_the_timeout(pattern: str) -> None:
    """
    Exponential and polynomial patterns that would run for minutes on the
    window are stopped after REGEX_TIMEOUT and count as no match (negate
    then matches); the rule records the timeout.
    """

    sample = Sample(direction='request', method='POST', url='http://h/', body=b'a' * (PATTERN_WINDOW - 1) + b'!')
    slow = rule('body', 'regex', pattern)
    started = time.perf_counter()

    assert slow.matches(sample) is False
    assert rule('body', 'regex', pattern, negate=True).matches(sample) is True
    assert time.perf_counter() - started < 20 * REGEX_TIMEOUT
    assert slow.timeouts == 1


def test_include_exclude_semantics() -> None:
    """
    No rules hold everything; an exclude match always wins; include rules
    only constrain the directions they target; disabled rules are ignored.
    """

    include_api = rule('host', 'equals', 'api.example.com', id='inc')
    exclude_post = rule('method', 'equals', 'POST', id='exc', action='exclude')
    include_other = rule('host', 'equals', 'other.test', id='other', target='request')
    disabled_exclude = rule('host', 'contains', 'example', id='off', action='exclude', enabled=False)

    assert RuleSet().holds(REQUEST)
    assert RuleSet((include_api,)).holds(REQUEST)
    assert not RuleSet((include_other,)).holds(REQUEST)
    assert RuleSet((include_other, include_api)).holds(REQUEST)
    assert not RuleSet((include_api, exclude_post)).holds(REQUEST)
    assert RuleSet((include_api, disabled_exclude)).holds(REQUEST)

    assert RuleSet((include_other,)).holds(RESPONSE)
    assert not RuleSet((exclude_post,)).holds(RESPONSE)

    only_responses_404 = rule('status', 'equals', '404', id='404')

    assert RuleSet((only_responses_404,)).holds(REQUEST)
    assert RuleSet((only_responses_404,)).holds(RESPONSE)
    assert not RuleSet((rule('status', 'equals', '200', id='200'),)).holds(RESPONSE)


def test_evaluate_explains_the_decision() -> None:
    """
    evaluate agrees with holds and reports every rule, applying or not.
    """

    include_other = rule('host', 'equals', 'other.test', id='other', target='request')
    exclude_post = rule('method', 'equals', 'POST', id='exc', action='exclude', target='response')
    rules = RuleSet((include_other, exclude_post))

    evaluation = rules.evaluate(REQUEST)

    assert (evaluation.held, evaluation.verdict) == (False, 'not_included')
    assert [(item.rule.id, item.applies, item.matched) for item in evaluation.outcomes] == [
        ('other', True, False),
        ('exc', False, True),
    ]

    assert rules.evaluate(RESPONSE).verdict == 'excluded'
    assert RuleSet().evaluate(REQUEST).verdict == 'no_include_rules'
    assert RuleSet((rule(id='api'),)).evaluate(REQUEST).verdict == 'included'

    for sample in (REQUEST, RESPONSE):
        assert rules.evaluate(sample).held == rules.holds(sample)


def test_rule_equality_ignores_compiled_matcher() -> None:
    """
    Rules built twice from the same attributes are equal, so unchanged
    rule lists are not re-saved or re-announced.
    """

    assert RuleSet((rule('path', 'regex', '^/a'),)) == RuleSet((rule('path', 'regex', '^/a'),))
    assert rule('path', 'regex', '^/a') != rule('path', 'regex', '^/b')


def test_stored_rules_are_loaded_tolerantly() -> None:
    """
    Invalid stored rules are skipped with a warning; the valid ones load
    in order and a value of the wrong shape loads nothing.
    """

    good = {
        'id':       '7d4f6a52-4b1e-4c4e-9a43-2a0f7b6c1d10',
        'enabled':  True,
        'action':   'exclude',
        'target':   'request',
        'field':    'path',
        'operator': 'ends_with',
        'value':    '.png',
        'negate':   False,
    }

    stored = [
        good,
        {**good, 'id': 'not-a-uuid'},
        {**good, 'id': '0b6d7c55-2a59-4f61-8a2f-2d4a6c0e9f11', 'operator': 'regex', 'value': '(unclosed'},
        {**good, 'id': '1c7e8d66-3b6a-4a72-9b3a-3e5b7d1f0a22', 'field': 'status'},
        {**good},
        'garbage',
        {**good, 'id': '2d8f9e77-4c7b-4b83-8c4b-4f6c8e2a1b33', 'value': '.jpg'},
    ]

    rules = InterceptRuntime.parse_rules(stored)

    assert [item.value for item in rules.rules] == ['.png', '.jpg']
    assert InterceptRuntime.parse_rules({'rules': []}) == RuleSet()
    assert InterceptRuntime.parse_rules(None) == RuleSet()
