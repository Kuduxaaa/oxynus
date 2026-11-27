"""
Upstream TLS policy unit tests: exception patterns, policy building,
stored values, contexts and failure messages.
"""

import ssl

from pathlib import Path

import pytest

from app.core.tls import (
    DEFAULT_POLICY,
    TLS_FAILURE_PREFIX,
    UpstreamTLSPolicy,
    describe_failure,
    insecure_context,
    matches,
    normalize_pattern,
    tls_failure_message,
    verification_error,
)


@pytest.mark.parametrize('raw, canonical', [
    ('Example.COM',       'example.com'),
    ('example.com.',      'example.com'),
    ('*.Lab.Example.com', '*.lab.example.com'),
    ('127.0.0.1',         '127.0.0.1'),
    ('[::1]',             '::1'),
    ('2001:DB8::0001',    '2001:db8::1'),
    ('under_score.local', 'under_score.local'),
])
def test_valid_patterns_are_canonical(raw: str, canonical: str) -> None:
    """
    Accepted patterns are lower-cased and stripped of brackets and dots.
    """

    assert normalize_pattern(raw) == canonical


@pytest.mark.parametrize('raw', [
    '',
    '   ',
    '*',
    '*example.com',
    'ex*ample.com',
    '*.*.example.com',
    '*.127.0.0.1',
    'https://example.com',
    'example.com:443',
    'example.com/path',
    '-bad.example.com',
])
def test_invalid_patterns_are_rejected(raw: str) -> None:
    """
    Only exact hosts and leading `*.` suffixes are accepted.
    """

    with pytest.raises(ValueError):
        normalize_pattern(raw)


@pytest.mark.parametrize('pattern, host, expected', [
    ('example.com',   'EXAMPLE.com',       True),
    ('example.com',   'api.example.com',   False),
    ('*.example.com', 'api.example.com',   True),
    ('*.example.com', 'a.b.example.com',   True),
    ('*.example.com', 'example.com',       False),
    ('*.example.com', 'evilexample.com',   False),
    ('*.example.com', 'example.com.evil',  False),
    ('::1',           '[::1]',             True),
    ('127.0.0.1',     '127.0.0.2',         False),
])
def test_pattern_matching(pattern: str, host: str, expected: bool) -> None:
    """
    Suffix patterns cover names below the suffix only, never the apex or a
    look-alike name.
    """

    assert matches(pattern, host) is expected


def test_default_policy_verifies_every_host() -> None:
    """
    Without configuration every host is verified with hostname checking.
    """

    context = DEFAULT_POLICY.context('example.com')

    assert DEFAULT_POLICY.verifies('example.com')
    assert context.verify_mode == ssl.CERT_REQUIRED
    assert context.check_hostname is True


def test_exceptions_skip_verification_only_where_configured() -> None:
    """
    A listed host gets the insecure context; others stay verified.
    """

    policy = UpstreamTLSPolicy.build(insecure_hosts=['*.lab.local', 'LAB.local', 'lab.local'])

    assert policy.insecure_hosts == ('*.lab.local', 'lab.local')
    assert policy.exception_for('api.lab.local') == '*.lab.local'
    assert policy.context('api.lab.local') is insecure_context()
    assert policy.context('example.com').verify_mode == ssl.CERT_REQUIRED

    everything = UpstreamTLSPolicy.build(allow_insecure=True)

    assert everything.exception_for('example.com') == 'allow_insecure'
    assert everything.context('example.com').verify_mode == ssl.CERT_NONE


def test_build_rejects_bad_bundle_and_pattern(tmp_path: Path) -> None:
    """
    An invalid pattern or a CA bundle that is missing or holds no CA is
    rejected when the policy is built.
    """

    junk = tmp_path / 'junk.pem'
    junk.write_text('not a certificate')

    with pytest.raises(ValueError):
        UpstreamTLSPolicy.build(insecure_hosts=['*'])

    with pytest.raises(ValueError, match='not a file'):
        UpstreamTLSPolicy.build(ca_bundle=str(tmp_path / 'missing.pem'))

    with pytest.raises(ValueError):
        UpstreamTLSPolicy.build(ca_bundle=str(junk))


def test_stored_value_round_trip_and_lenient_load(tmp_path: Path) -> None:
    """
    `to_value`/`from_value` round-trip; a stored value that no longer
    validates keeps verification on instead of failing open.
    """

    policy = UpstreamTLSPolicy.build(insecure_hosts=['lab.local'])

    assert UpstreamTLSPolicy.from_value(policy.to_value()) == policy
    assert UpstreamTLSPolicy.from_value(None) == DEFAULT_POLICY
    assert UpstreamTLSPolicy.from_value('garbage') == DEFAULT_POLICY

    loaded = UpstreamTLSPolicy.from_value({
        'allow_insecure': 'yes',
        'insecure_hosts': ['ok.local', '*bad'],
        'ca_bundle':      str(tmp_path / 'deleted.pem'),
    })

    assert loaded.allow_insecure is False
    assert loaded.insecure_hosts == ('ok.local',)
    assert loaded.ca_bundle is None


def test_failure_message_names_the_fix() -> None:
    """
    The message starts with the shared prefix, gives OpenSSL's reason and
    tells the researcher how to add an exception.
    """

    error = ssl.SSLCertVerificationError(1, 'certificate verify failed')
    error.verify_message = 'self-signed certificate'

    message = describe_failure(error, 'lab.local')

    assert message.startswith(f'{TLS_FAILURE_PREFIX}: self-signed certificate.')
    assert '"lab.local"' in message
    assert 'insecure_hosts' in message
    assert 'ca_bundle' in message


def test_verification_error_is_found_in_wrapped_exceptions() -> None:
    """
    The verification error is found directly, as a cause (httpx) and as
    `certificate_error` (aiohttp); other errors are not mistaken for it.
    """

    original = ssl.SSLCertVerificationError(1, 'certificate verify failed')

    class Wrapper(Exception):
        """
        Stand-in for aiohttp's ClientConnectorCertificateError shape.
        """

        certificate_error = original

    try:
        try:
            raise original

        except ssl.SSLError as inner:
            raise ConnectionError('connect failed') from inner

    except ConnectionError as chained:
        assert verification_error(chained) is original

    assert verification_error(Wrapper()) is original
    assert verification_error(original) is original
    assert verification_error(ConnectionRefusedError()) is None
    assert tls_failure_message(ConnectionRefusedError(), 'x') is None


class RecordingDisplay:
    """
    Collects CLI warnings and errors.
    """

    def __init__(self):
        self.lines = []

    def warn(self, message: str) -> None:
        """
        Record a warning.
        """

        self.lines.append(('warn', message))

    def error(self, message: str) -> None:
        """
        Record an error.
        """

        self.lines.append(('error', message))


def test_cli_options_build_the_policy() -> None:
    """
    `ph proxy` / `ph scan` verify by default, warn about exceptions and
    reject invalid patterns.
    """

    from argparse import Namespace

    from app.cli.tls import tls_policy

    display = RecordingDisplay()

    assert tls_policy(Namespace(insecure=False, insecure_host=[], ca_bundle=None), display) == DEFAULT_POLICY
    assert display.lines == []

    excepted = tls_policy(Namespace(insecure=False, insecure_host=['Lab.local'], ca_bundle=None), display)

    assert excepted.insecure_hosts == ('lab.local',)
    assert display.lines[-1][0] == 'warn'
    assert tls_policy(Namespace(insecure=False, insecure_host=['*'], ca_bundle=None), display) is None
    assert display.lines[-1][0] == 'error'
