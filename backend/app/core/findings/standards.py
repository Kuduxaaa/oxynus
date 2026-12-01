"""
Standards a finding relates to, from its CWE (`docs/guides/findings.md`,
Standards).

The OWASP Top 10:2021 categories are mapped from the CWE lists OWASP
publishes for each category. The PCI DSS v4.0 reference is requirement
6.2.4 (bespoke and custom software is protected against common attacks),
with the attack type it names that matches the OWASP category. These are
cross-references for readers and reviewers: a mapping says which
category a weakness belongs to, never that anything is compliant or
certified.
"""

import re

from dataclasses import dataclass
from typing import Dict, FrozenSet, List, Optional


CWE = re.compile(r'^(?:CWE-)?(\d{1,5})$', re.IGNORECASE)


@dataclass(frozen=True)
class Standard:
    """
    One reference: the framework, the item and its title.
    """

    framework: str
    id:        str
    title:     str
    url:       str


@dataclass(frozen=True)
class Category:
    id:    str
    title: str
    slug:  str
    pci:   Optional[str]
    cwes:  FrozenSet[int]


def _cwes(numbers: str) -> FrozenSet[int]:
    return frozenset(int(item) for item in numbers.split())


OWASP_2021: List[Category] = [
    Category('A01:2021', 'Broken Access Control', 'A01_2021-Broken_Access_Control', 'Attacks on access control mechanisms',
             _cwes('22 23 35 59 200 201 219 264 275 276 284 285 352 359 377 402 425 441 497 538 540 548 552 566 601 639 651 668 706 862 863 913 922 1275')),
    Category('A02:2021', 'Cryptographic Failures', 'A02_2021-Cryptographic_Failures', 'Attacks on cryptography usage',
             _cwes('261 296 310 319 321 322 323 324 325 326 327 328 329 330 331 335 336 337 338 340 347 523 720 757 759 760 780 818 916')),
    Category('A03:2021', 'Injection', 'A03_2021-Injection', 'Injection attacks',
             _cwes('20 74 75 77 78 79 80 83 87 88 89 90 91 93 94 95 96 97 98 99 100 113 116 138 184 470 471 564 610 643 644 652 917')),
    Category('A04:2021', 'Insecure Design', 'A04_2021-Insecure_Design', 'Attacks on business logic',
             _cwes('73 183 209 213 235 256 257 266 269 280 311 312 313 316 419 430 434 444 451 472 501 522 525 539 579 598 602 642 646 650 653 656 657 799 807 840 841 927 1021 1173')),
    Category('A05:2021', 'Security Misconfiguration', 'A05_2021-Security_Misconfiguration', None,
             _cwes('2 11 13 15 16 260 315 520 526 537 541 547 611 614 756 776 942 1004 1032 1174')),
    Category('A06:2021', 'Vulnerable and Outdated Components', 'A06_2021-Vulnerable_and_Outdated_Components', None,
             _cwes('937 1035 1104')),
    Category('A07:2021', 'Identification and Authentication Failures', 'A07_2021-Identification_and_Authentication_Failures', 'Attacks on access control mechanisms',
             _cwes('255 259 287 288 290 294 295 297 300 302 304 306 307 346 384 521 613 620 640 798 940 1216')),
    Category('A08:2021', 'Software and Data Integrity Failures', 'A08_2021-Software_and_Data_Integrity_Failures', 'Attacks on data and data structures',
             _cwes('345 353 426 494 502 565 784 829 830 915')),
    Category('A09:2021', 'Security Logging and Monitoring Failures', 'A09_2021-Security_Logging_and_Monitoring_Failures', None,
             _cwes('117 223 532 778')),
    Category('A10:2021', 'Server-Side Request Forgery', 'A10_2021-Server-Side_Request_Forgery_%28SSRF%29', 'Injection attacks',
             _cwes('918')),
]

BY_CWE: Dict[int, Category] = {cwe: category for category in OWASP_2021 for cwe in category.cwes}


def cwe_number(cwe_id: Optional[str]) -> Optional[int]:
    """
    The number of a `CWE-79` or `79` identifier.
    """

    match = CWE.match((cwe_id or '').strip())

    return int(match.group(1)) if match else None


def standards_of(cwe_id: Optional[str]) -> List[Standard]:
    """
    The OWASP Top 10:2021 category of a CWE and the PCI DSS v4.0 6.2.4
    attack type it relates to; nothing for an unmapped or missing CWE.
    """

    number = cwe_number(cwe_id)
    category = BY_CWE.get(number) if number is not None else None

    if category is None:
        return []

    found = [Standard('OWASP Top 10:2021', category.id, category.title, f'https://owasp.org/Top10/{category.slug}/')]

    if category.pci:
        found.append(Standard('PCI DSS v4.0', '6.2.4', f'Related: {category.pci}', 'https://www.pcisecuritystandards.org/document_library/'))

    return found
