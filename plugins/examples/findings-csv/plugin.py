"""
Findings CSV: one row per finding of a report, in report order.

Cells that a spreadsheet would read as a formula (starting with =, +, -,
@, tab or carriage return) are prefixed with an apostrophe, since
finding text can come from captured, attacker-controlled content.
"""

import csv
import io

import phantom_plugin as sdk


COLUMNS = ('id', 'title', 'severity', 'status', 'cvss_score', 'cwe_id', 'cve_id', 'target', 'affected_url', 'affected_parameter')
FORMULA = ('=', '+', '-', '@', '\t', '\r')


def cell(value) -> str:
    """
    A CSV cell that cannot run as a spreadsheet formula.
    """

    text = '' if value is None else str(value)

    return f"'{text}" if text.startswith(FORMULA) else text


def export_csv(request: sdk.ReportRequest) -> sdk.ReportResult:
    """
    The report's included findings as CSV.
    """

    output = io.StringIO()
    writer = csv.writer(output, lineterminator='\n')
    writer.writerow(COLUMNS)

    for section in request['report'].get('sections', []):
        finding = section.get('finding')

        if not section.get('included', True) or not finding or not finding.get('exists', True):
            continue

        writer.writerow([cell(finding.get(column)) for column in COLUMNS])

    return {'content': output.getvalue()}
