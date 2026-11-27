"""
Turn imported content into payload values.

Pure functions: bytes are decoded (with encoding detection), then parsed
as text with a separator, as CSV, or as JSON. Values are returned exactly
as they appear in the source; trimming, empty removal and deduplication
are separate, explicit steps (`app.core.payloads.transform`).
"""

import codecs
import csv
import io
import json

from dataclasses import dataclass
from typing import Any, List, Literal, Optional, Tuple, Union

from app.core.exceptions import InvalidValueError
from app.core.payloads.limits import MAX_IMPORT_BYTES, MAX_ITEM_LENGTH
from app.core.payloads.separators import split


ImportFormat = Literal['txt', 'csv', 'json']

BOMS: Tuple[Tuple[bytes, str, str], ...] = (
    (codecs.BOM_UTF8,     'utf-8-sig', 'utf-8 (BOM)'),
    (codecs.BOM_UTF16_LE, 'utf-16',    'utf-16-le (BOM)'),
    (codecs.BOM_UTF16_BE, 'utf-16',    'utf-16-be (BOM)'),
)


@dataclass(frozen=True)
class CsvOptions:
    """
    How CSV rows become values.

    Attributes:
        column: Zero-based column index or header name; the first column
            when omitted.
        header: The first row names the columns and is not imported.
    """

    column: Union[int, str, None] = None
    header: bool = False


def check_size(data: bytes) -> None:
    """
    Refuse content over the import limit.

    Args:
        data: Content bytes.

    Raises:
        InvalidValueError: The content is too large.
    """

    if len(data) > MAX_IMPORT_BYTES:
        raise InvalidValueError(
            f'The import is larger than {MAX_IMPORT_BYTES:,} bytes',
            details = {'limit': MAX_IMPORT_BYTES, 'bytes': len(data)},
        )


def decode(data: bytes, encoding: str = 'auto') -> Tuple[str, str]:
    """
    Decode imported bytes.

    With `auto`, a byte order mark selects UTF-8 or UTF-16; otherwise
    strict UTF-8 is tried, and content that is not valid UTF-8 is read as
    Latin-1, which maps every byte to one character and so never loses a
    byte.

    Args:
        data: Content bytes.
        encoding: A Python codec name, or `auto`.

    Returns:
        (text, label of the encoding used).

    Raises:
        InvalidValueError: The codec is unknown or the bytes do not decode.
    """

    if encoding == 'auto':
        for bom, codec, label in BOMS:
            if data.startswith(bom):
                return data.decode(codec), label

        try:
            return data.decode('utf-8'), 'utf-8'

        except UnicodeDecodeError:
            return data.decode('latin-1'), 'latin-1'

    try:
        name = codecs.lookup(encoding).name

    except LookupError:
        raise InvalidValueError(f'Unknown encoding "{encoding}"', details={'field': 'encoding'})

    try:
        return data.decode(name), name

    except UnicodeDecodeError as error:
        raise InvalidValueError(
            f'The content is not valid {name} (byte {error.start})',
            details = {'field': 'encoding', 'offset': error.start},
        )


def parse_csv(text: str, delimiter: str, options: CsvOptions) -> List[str]:
    """
    One value per CSV row, taken from one column.

    Args:
        text: Decoded content.
        delimiter: Field delimiter (one character).
        options: Column choice and header handling.

    Returns:
        Values in row order; a row without the column gives an empty value.

    Raises:
        InvalidValueError: The CSV is malformed or the column is unknown.
    """

    if len(delimiter) != 1:
        raise InvalidValueError('A CSV delimiter must be one character', details={'field': 'delimiter'})

    try:
        rows = list(csv.reader(io.StringIO(text, newline=''), delimiter=delimiter))

    except csv.Error as error:
        raise InvalidValueError(f'The CSV is malformed: {error}')

    index = options.column if isinstance(options.column, int) else 0

    if options.header and rows:
        names = rows.pop(0)

        if isinstance(options.column, str):
            if options.column not in names:
                raise InvalidValueError(f'The CSV has no column "{options.column}"', details={'columns': names})

            index = names.index(options.column)

    elif isinstance(options.column, str):
        raise InvalidValueError('A column name needs a header row', details={'field': 'csv_column'})

    if index < 0:
        raise InvalidValueError('The CSV column index cannot be negative', details={'field': 'csv_column'})

    return [row[index] if index < len(row) else '' for row in rows]


def json_value(entry: Any, position: int) -> str:
    """
    The payload text of one JSON array entry.

    Args:
        entry: A string, number, boolean, null, or an object with `value`.
        position: Index of the entry, for error messages.

    Returns:
        The value; numbers and booleans as JSON text, null as empty.

    Raises:
        InvalidValueError: The entry cannot be a payload.
    """

    if isinstance(entry, str):
        return entry

    if entry is None:
        return ''

    if isinstance(entry, (bool, int, float)):
        return json.dumps(entry)

    if isinstance(entry, dict) and isinstance(entry.get('value'), str):
        return entry['value']

    raise InvalidValueError(
        f'JSON entry {position} is not a string or an object with a "value" string',
        details = {'index': position},
    )


def parse_json(text: str) -> List[str]:
    """
    Values of a JSON array, or of the `items` of a Phantom export.

    Args:
        text: Decoded content.

    Returns:
        Values in array order.

    Raises:
        InvalidValueError: The JSON is malformed or has another shape.
    """

    try:
        document = json.loads(text)

    except ValueError as error:
        raise InvalidValueError(f'The JSON is malformed: {error}')

    if isinstance(document, dict) and isinstance(document.get('items'), list):
        document = document['items']

    if not isinstance(document, list):
        raise InvalidValueError('JSON imports must be an array, or an object with an "items" array')

    return [json_value(entry, position) for position, entry in enumerate(document)]


def parse(
    text:        str,
    format:      ImportFormat,
    separator:   str,
    csv_options: Optional[CsvOptions] = None,
) -> List[str]:
    """
    Parse decoded content into values.

    Args:
        text: Decoded content.
        format: `txt`, `csv` or `json`.
        separator: Item separator (txt) or field delimiter (csv).
        csv_options: CSV options.

    Returns:
        Values in source order, untransformed.
    """

    if format == 'json':
        return parse_json(text)

    if format == 'csv':
        return parse_csv(text, separator, csv_options or CsvOptions())

    return split(text, separator)


def overlong(values: List[str]) -> List[int]:
    """
    Indexes of values over the item length limit.

    Args:
        values: Parsed values.

    Returns:
        Indexes in order.
    """

    return [index for index, value in enumerate(values) if len(value) > MAX_ITEM_LENGTH]
