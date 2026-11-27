"""
Payload sources, processing steps and grep matchers of Intruder.
"""

import hashlib

import pytest

from app.core.intruder import MatchSample, ProcessingError, process
from app.core.intruder.matchers import MatcherError, compile_matchers, evaluate
from app.core.intruder.options import OptionsError, build_options
from app.core.intruder.processing import StepError, compile_steps
from app.core.intruder.sources import SourceError, build_source


def run(steps: list, value: str) -> str:
    """
    Compile and apply steps.
    """

    return process(compile_steps(steps), value)


def test_number_ranges_count_and_format() -> None:
    """
    Inclusive ranges in either direction, with Python format specs.
    """

    up = build_source({'kind': 'numbers', 'start': 1, 'stop': 10, 'step': 3, 'format': '03d'})
    down = build_source({'kind': 'numbers', 'start': 5, 'stop': 0, 'step': -2, 'format': 'x'})
    away = build_source({'kind': 'numbers', 'start': 0, 'stop': 5, 'step': -1})

    assert [up.value(index) for index in range(up.count)] == ['001', '004', '007', '010']
    assert [down.value(index) for index in range(down.count)] == ['5', '3', '1']
    assert away.count == 0


@pytest.mark.parametrize('spec, field', [
    ({'kind': 'numbers', 'start': 0, 'stop': 1, 'format': 's'}, 'format'),
    ({'kind': 'numbers', 'start': 0, 'stop': 1, 'format': '{0}'}, 'format'),
    ({'kind': 'numbers', 'start': 0, 'stop': 10 ** 19}, 'stop'),
    ({'kind': 'null', 'count': 0}, 'count'),
    ({'kind': 'list', 'values': ['a'] * 10_001}, 'values'),
    ({'kind': 'list', 'values': [1]}, 'values'),
    ({'kind': 'file'}, 'kind'),
])
def test_invalid_sources_are_refused(spec: dict, field: str) -> None:
    """
    Bad formats, bounds, sizes and kinds fail naming the field.
    """

    with pytest.raises(SourceError) as error:
        build_source(spec)

    assert error.value.field == field


def test_null_and_list_sources() -> None:
    """
    Null payloads are empty strings; lists keep values exactly.
    """

    nulls = build_source({'kind': 'null', 'count': 3})
    listed = build_source({'kind': 'list', 'values': [' a ', '', 'b\n']})

    assert (nulls.count, nulls.value(2)) == (3, '')
    assert [listed.value(index) for index in range(listed.count)] == [' a ', '', 'b\n']


def test_steps_apply_in_order() -> None:
    """
    Prefix, suffix, replace, case and encodings compose in order.
    """

    steps = [
        {'op': 'prefix', 'value': '<'},
        {'op': 'suffix', 'value': '>'},
        {'op': 'replace', 'find': 'a', 'replace': 'A'},
        {'op': 'case', 'mode': 'upper'},
        {'op': 'url_encode'},
    ]

    assert run(steps, 'a b/ä') == '%3CA%20B%2F%C3%84%3E'
    assert run([{'op': 'url_encode', 'all': True}], 'ab') == '%61%62'
    assert run([{'op': 'url_decode'}], '%3Cx%20y%FF') == '<x y�'


def test_base64_hex_and_hash_steps() -> None:
    """
    Encodings round trip; hashes are hex digests of the UTF-8 bytes.
    """

    assert run([{'op': 'base64_encode'}], 'é=1') == 'w6k9MQ=='
    assert run([{'op': 'base64_encode'}, {'op': 'base64_decode'}], 'é=1') == 'é=1'
    assert run([{'op': 'hex_encode'}], 'é') == 'c3a9'
    assert run([{'op': 'hex_decode'}], 'c3a9') == 'é'
    assert run([{'op': 'hash', 'algorithm': 'sha256'}], 'x') == hashlib.sha256(b'x').hexdigest()
    assert run([{'op': 'hash', 'algorithm': 'md5'}, {'op': 'case', 'mode': 'upper'}], 'x') == hashlib.md5(b'x').hexdigest().upper()


def test_regex_replace_is_bounded() -> None:
    """
    A regex replacement works; an invalid regex is refused when compiled.
    """

    assert run([{'op': 'replace', 'find': r'\d+', 'replace': '#', 'regex': True}], 'a1b22') == 'a#b#'
    assert run([{'op': 'replace', 'find': r'(a)', 'replace': r'\1\1', 'regex': True}], 'a') == '\\1\\1'

    with pytest.raises(StepError) as error:
        compile_steps([{'op': 'replace', 'find': '(', 'regex': True}])

    assert (error.value.index, error.value.field) == (0, 'find')


