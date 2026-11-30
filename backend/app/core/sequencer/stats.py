"""
Randomness analysis of token samples (`docs/guides/sequencer.md`).

Given tokens an application issued (session ids, CSRF tokens, reset
codes), estimate how much of each is unpredictable:

- per position, the Shannon entropy of the characters seen there, capped
  by what the sample size can show (`log2(samples)`) and by the alphabet
  seen there; the sum is the estimated effective bits of a token;
- duplicates, which no good generator produces in a small sample;
- when the alphabet is a power of two (hex, base32, base64 and the like),
  the FIPS 140-2 statistical tests on the bits the characters encode.

Statistics can show that tokens are weak; they can never prove that
they are unpredictable (a counter fed through a hash passes every test
here). The report says so, and the verdict is never stronger than the
sample supports.
"""

import math

from collections import Counter
from dataclasses import dataclass, field
from typing import Dict, List, Optional


MIN_SAMPLES = 100

FIPS_BITS = 20_000

MAX_SAMPLES = 20_000

MAX_TOKEN = 1024

STRONG_BITS = 112

REASONABLE_BITS = 64

LIMITATIONS = (
    'Statistics can show weakness, never prove unpredictability: a counter or timestamp passed through a hash looks random to every test here.',
    'Entropy per position cannot exceed log2 of the sample size, so small samples understate strong tokens and cannot rule out weak ones.',
    'Positions are analysed independently; correlations between positions or between consecutive tokens are not detected.',
    'Bit tests run only when the alphabet is a power of two, on the bits its characters encode.',
)


@dataclass(frozen=True)
class PositionStat:
    """
    What one character position shows.
    """

    position: int
    distinct: int
    entropy:  float
    bits:     float


@dataclass(frozen=True)
class FipsTest:
    """
    One FIPS 140-2 test on the first 20,000 bits.
    """

    name:   str
    passed: bool
    value:  float
    bounds: str


@dataclass
class SequencerReport:
    """
    The analysis of a sample.
    """

    samples:         int
    distinct:        int
    duplicates:      int
    min_length:      int
    max_length:      int
    alphabet:        int
    estimated_bits:  float
    bit_limit:       float
    verdict:         str
    summary:         str
    positions:       List[PositionStat] = field(default_factory=list)
    fips:            List[FipsTest] = field(default_factory=list)
    fips_note:       Optional[str] = None
    limitations:     List[str] = field(default_factory=lambda: list(LIMITATIONS))


def shannon(counts: Counter, total: int) -> float:
    """
    Shannon entropy in bits of observed counts.
    """

    return -sum((count / total) * math.log2(count / total) for count in counts.values() if count)


def to_bits(tokens: List[str], alphabet: List[str]) -> Optional[str]:
    """
    The bits the characters encode, when the alphabet is a power of two;
    None otherwise.
    """

    size = len(alphabet)

    if size < 2 or size & (size - 1):
        return None

    width = size.bit_length() - 1
    index = {char: number for number, char in enumerate(alphabet)}

    return ''.join(format(index[char], f'0{width}b') for token in tokens for char in token)


def fips_tests(bits: str) -> List[FipsTest]:
    """
    FIPS 140-2 monobit, poker, runs and long run tests on 20,000 bits.
    """

    sample = bits[:FIPS_BITS]
    ones = sample.count('1')

    nibbles = Counter(int(sample[index:index + 4], 2) for index in range(0, FIPS_BITS, 4))
    poker = (16 / 5000) * sum(count * count for count in nibbles.values()) - 5000

    runs: Dict[str, Counter] = {'0': Counter(), '1': Counter()}
    longest = 0
    current = 1

    for index in range(1, len(sample) + 1):
        if index < len(sample) and sample[index] == sample[index - 1]:
            current += 1
            continue

        runs[sample[index - 1]][min(current, 6)] += 1
        longest = max(longest, current)
        current = 1

    run_bounds = {1: (2315, 2685), 2: (1114, 1386), 3: (527, 723), 4: (240, 384), 5: (103, 209), 6: (103, 209)}
    runs_passed = all(low <= runs[bit][length] <= high for bit in '01' for length, (low, high) in run_bounds.items())
    worst = max(abs(runs[bit][length] - (low + high) / 2) / ((high - low) / 2) for bit in '01' for length, (low, high) in run_bounds.items())

    return [
        FipsTest('monobit', 9725 < ones < 10275, float(ones), 'ones between 9,725 and 10,275'),
        FipsTest('poker', 2.16 < poker < 46.17, round(poker, 2), 'X between 2.16 and 46.17'),
        FipsTest('runs', runs_passed, round(worst, 2), 'every run length within its interval (value: worst distance, 1 = at an edge)'),
        FipsTest('long run', longest < 26, float(longest), 'no run of 26 or more equal bits'),
    ]


