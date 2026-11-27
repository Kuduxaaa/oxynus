"""
Read a HAR file into its list of raw entries.

Only the document is checked here: size, JSON, the `log.entries` array
and the entry limit. A document that fails any of them is refused as a
whole; single entries are validated one by one later
(`app.core.har.entry_parse`) and skipped with a reason.
"""

import json

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from app.core.exceptions import InvalidValueError
from app.core.har.limits import MAX_HAR_BYTES, MAX_IMPORT_ENTRIES


@dataclass
class HarDocument:
    """
    A HAR file whose structure is valid.

    Attributes:
        entries: Raw entries, not validated yet.
        bytes: Size of the file.
        creator: `log.creator` {name, version}, when present.
        phantom: The log's `_phantom` field of a Phantom export, else empty.
    """

    entries: List[Any]
    bytes:   int
    creator: Optional[Dict[str, str]] = None
    phantom: Dict[str, Any] = field(default_factory=dict)


def refuse_constant(name: str) -> None:
    """
    Refuse NaN and Infinity, which are not JSON.
    """

    raise ValueError(f'{name} is not valid JSON')


def check_size(size: int) -> None:
    """
    Refuse a file over the import limit.

    Raises:
        InvalidValueError: The file is too large.
    """

    if size > MAX_HAR_BYTES:
        raise InvalidValueError(
            f'The HAR file is larger than {MAX_HAR_BYTES:,} bytes; export fewer entries and import them in parts',
            details = {'limit': MAX_HAR_BYTES, 'bytes': size},
        )


def short_creator(value: Any) -> Optional[Dict[str, str]]:
    """
    `log.creator` reduced to short name and version strings.
    """

    if not isinstance(value, dict):
        return None

    return {key: str(value.get(key) or '')[:100] for key in ('name', 'version')}


def load_document(data: bytes) -> HarDocument:
    """
    Parse a HAR file and check its structure.

    Args:
        data: File bytes (UTF-8, or UTF-16/32 with or without a BOM).

    Returns:
        HarDocument with the raw entries.

    Raises:
        InvalidValueError: The file is too large, is not JSON, has no
            `log.entries` array, or has more entries than allowed.
    """

    check_size(len(data))

    try:
        document = json.loads(data, parse_constant=refuse_constant)

    except (ValueError, RecursionError) as error:
        raise InvalidValueError('The file is not valid JSON', details={'reason': 'invalid_json'}) from error

    log = document.get('log') if isinstance(document, dict) else None
    entries = log.get('entries') if isinstance(log, dict) else None

    if not isinstance(entries, list):
        raise InvalidValueError('The file is not a HAR document: "log.entries" must be an array', details={'reason': 'not_har'})

    if len(entries) > MAX_IMPORT_ENTRIES:
        raise InvalidValueError(
            f'The HAR file has {len(entries):,} entries; at most {MAX_IMPORT_ENTRIES:,} can be imported at once',
            details = {'limit': MAX_IMPORT_ENTRIES, 'entries': len(entries)},
        )

    phantom = log.get('_phantom')

    return HarDocument(
        entries = entries,
        bytes   = len(data),
        creator = short_creator(log.get('creator')),
        phantom = phantom if isinstance(phantom, dict) else {},
    )
