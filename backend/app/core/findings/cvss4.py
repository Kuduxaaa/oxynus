"""
CVSS v4.0 scores (`docs/guides/findings.md`, "Severity scoring").

A port of the scoring in FIRST's reference calculator (Copyright FIRST,
Red Hat, and contributors, BSD-2-Clause): the vector's macro vector
(EQ1 to EQ6) gives the score of its highest-severity vector
(`cvss4_table.LOOKUP`); the score is lowered by the mean, over the EQs
that have a lower macro vector, of the available score difference times
how far the vector sits from the macro vector's highest-severity
vectors. Threat (`E`) and environmental metrics take part when given;
unset ones count as the worst case, as the specification says.
Supplemental metrics never change the score.
"""

import math

from typing import Dict, List, Optional

from app.core.findings.cvss4_table import LOOKUP


MAX_COMPOSED: Dict[str, Dict[int, object]] = {
    'eq1': {0: ['AV:N/PR:N/UI:N/'], 1: ['AV:A/PR:N/UI:N/', 'AV:N/PR:L/UI:N/', 'AV:N/PR:N/UI:P/'], 2: ['AV:P/PR:N/UI:N/', 'AV:A/PR:L/UI:P/']},
    'eq2': {0: ['AC:L/AT:N/'], 1: ['AC:H/AT:N/', 'AC:L/AT:P/']},
    'eq3': {
        0: {'0': ['VC:H/VI:H/VA:H/CR:H/IR:H/AR:H/'], '1': ['VC:H/VI:H/VA:L/CR:M/IR:M/AR:H/', 'VC:H/VI:H/VA:H/CR:M/IR:M/AR:M/']},
        1: {
            '0': ['VC:L/VI:H/VA:H/CR:H/IR:H/AR:H/', 'VC:H/VI:L/VA:H/CR:H/IR:H/AR:H/'],
            '1': ['VC:L/VI:H/VA:L/CR:H/IR:M/AR:H/', 'VC:L/VI:H/VA:H/CR:H/IR:M/AR:M/', 'VC:H/VI:L/VA:H/CR:M/IR:H/AR:M/', 'VC:H/VI:L/VA:L/CR:M/IR:H/AR:H/', 'VC:L/VI:L/VA:H/CR:H/IR:H/AR:M/'],
        },
        2: {'1': ['VC:L/VI:L/VA:L/CR:H/IR:H/AR:H/']},
    },
    'eq4': {0: ['SC:H/SI:S/SA:S/'], 1: ['SC:H/SI:H/SA:H/'], 2: ['SC:L/SI:L/SA:L/']},
    'eq5': {0: ['E:A/'], 1: ['E:P/'], 2: ['E:U/']},
}

MAX_SEVERITY = {
    'eq1': {0: 1, 1: 4, 2: 5},
    'eq2': {0: 1, 1: 2},
    'eq3eq6': {0: {0: 7, 1: 6}, 1: {0: 8, 1: 8}, 2: {1: 10}},
    'eq4': {0: 6, 1: 5, 2: 4},
}

LEVELS: Dict[str, Dict[str, float]] = {
    'AV': {'N': 0.0, 'A': 0.1, 'L': 0.2, 'P': 0.3},
    'PR': {'N': 0.0, 'L': 0.1, 'H': 0.2},
    'UI': {'N': 0.0, 'P': 0.1, 'A': 0.2},
    'AC': {'L': 0.0, 'H': 0.1},
    'AT': {'N': 0.0, 'P': 0.1},
    'VC': {'H': 0.0, 'L': 0.1, 'N': 0.2},
    'VI': {'H': 0.0, 'L': 0.1, 'N': 0.2},
    'VA': {'H': 0.0, 'L': 0.1, 'N': 0.2},
    'SC': {'H': 0.1, 'L': 0.2, 'N': 0.3},
    'SI': {'S': 0.0, 'H': 0.1, 'L': 0.2, 'N': 0.3},
    'SA': {'S': 0.0, 'H': 0.1, 'L': 0.2, 'N': 0.3},
    'CR': {'H': 0.0, 'M': 0.1, 'L': 0.2},
    'IR': {'H': 0.0, 'M': 0.1, 'L': 0.2},
    'AR': {'H': 0.0, 'M': 0.1, 'L': 0.2},
}

DISTANCE_METRICS = ('AV', 'PR', 'UI', 'AC', 'AT', 'VC', 'VI', 'VA', 'SC', 'SI', 'SA', 'CR', 'IR', 'AR')


def effective(metrics: Dict[str, str], name: str) -> str:
    """
    The value a metric takes in scoring: unset threat and requirement
    metrics count as the worst case; a modified (environmental) metric
    replaces its base metric when set.
    """

    selected = metrics.get(name, 'X')

    if name == 'E' and selected == 'X':
        return 'A'

    if name in ('CR', 'IR', 'AR') and selected == 'X':
        return 'H'

    modified = metrics.get(f'M{name}', 'X')

    if modified != 'X':
        return modified

    return selected


