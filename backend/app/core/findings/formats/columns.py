"""
The flat finding record shared by JSON and CSV.

Export writes `COLUMNS`; import reads the same names (case-insensitive,
spaces and dashes read as underscores) and ignores the rest, so a file
exported here imports back unchanged. CSV cells that a spreadsheet would
run as a formula are written with a leading `'`, which import removes.
"""

import csv
import io
import json
import re

from typing import Any, Dict, List

from app.core.findings.normalize import normal_cwe as strict_cwe


COLUMNS = (
    'id', 'target', 'title', 'severity', 'status', 'cvss_score', 'cvss_vector', 'cwe_id', 'cve_id',
    'affected_url', 'affected_parameter', 'description', 'remediation', 'poc', 'assignee', 'confidence', 'source', 'created_at',
)

FORMULA = ('=', '+', '-', '@', '\t', '\r')


def normal_cwe(value: Any) -> str:
    """
    `CWE-79` from `79`, `cwe-79` or `CWE79` (`app.core.findings.
    normalize`); anything else unchanged, for the finding check to
    refuse with its reason.
    """

    text = str(value or '').strip()

    try:
        return strict_cwe(text) or text
    except ValueError:
        return text


def key(name: str) -> str:
    return re.sub(r'[\s-]+', '_', name.strip().lower())


def cell(value: Any) -> str:
    text = '' if value is None else str(value)

    return f"'{text}" if text[:1] in FORMULA else text


def uncell(text: str) -> str:
    return text[1:] if text[:2] in tuple(f"'{mark}" for mark in FORMULA) else text


def to_csv(records: List[Dict[str, Any]]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator='\n')
    writer.writerow(COLUMNS)

    for record in records:
        writer.writerow([cell(record.get(column)) for column in COLUMNS])

    return buffer.getvalue()


def from_csv(text: str) -> List[Dict[str, Any]]:
    """
    Rows of a CSV file with a header line, keyed by normalised column
    names; empty cells are left out.
    """

    reader = csv.DictReader(io.StringIO(text.lstrip('﻿')))

    return [{key(name): uncell(value) for name, value in row.items() if name and value not in (None, '')} for row in reader]


def to_json(records: List[Dict[str, Any]], meta: Dict[str, Any]) -> str:
    return json.dumps({**meta, 'count': len(records), 'findings': records}, ensure_ascii=False, indent=2)


def from_json(text: str) -> List[Dict[str, Any]]:
    """
    Rows of a JSON export (`{findings: [...]}`) or a plain list.

    Raises:
        ValueError: Not JSON, or neither shape.
    """

    data = json.loads(text)
    rows = data.get('findings') if isinstance(data, dict) else data

    if not isinstance(rows, list):
        raise ValueError('Expected a list of findings or an object with "findings"')

    return [{key(name): value for name, value in row.items() if value not in (None, '')} if isinstance(row, dict) else {} for row in rows]
