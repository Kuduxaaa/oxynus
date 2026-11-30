"""
CVSS vectors of findings (`docs/guides/findings.md`, "Severity scoring").

- v3.1: the base score is computed from the vector with the
  specification's weights, formulas and integer round-up.
- v4.0: the vector is parsed and validated; its score is not computed
  here (that needs the specification's macro-vector table) and is
  recorded as provided by whoever set it.

The interface mirrors this module (`frontend/src/utils/cvss.ts`).
"""

import math

from dataclasses import dataclass
from typing import Dict, List, Optional


V31_METRICS: Dict[str, List[str]] = {
    'AV': ['N', 'A', 'L', 'P'],
    'AC': ['L', 'H'],
    'PR': ['N', 'L', 'H'],
    'UI': ['N', 'R'],
    'S':  ['U', 'C'],
    'C':  ['H', 'L', 'N'],
    'I':  ['H', 'L', 'N'],
    'A':  ['H', 'L', 'N'],
}

V40_METRICS: Dict[str, List[str]] = {
    'AV': ['N', 'A', 'L', 'P'],
    'AC': ['L', 'H'],
    'AT': ['N', 'P'],
    'PR': ['N', 'L', 'H'],
    'UI': ['N', 'P', 'A'],
    'VC': ['H', 'L', 'N'],
    'VI': ['H', 'L', 'N'],
    'VA': ['H', 'L', 'N'],
    'SC': ['H', 'L', 'N'],
    'SI': ['H', 'L', 'N'],
    'SA': ['H', 'L', 'N'],
}

AV = {'N': 0.85, 'A': 0.62, 'L': 0.55, 'P': 0.2}
AC = {'L': 0.77, 'H': 0.44}
UI = {'N': 0.85, 'R': 0.62}
CIA = {'H': 0.56, 'L': 0.22, 'N': 0.0}


class VectorError(ValueError):
    """
    A vector that is not a complete, valid CVSS base vector.
    """


@dataclass(frozen=True)
class Vector:
    version: str
    metrics: Dict[str, str]


def parse_vector(text: str) -> Vector:
    """
    Parse `CVSS:3.1/...` or `CVSS:4.0/...`; every base metric once.

    Raises:
        VectorError: Why the vector is not valid.
    """

    parts = text.strip().split('/')
    prefix = parts.pop(0) if parts else ''
    version = {'CVSS:3.1': '3.1', 'CVSS:4.0': '4.0'}.get(prefix)

    if version is None:
        raise VectorError('A vector starts with CVSS:3.1/ or CVSS:4.0/')

    allowed = V31_METRICS if version == '3.1' else V40_METRICS
    metrics: Dict[str, str] = {}

    for part in parts:
        key, _, value = part.partition(':')

        if key not in allowed or ':' in value:
            raise VectorError(f'{part} is not a CVSS {version} base metric')

        if key in metrics:
            raise VectorError(f'{key} appears twice')

        if value not in allowed[key]:
            raise VectorError(f'{key}:{value} is not a valid value')

        metrics[key] = value

    missing = [key for key in allowed if key not in metrics]

    if missing:
        raise VectorError(f'Missing {", ".join(missing)}')

    return Vector(version, metrics)


def round_up(value: float) -> float:
    """
    CVSS v3.1 round-up, on integers so floating point never adds a tenth.
    """

    scaled = round(value * 100000)

    return scaled / 100000 if scaled % 10000 == 0 else (math.floor(scaled / 10000) + 1) / 10


def base_score_31(metrics: Dict[str, str]) -> float:
    """
    The CVSS v3.1 base score.
    """

    changed = metrics['S'] == 'C'
    pr = {'N': 0.85, 'L': 0.68 if changed else 0.62, 'H': 0.5 if changed else 0.27}[metrics['PR']]
    iss = 1 - (1 - CIA[metrics['C']]) * (1 - CIA[metrics['I']]) * (1 - CIA[metrics['A']])
    impact = 7.52 * (iss - 0.029) - 3.25 * (iss - 0.02) ** 15 if changed else 6.42 * iss
    exploitability = 8.22 * AV[metrics['AV']] * AC[metrics['AC']] * pr * UI[metrics['UI']]

    if impact <= 0:
        return 0.0

    return round_up(min(1.08 * (impact + exploitability) if changed else impact + exploitability, 10))


def severity_of(score: float) -> str:
    """
    The qualitative rating of a score, as finding severities name it.
    """

    if score == 0:
        return 'info'

    if score < 4:
        return 'low'

    if score < 7:
        return 'medium'

    if score < 9:
        return 'high'

    return 'critical'


def score_vector(text: str, provided: Optional[float]) -> tuple:
    """
    (version, score, source) for a vector: v3.1 is computed (a provided
    score that disagrees is refused), v4.0 needs a provided score.

    Raises:
        VectorError: Invalid vector, missing or contradicting score.
    """

    vector = parse_vector(text)

    if vector.version == '3.1':
        computed = base_score_31(vector.metrics)

        if provided is not None and abs(provided - computed) > 1e-9:
            raise VectorError(f'This v3.1 vector scores {computed}, not {provided}')

        return '3.1', computed, 'computed'

    if provided is None:
        raise VectorError('Give the score of a v4.0 vector: it is recorded as provided')

    if not 0 <= provided <= 10:
        raise VectorError('A CVSS score is between 0 and 10')

    return '4.0', round(provided, 1), 'provided'
