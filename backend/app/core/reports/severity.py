"""
Severity order, counts and the Markdown tables built from them.
"""

from typing import Dict, List, Optional

from app.core.reports.document import FindingData


SEVERITIES = ('critical', 'high', 'medium', 'low', 'info')

SEVERITY_NAMES = {
    'critical': 'Critical',
    'high':     'High',
    'medium':   'Medium',
    'low':      'Low',
    'info':     'Informational',
}

RETEST_STATES = {
    'resolved':       'Fixed',
    'accepted':       'Risk accepted',
    'wont_fix':       'Risk accepted',
    'false_positive': 'Not an issue',
    'duplicate':      'Duplicate',
}


def rank(severity: str) -> int:
    """
    Sort key of a severity, most severe first.
    """

    return SEVERITIES.index(severity) if severity in SEVERITIES else len(SEVERITIES)


def counts(findings: List[FindingData]) -> Dict[str, int]:
    """
    Findings per severity, every severity present.
    """

    found = {severity: 0 for severity in SEVERITIES}

    for finding in findings:
        if finding.exists and finding.severity in found:
            found[finding.severity] += 1

    return found


def cell(value: Optional[str]) -> str:
    """
    A Markdown table cell: one line, pipes escaped, `-` for nothing.
    """

    if value is None or str(value).strip() == '':
        return '-'

    return ' '.join(str(value).split()).replace('|', '\\|')


def number(index: int) -> str:
    """
    The reference of the n-th finding (1-based), `F-01`.
    """

    return f'F-{index:02d}'


def severity_name(severity: str) -> str:
    """
    The display name of a severity value.
    """

    return SEVERITY_NAMES.get(severity, severity)


def counts_table(findings: List[FindingData]) -> str:
    """
    Severity / count table, with the total.
    """

    tally = counts(findings)
    rows = ['| Severity | Count |', '|---|---:|']
    rows += [f'| {SEVERITY_NAMES[severity]} | {tally[severity]} |' for severity in SEVERITIES]
    rows.append(f'| **Total** | **{sum(tally.values())}** |')

    return '\n'.join(rows)


def findings_table(findings: List[FindingData]) -> str:
    """
    One row per finding: reference, title, severity, CVSS, status and
    affected asset.
    """

    if not findings:
        return '_No findings are included in this report._'

    rows = ['| Ref | Finding | Severity | CVSS | Status | Asset |', '|---|---|---|---|---|---|']

    for index, finding in enumerate(findings, start=1):
        if not finding.exists:
            rows.append(f'| {number(index)} | (removed finding) | - | - | - | - |')

            continue

        status = finding.status.replace('_', ' ')
        asset = finding.affected_url or finding.target

        rows.append(
            f'| {number(index)} | {cell(finding.title)} | {severity_name(finding.severity)} '
            f'| {cell(finding.cvss_score)} | {cell(status)} | {cell(asset)} |'
        )

    return '\n'.join(rows)


def retest_table(findings: List[FindingData]) -> str:
    """
    One row per finding with its retest state, read from its status.
    """

    if not findings:
        return '_No findings to retest._'

    rows = ['| Ref | Finding | Severity | Retest result |', '|---|---|---|---|']

    for index, finding in enumerate(findings, start=1):
        state = RETEST_STATES.get(finding.status, 'Open') if finding.exists else '-'
        title = cell(finding.title) if finding.exists else '(removed finding)'
        severity = severity_name(finding.severity) if finding.exists else '-'

        rows.append(f'| {number(index)} | {title} | {severity} | {state} |')

    return '\n'.join(rows)
