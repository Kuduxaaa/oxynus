"""
CVSS: v3.1 base scores of known vectors (the specification's examples
and common cases), round-up, ratings, vector validation, and v4.0
vectors validated but scored only as provided.
"""

import pytest

from app.core.findings.cvss import VectorError, base_score_31, parse_vector, round_up, score_vector, severity_of


@pytest.mark.parametrize('vector, expected', [
    ('CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H', 9.8),
    ('CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:H/A:H', 10.0),
    ('CVSS:3.1/AV:N/AC:L/PR:N/UI:R/S:C/C:L/I:L/A:N', 6.1),
    ('CVSS:3.1/AV:L/AC:L/PR:L/UI:N/S:U/C:H/I:H/A:H', 7.8),
    ('CVSS:3.1/AV:N/AC:H/PR:N/UI:N/S:U/C:H/I:N/A:N', 5.9),
    ('CVSS:3.1/AV:P/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N', 4.6),
    ('CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:L/I:N/A:N', 4.3),
    ('CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:N/A:N', 0.0),
])
def test_v31_base_scores(vector: str, expected: float) -> None:
    assert base_score_31(parse_vector(vector).metrics) == expected


def test_round_up_and_ratings() -> None:
    assert (round_up(4.0), round_up(4.02), round_up(4.000001)) == (4.0, 4.1, 4.0)
    assert [severity_of(value) for value in (0, 0.1, 4, 7, 9)] == ['info', 'low', 'medium', 'high', 'critical']


def test_vectors_are_validated() -> None:
    for bad in ('AV:N', 'CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H', 'CVSS:3.1/AV:X/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H'):
        with pytest.raises(VectorError):
            parse_vector(bad)


def test_v31_is_computed_and_v40_is_provided() -> None:
    assert score_vector('CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H', None) == ('3.1', 9.8, 'computed')
    assert score_vector('CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:N/SI:N/SA:N', 9.3) == ('4.0', 9.3, 'provided')

    with pytest.raises(VectorError, match='scores 9.8'):
        score_vector('CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H', 5.0)

    with pytest.raises(VectorError, match='Give the score'):
        score_vector('CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:N/SI:N/SA:N', None)