def macro_vector(metrics: Dict[str, str]) -> str:
    """
    The six EQ levels of a vector, as a string like `001100`.
    """

    def m(name: str) -> str:
        return effective(metrics, name)

    if m('AV') == 'N' and m('PR') == 'N' and m('UI') == 'N':
        eq1 = 0
    elif (m('AV') == 'N' or m('PR') == 'N' or m('UI') == 'N') and m('AV') != 'P':
        eq1 = 1
    else:
        eq1 = 2

    eq2 = 0 if m('AC') == 'L' and m('AT') == 'N' else 1

    if m('VC') == 'H' and m('VI') == 'H':
        eq3 = 0
    elif m('VC') == 'H' or m('VI') == 'H' or m('VA') == 'H':
        eq3 = 1
    else:
        eq3 = 2

    if m('MSI') == 'S' or m('MSA') == 'S':
        eq4 = 0
    elif m('SC') == 'H' or m('SI') == 'H' or m('SA') == 'H':
        eq4 = 1
    else:
        eq4 = 2

    eq5 = {'A': 0, 'P': 1, 'U': 2}[m('E')]

    eq6 = 0 if (m('CR') == 'H' and m('VC') == 'H') or (m('IR') == 'H' and m('VI') == 'H') or (m('AR') == 'H' and m('VA') == 'H') else 1

    return f'{eq1}{eq2}{eq3}{eq4}{eq5}{eq6}'


def value_in(vector: str, name: str) -> str:
    """
    One metric's value in a composed `NAME:V/NAME:V/` string.
    """

    for part in vector.strip('/').split('/'):
        key, _, value = part.partition(':')

        if key == name:
            return value

    raise KeyError(name)


def score_40(metrics: Dict[str, str]) -> float:
    """
    The CVSS v4.0 score of parsed metrics (base, and threat or
    environmental ones when present), rounded to one decimal.
    """

    if all(effective(metrics, name) == 'N' for name in ('VC', 'VI', 'VA', 'SC', 'SI', 'SA')):
        return 0.0

    macro = macro_vector(metrics)
    eq1, eq2, eq3, eq4, eq5, eq6 = (int(digit) for digit in macro)
    value = LOOKUP[macro]

    def lookup(levels: List[int]) -> Optional[float]:
        return LOOKUP.get(''.join(str(level) for level in levels))

    lower_eq1 = lookup([eq1 + 1, eq2, eq3, eq4, eq5, eq6])
    lower_eq2 = lookup([eq1, eq2 + 1, eq3, eq4, eq5, eq6])

    if eq3 == 0 and eq6 == 0:
        left = lookup([eq1, eq2, eq3, eq4, eq5, eq6 + 1])
        right = lookup([eq1, eq2, eq3 + 1, eq4, eq5, eq6])
        lower_eq3eq6 = left if left is not None and (right is None or left > right) else right
    elif eq3 == 1 and eq6 == 0:
        lower_eq3eq6 = lookup([eq1, eq2, eq3, eq4, eq5, eq6 + 1])
    elif eq6 == 1 and eq3 in (0, 1):
        lower_eq3eq6 = lookup([eq1, eq2, eq3 + 1, eq4, eq5, eq6])
    else:
        lower_eq3eq6 = lookup([eq1, eq2, eq3 + 1, eq4, eq5, eq6 + 1])

    lower_eq4 = lookup([eq1, eq2, eq3, eq4 + 1, eq5, eq6])
    lower_eq5 = lookup([eq1, eq2, eq3, eq4, eq5 + 1, eq6])

    maxes = [
        f'{a}{b}{c}{d}{e}'
        for a in MAX_COMPOSED['eq1'][eq1]
        for b in MAX_COMPOSED['eq2'][eq2]
        for c in MAX_COMPOSED['eq3'][eq3][str(eq6)]
        for d in MAX_COMPOSED['eq4'][eq4]
        for e in MAX_COMPOSED['eq5'][eq5]
    ]

    distances: Dict[str, float] = {}

    for candidate in maxes:
        distances = {name: LEVELS[name][effective(metrics, name)] - LEVELS[name][value_in(candidate, name)] for name in DISTANCE_METRICS}

        if all(distance >= 0 for distance in distances.values()):
            break

    current = {
        'eq1':    distances['AV'] + distances['PR'] + distances['UI'],
        'eq2':    distances['AC'] + distances['AT'],
        'eq3eq6': distances['VC'] + distances['VI'] + distances['VA'] + distances['CR'] + distances['IR'] + distances['AR'],
        'eq4':    distances['SC'] + distances['SI'] + distances['SA'],
    }
    step = 0.1
    depth = {
        'eq1':    MAX_SEVERITY['eq1'][eq1] * step,
        'eq2':    MAX_SEVERITY['eq2'][eq2] * step,
        'eq3eq6': MAX_SEVERITY['eq3eq6'][eq3][eq6] * step,
        'eq4':    MAX_SEVERITY['eq4'][eq4] * step,
    }
    lowers = {'eq1': lower_eq1, 'eq2': lower_eq2, 'eq3eq6': lower_eq3eq6, 'eq4': lower_eq4}
    total = 0.0
    existing = 0

    for name, lower in lowers.items():
        if lower is not None:
            existing += 1
            total += (value - lower) * (current[name] / depth[name])

    if lower_eq5 is not None:
        existing += 1

    mean = total / existing if existing else 0.0
    score = min(10.0, max(0.0, value - mean))

    return round_half_up(score)


def round_half_up(value: float) -> float:
    """
    One decimal, as the reference's `Math.round(value * 10) / 10`.
    """

    return math.floor(value * 10 + 0.5) / 10
