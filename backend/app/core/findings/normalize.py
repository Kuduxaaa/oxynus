"""
Normal forms of finding fields (`docs/guides/findings.md`, "Fields"),
applied whichever way a finding arrives (by hand, by an agent, from a
scan or an import):

- a title has no leading, trailing or repeated whitespace;
- a weakness is `CWE-<number>` (`79`, `cwe-79` and `CWE79` are read as
  `CWE-79`); anything else is refused;
- a CVE is `CVE-<year>-<number>` in capitals; anything else is refused;
- the source says how the finding arrived and never changes;
- the confidence says how sure the evidence is.
"""

import re

from typing import Optional


SOURCES = ('scan', 'manual', 'agent', 'import')

CONFIDENCE = ('tentative', 'firm', 'certain')


def normal_title(title: str) -> str:
    return re.sub(r'\s+', ' ', title or '').strip()


def normal_cwe(value: Optional[str]) -> Optional[str]:
    """
    `CWE-<number>`, or None for an empty value.

    Raises:
        ValueError: Not a CWE id.
    """

    text = (value or '').strip()

    if not text:
        return None

    match = re.fullmatch(r'(?i)(?:cwe[-_ ]?)?(\d{1,5})', text)

    if not match:
        raise ValueError(f'"{text}" is not a CWE id (CWE-79, for example)')

    return f'CWE-{int(match.group(1))}'


def normal_cve(value: Optional[str]) -> Optional[str]:
    """
    `CVE-<year>-<number>` in capitals, or None for an empty value.

    Raises:
        ValueError: Not a CVE id.
    """

    text = (value or '').strip()

    if not text:
        return None

    match = re.fullmatch(r'(?i)cve-(\d{4})-(\d{4,7})', text)

    if not match:
        raise ValueError(f'"{text}" is not a CVE id (CVE-2024-12345, for example)')

    return f'CVE-{match.group(1)}-{match.group(2)}'
