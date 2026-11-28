"""
Token format, keyed digests and constant-time verification
(`app/core/agents/tokens.py`).
"""

import pytest

from cryptography.fernet import Fernet

from app.core.agents import tokens
from tests.test_agent_tokens import FORMAT


def test_token_format_digest_and_parse() -> None:
    """
    A token has the documented shape, only its digest depends on the
    pepper, and malformed values are not parsed.
    """

    pepper = tokens.derive_pepper(Fernet.generate_key())
    issued = tokens.issue(pepper)
    presented = tokens.parse(issued.plaintext)

    assert FORMAT.match(issued.plaintext)
    assert presented.lookup == issued.lookup
    assert tokens.verify(pepper, issued.digest, presented.secret)
    assert not tokens.verify(tokens.derive_pepper(Fernet.generate_key()), issued.digest, presented.secret)
    assert not tokens.verify(pepper, issued.digest, presented.secret[:-1] + ('A' if presented.secret[-1] != 'A' else 'B'))
    assert issued.label == f'phm_pat_{issued.lookup}…' and presented.secret not in issued.label

    for value in ('', 'Bearer x', 'phm_pat_short_x', issued.plaintext[:-1], issued.plaintext.replace('phm_pat_', 'phm_tok_'), issued.plaintext.upper()):
        assert tokens.parse(value) is None


def test_lookup_miss_still_compares_in_constant_time(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    A miss computes and compares a digest like a wrong secret does, and
    never succeeds.
    """

    calls = []
    original = tokens.hmac.compare_digest

    def counted(left: str, right: str) -> bool:
        """
        Record the comparison.
        """

        calls.append((len(left), len(right)))

        return original(left, right)

    monkeypatch.setattr(tokens.hmac, 'compare_digest', counted)

    pepper = tokens.derive_pepper(Fernet.generate_key())

    assert tokens.verify(pepper, None, 'x' * 43) is False
    assert tokens.verify(pepper, tokens.DUMMY_DIGEST, 'x' * 43) is False
    assert calls == [(64, 64), (64, 64)]
