"""
The bug bounty template: one or a few findings written for a program's
triage team.

Triagers read dozens of reports a day. The template puts what they need
first (what, where, how bad), then exact reproduction steps, then impact
argued concretely, then a fix. Each finding section shows the finding's
severity, asset, description, steps (PoC), remediation, evidence
requests and CWE / CVE references live; its body adds the impact and
notes only the researcher can write.
"""

from app.core.reports.kinds import ReportTemplate, ReportView, SectionKind
from app.core.reports.spec import SectionSpec, TemplateSpec


SUMMARY = """\
State the vulnerability, where it is and what an attacker gains, in two or three sentences a triager can read at a glance.

For example: the `redirect` parameter of the login page is written into the page without encoding, so a link sent to a signed-in user runs script in their session and can read their account details.
"""

SEVERITY = """\
Severity follows the program's rating guidance. Where a CVSS score is given, the vector is in the finding below; the rating reflects the impact demonstrated, not the worst case imaginable.
"""

IMPACT = """\
Describe what a real attacker could do, step by step, without overstating it:

- **Who** can be attacked (any user, signed-in users, administrators) and whether user interaction is needed.
- **What** is exposed or changed: which data, which actions, on whose behalf.
- **Preconditions**: authentication, a specific configuration, timing.

Impact demonstrated in this report is limited to the researcher's own test accounts.
"""

REMEDIATION = """\
Recommend the fix at its root (validation, encoding, an authorization check on the server) rather than a filter for the exact payload used. Mention any defence in depth that would have limited the impact.
"""

REFERENCES = """\
- [OWASP Top 10](https://owasp.org/www-project-top-ten/)
- [OWASP Web Security Testing Guide](https://owasp.org/www-project-web-security-testing-guide/)
- [MITRE CWE](https://cwe.mitre.org/)
"""

FINDING = """\
#### Impact

What this specific issue lets an attacker do, demonstrated on test accounts only.

#### Notes for the triager

Test accounts used, timing, rate limits, or anything else that makes reproduction quicker.
"""


BUG_BOUNTY = TemplateSpec(
    name          = ReportTemplate.BUG_BOUNTY,
    title         = 'Vulnerability report',
    description   = 'A report for a bug bounty program: summary, severity, asset, steps to reproduce, impact, remediation and references.',
    audience      = ReportView.TECHNICAL,
    finding_body  = FINDING,
    required_meta = ('program', 'version'),
    sections      = (
        SectionSpec(SectionKind.SUMMARY, 'Summary', SUMMARY, required=True),
        SectionSpec(SectionKind.FINDINGS, 'Severity', SEVERITY, required=True),
        SectionSpec(SectionKind.IMPACT, 'Impact', IMPACT, required=True),
        SectionSpec(SectionKind.REMEDIATION, 'Remediation', REMEDIATION),
        SectionSpec(SectionKind.APPENDIX, 'References', REFERENCES),
    ),
)
