"""
The randomness analysis on its own: random tokens read as strong, a
counter, short codes and repeats as weak, small samples as insufficient,
and bit tests only where the alphabet encodes whole bits.
"""

import secrets

from app.core.sequencer import analyze


def test_random_hex_tokens_are_strong_and_pass_the_bit_tests() -> None:
    report = analyze([secrets.token_hex(16) for _ in range(1000)])

    assert report.verdict == 'strong' and report.duplicates == 0 and report.alphabet == 16
    assert report.estimated_bits > 112 and len(report.positions) == 32
    assert [test.name for test in report.fips] == ['monobit', 'poker', 'runs', 'long run'] and all(test.passed for test in report.fips)


def test_a_counter_and_short_codes_are_weak() -> None:
    counter = analyze([f'{number:08d}' for number in range(100000, 101000)])
    codes = analyze([f'{secrets.randbelow(10000):04d}{number}' for number in range(1000)])

    assert counter.verdict == 'weak' and counter.estimated_bits < 64
    assert codes.verdict == 'weak'


def test_repeats_and_small_samples() -> None:
    repeated = analyze([secrets.token_hex(16) for _ in range(150)] + ['deadbeef' * 4] * 2)

    assert repeated.verdict == 'weak' and repeated.duplicates == 1
    assert analyze([secrets.token_hex(8) for _ in range(20)]).verdict == 'insufficient'
    assert analyze([]).verdict == 'insufficient'


def test_bit_tests_need_a_power_of_two_alphabet_and_enough_bits() -> None:
    decimal = analyze([str(secrets.randbelow(10 ** 30)).zfill(30) for _ in range(1000)])
    few = analyze([secrets.token_hex(4) for _ in range(200)])

    assert decimal.fips == [] and 'power-of-two' in decimal.fips_note
    assert few.fips == [] and '20,000 bits' in few.fips_note


def test_the_report_never_holds_tokens() -> None:
    tokens = [secrets.token_urlsafe(24) for _ in range(300)]
    report = analyze(tokens)

    assert not any(token in repr(report) for token in tokens[:20])
