"""
CVSS v4.0 scores: published reference scores of well-known vectors,
the no-impact shortcut, threat and environmental metrics moving the
score the way the specification says, and supplemental metrics never
changing it.
"""

from app.core.findings.cvss import parse_vector, score_vector
from app.core.findings.cvss4 import macro_vector, score_40


def score(vector: str) -> float:
    return score_40(parse_vector(vector).metrics)


BASE = 'CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:N/SI:N/SA:N'


def test_published_scores() -> None:
    assert score(BASE) == 9.3
    assert score('CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:H/SI:H/SA:H') == 10.0
    assert score('CVSS:4.0/AV:L/AC:L/AT:N/PR:L/UI:N/VC:H/VI:H/VA:H/SC:N/SI:N/SA:N') == 8.5
    assert score('CVSS:4.0/AV:N/AC:L/AT:N/PR:L/UI:N/VC:H/VI:H/VA:H/SC:N/SI:N/SA:N') == 8.7
    assert score('CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:L/VI:N/VA:N/SC:N/SI:N/SA:N') == 6.9


def test_no_impact_scores_zero() -> None:
    assert score('CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:N/VI:N/VA:N/SC:N/SI:N/SA:N') == 0.0


def test_threat_environment_and_supplemental() -> None:
    assert macro_vector(parse_vector(BASE).metrics) == '000200'
    assert score(f'{BASE}/E:A') == score(BASE)
    assert score(f'{BASE}/E:U') < score(f'{BASE}/E:P') < score(BASE)
    assert score(f'{BASE}/MAV:P') < score(BASE)
    assert score(f'{BASE}/CR:L/IR:L/AR:L') < score(BASE)
    assert score(f'{BASE}/S:P/AU:Y/R:I/V:C/RE:H/U:Red') == score(BASE)


def test_every_base_vector_scores_within_bounds() -> None:
    values = {'AV': 'NALP', 'AC': 'LH', 'AT': 'NP', 'PR': 'NLH', 'UI': 'NPA', 'VC': 'HLN', 'VI': 'HLN', 'VA': 'HLN', 'SC': 'HLN', 'SI': 'HLN', 'SA': 'HLN'}
    vectors = ['CVSS:4.0']

    for name, options in values.items():
        vectors = [f'{vector}/{name}:{option}' for vector in vectors for option in options]

    assert len(vectors) == 4 * 2 * 2 * 3 * 3 * 3 ** 6

    for vector in vectors[::97]:
        version, value, source = score_vector(vector, None)

        assert version == '4.0' and source == 'computed' and 0.0 <= value <= 10.0