def verdict_of(samples: int, duplicates: int, bits: float, fips: List[FipsTest]) -> tuple:
    """
    The verdict and its one-line summary.
    """

    if samples < MIN_SAMPLES:
        return 'insufficient', f'{samples} tokens are too few to judge; collect at least {MIN_SAMPLES}, ideally thousands.'

    if duplicates:
        return 'weak', f'{duplicates} tokens repeat in a sample of {samples}: a sound generator practically never repeats.'

    if any(not test.passed for test in fips):
        return 'weak', 'The bits the tokens encode fail FIPS 140-2 tests: their distribution is not random.'

    if bits < REASONABLE_BITS:
        return 'weak', f'About {bits:.0f} bits of a token vary: guessing or enumerating them is feasible.'

    if bits >= STRONG_BITS:
        return 'strong', f'About {bits:.0f} bits vary across positions and no test found a weakness; this does not prove the tokens are unpredictable.'

    return 'reasonable', f'About {bits:.0f} bits vary and no test found a weakness; a larger sample may show more (or fewer) bits.'


def analyze(tokens: List[str]) -> SequencerReport:
    """
    Analyse a sample of tokens.

    Args:
        tokens: Tokens as issued; empty ones are ignored, each is cut at
            1,024 characters, at most 20,000 are read.

    Returns:
        The report; it never contains the tokens.
    """

    sample = [token[:MAX_TOKEN] for token in tokens[:MAX_SAMPLES] if token]
    total = len(sample)

    if not total:
        return SequencerReport(0, 0, 0, 0, 0, 0, 0.0, 0.0, 'insufficient', 'No tokens to analyse.')

    distinct = len(set(sample))
    lengths = [len(token) for token in sample]
    alphabet = sorted({char for token in sample for char in token})
    cap = math.log2(total) if total > 1 else 0.0

    positions: List[PositionStat] = []

    for position in range(max(lengths)):
        column = Counter(token[position] for token in sample if len(token) > position)
        seen = sum(column.values())
        entropy = shannon(column, seen)
        positions.append(PositionStat(position, len(column), round(entropy, 3), round(min(entropy, cap, math.log2(len(column)) if len(column) > 1 else 0.0), 3)))

    estimated = round(sum(item.bits for item in positions), 1)
    fips: List[FipsTest] = []
    note: Optional[str] = None
    same_length = len(set(lengths)) == 1
    bits = to_bits(sample, alphabet) if same_length else None

    if bits is None:
        note = 'Bit tests need tokens of one length whose alphabet has a power-of-two size (hex, base32, base64).'

    elif len(bits) < FIPS_BITS:
        note = f'Bit tests need 20,000 bits; this sample encodes {len(bits):,}.'

    else:
        fips = fips_tests(bits)

    verdict, summary = verdict_of(total, total - distinct, estimated, fips)

    return SequencerReport(
        samples        = total,
        distinct       = distinct,
        duplicates     = total - distinct,
        min_length     = min(lengths),
        max_length     = max(lengths),
        alphabet       = len(alphabet),
        estimated_bits = estimated,
        bit_limit      = round(cap * len(positions), 1),
        verdict        = verdict,
        summary        = summary,
        positions      = positions,
        fips           = fips,
        fips_note      = note,
    )
