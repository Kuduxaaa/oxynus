"""
Scan findings keep what the signature says about itself: `info.confidence`
becomes the finding's confidence (an unknown value is ignored) and
`info.limitations` travels in the evidence, so a scanner result is never
shown as more certain than its signature claims.
"""

from app.core.signatures.compiler import compile_signature
from app.engines.signature import SignatureEngine


SIGNATURE = """
id: timing-probe
name: Timing probe
severity: medium
info:
  confidence: tentative
  limitations: Response timing is noisy on shared hosts; confirm by hand.
requests:
  - method: GET
    path: ["{{BaseURL}}/"]
    matchers:
      - type: status
        status: [200]
"""


def test_confidence_and_limitations_reach_the_finding() -> None:
    compiled = compile_signature(SIGNATURE)

    assert compiled.is_valid, compiled.errors

    report = SignatureEngine._finding({'pk': 3, 'definition': compiled.definition}, {'results': [{'url': 'http://127.0.0.1/?a=1', 'method': 'GET', 'status_code': 200}]})

    assert report.confidence == 'tentative'
    assert report.evidence['limitations'] == 'Response timing is noisy on shared hosts; confirm by hand.'
    assert report.affected_url == 'http://127.0.0.1/'
