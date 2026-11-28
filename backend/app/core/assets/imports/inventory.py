"""
Owned inventory as CSV or JSON.

CSV: a header row, then one asset per row. `type` and `value` are
required; `method`, `name`, `location`, `kind` and `title` refine the
value (`app.core.assets.values`); every other column is a custom field.

JSON: a list of objects, or `{"assets": [...]}`, with the same fields
and an optional `custom_fields` object.

Rows that cannot be read are reported by number (the first data row is
1) and skipped; the rest still import.
"""

import csv
import io
import json

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from app.core.assets.drafts import AssetDraft
from app.core.assets.limits import MAX_CUSTOM_FIELDS, MAX_CUSTOM_KEY_CHARS, MAX_CUSTOM_VALUE_CHARS, MAX_IMPORT_ERRORS, MAX_IMPORT_ROWS
from app.core.assets.types import AssetType
from app.core.assets.values import parse_value


KNOWN = ('type', 'value', 'method', 'name', 'location', 'kind', 'title', 'custom_fields')


@dataclass
class ImportRow:
    """
    One readable row.

    Attributes:
        number: Row number (1 for the first data row).
        draft: The asset it describes.
        custom_fields: Custom fields to set on it.
    """

    number:        int
    draft:         AssetDraft
    custom_fields: Dict[str, str] = field(default_factory=dict)


@dataclass
class ParsedImport:
    """
    What an import file holds.

    Attributes:
        rows: Readable rows, in order.
        errors: `{row, message}` for rows that were skipped (bounded).
        total: Data rows in the file.
        error_count: Every skipped row, beyond the reported ones too.
    """

    rows:        List[ImportRow] = field(default_factory=list)
    errors:      List[Dict[str, Any]] = field(default_factory=list)
    total:       int = 0
    error_count: int = 0

    def fail(self, number: int, message: str) -> None:
        """
        Record a skipped row.
        """

        self.error_count += 1

        if len(self.errors) < MAX_IMPORT_ERRORS:
            self.errors.append({'row': number, 'message': message[:200]})


def custom_fields(values: Dict[str, Any]) -> Dict[str, str]:
    """
    Bounded custom fields: text values, empty ones dropped.

    Raises:
        ValueError: Too many fields.
    """

    fields = {str(key).strip()[:MAX_CUSTOM_KEY_CHARS]: str(value)[:MAX_CUSTOM_VALUE_CHARS] for key, value in values.items() if str(key).strip() and value not in (None, '')}

    if len(fields) > MAX_CUSTOM_FIELDS:
        raise ValueError(f'At most {MAX_CUSTOM_FIELDS} custom fields per asset')

    return fields


def read_row(parsed: ParsedImport, number: int, record: Dict[str, Any]) -> None:
    """
    Parse one record into a row or an error.
    """

    try:
        kind = AssetType(str(record.get('type') or '').strip().lower())

    except ValueError:
        parsed.fail(number, f'Unknown type "{str(record.get("type") or "")[:40]}"')

        return

    extra = {name: record.get(name) for name in ('method', 'name', 'location', 'kind', 'title') if record.get(name)}

    try:
        draft = parse_value(kind, str(record.get('value') or ''), extra)
        given = record.get('custom_fields') if isinstance(record.get('custom_fields'), dict) else {}
        others = {key: value for key, value in record.items() if key not in KNOWN}
        parsed.rows.append(ImportRow(number, draft, custom_fields({**others, **given})))

    except ValueError as error:
        parsed.fail(number, str(error))


def parse_csv(content: str) -> ParsedImport:
    """
    Rows of a CSV inventory.

    Raises:
        ValueError: No header, no `type` / `value` columns, or too many
            rows.
    """

    reader = csv.DictReader(io.StringIO(content))
    header = [name.strip().lower() for name in reader.fieldnames or []]

    if 'type' not in header or 'value' not in header:
        raise ValueError('The CSV needs a header row with "type" and "value" columns')

    reader.fieldnames = header
    parsed = ParsedImport()

    for number, record in enumerate(reader, start=1):
        if number > MAX_IMPORT_ROWS:
            raise ValueError(f'At most {MAX_IMPORT_ROWS} rows per import')

        parsed.total = number
        read_row(parsed, number, {key: value for key, value in record.items() if key is not None})

    return parsed


def parse_json(content: str) -> ParsedImport:
    """
    Rows of a JSON inventory.

    Raises:
        ValueError: Not JSON, not a list of objects, or too many rows.
    """

    try:
        data = json.loads(content)

    except json.JSONDecodeError as error:
        raise ValueError(f'Not valid JSON: {error.msg} (line {error.lineno})') from error

    records: Optional[Any] = data.get('assets') if isinstance(data, dict) else data

    if not isinstance(records, list):
        raise ValueError('Expected a list of assets or {"assets": [...]}')

    if len(records) > MAX_IMPORT_ROWS:
        raise ValueError(f'At most {MAX_IMPORT_ROWS} rows per import')

    parsed = ParsedImport(total=len(records))

    for number, record in enumerate(records, start=1):
        if not isinstance(record, dict):
            parsed.fail(number, 'Each asset must be an object')

            continue

        read_row(parsed, number, record)

    return parsed