@pytest.mark.parametrize('steps, value', [
    ([{'op': 'base64_decode'}], 'not base64!'),
    ([{'op': 'base64_decode'}], '/w=='),
    ([{'op': 'hex_decode'}], 'zz'),
    ([{'op': 'prefix', 'value': 'x' * 4096}] * 16, 'y' * 10),
])
def test_processing_failures_are_reported_per_value(steps: list, value: str) -> None:
    """
    Invalid input to a decode step, decoded bytes that are not text, or a
    value grown past the limit fail for that value only.
    """

    with pytest.raises(ProcessingError):
        run(steps, value)


def test_unknown_steps_and_too_many_steps_are_refused() -> None:
    """
    Unknown ops, missing modes and more than 16 steps are refused.
    """

    for steps in ([{'op': 'rot13'}], [{'op': 'case'}], [{'op': 'suffix', 'value': 'x'}] * 17):
        with pytest.raises(StepError):
            compile_steps(steps)


def sample(**fields) -> MatchSample:
    """
    A response sample.
    """

    defaults = {'status_code': 200, 'length': 10, 'duration_ms': 50, 'headers': [('Server', 'nginx')], 'body': b'Welcome admin'}

    return MatchSample(**{**defaults, **fields})


def test_matchers_record_their_ids() -> None:
    """
    Status, length, literal and regex text in headers or body, and time
    matchers report the ids that matched; negate inverts.
    """

    matchers = compile_matchers([
        {'kind': 'status', 'values': [200, 302]},
        {'kind': 'length', 'min': 5, 'max': 9},
        {'kind': 'text', 'value': 'ADMIN', 'id': 'admin'},
        {'kind': 'text', 'value': 'ADMIN', 'case_sensitive': True, 'id': 'exact'},
        {'kind': 'text', 'part': 'headers', 'mode': 'regex', 'value': r'^Server: ngin.', 'id': 'nginx'},
        {'kind': 'time', 'above_ms': 40, 'id': 'slow'},
        {'kind': 'status', 'values': [500], 'negate': True, 'id': 'not500'},
    ])

    assert evaluate(matchers, sample()) == ['m1', 'admin', 'nginx', 'slow', 'not500']
    assert evaluate(matchers, sample(status_code=500, length=7, duration_ms=10, body=b'')) == ['m2', 'nginx']


@pytest.mark.parametrize('specs, field', [
    ([{'kind': 'status', 'values': [99]}], 'values'),
    ([{'kind': 'length'}], 'min'),
    ([{'kind': 'length', 'min': 5, 'max': 1}], 'max'),
    ([{'kind': 'text', 'mode': 'regex', 'value': '(a'}], 'value'),
    ([{'kind': 'text', 'value': 'x' * 513}], 'value'),
    ([{'kind': 'time'}], 'above_ms'),
    ([{'kind': 'text', 'value': 'a', 'id': 'x'}, {'kind': 'text', 'value': 'b', 'id': 'x'}], 'id'),
    ([{'kind': 'text', 'value': 'a', 'id': 'bad id'}], 'id'),
])
def test_invalid_matchers_are_refused(specs: list, field: str) -> None:
    """
    Out-of-range values, invalid or oversized regexes and duplicate ids
    are refused when the attack is saved.
    """

    with pytest.raises(MatcherError) as error:
        compile_matchers(specs)

    assert error.value.field == field


def test_catastrophic_regex_is_cut_by_time() -> None:
    """
    A backtracking regex on a large body stops at the time bound and
    counts as no match instead of stalling the attack.
    """

    matchers = compile_matchers([{'kind': 'text', 'mode': 'regex', 'value': r'(a+)+$', 'id': 'slow'}])

    assert evaluate(matchers, sample(body=b'a' * 60_000 + b'!')) == []
    assert matchers[0].timeouts.get('regex') == 1


def test_options_take_defaults_and_refuse_out_of_range() -> None:
    """
    Missing options take their defaults; out-of-range or unknown ones fail.
    """

    options = build_options({'rate': 2})

    assert (options.concurrency, options.rate, options.timeout, options.retries, options.update_content_length) == (4, 2.0, 30, 1, True)

    for spec in ({'concurrency': 21}, {'rate': 0.1}, {'retries': 6}, {'speed': 1}, {'timeout': True}):
        with pytest.raises(OptionsError):
            build_options(spec)
