"""
The HAR document around the entries, written piece by piece.

`head` and `tail` frame the `entries` array so an export can be streamed
entry by entry and never holds the whole history in memory; `har_document`
builds the same structure in one piece for small, bounded exports.
"""

import json

from typing import Any, Dict, List


def creator(version: str) -> Dict[str, str]:
    """
    The `log.creator` object.
    """

    return {'name': 'Phantom', 'version': version}


def encode(value: Any) -> str:
    """
    Compact JSON text.
    """

    return json.dumps(value, ensure_ascii=False, separators=(',', ':'))


def head(version: str, phantom: Dict[str, Any]) -> str:
    """
    Everything before the first entry.

    Args:
        version: Phantom version for `log.creator`.
        phantom: The log's `_phantom` field (export options).

    Returns:
        JSON text opening `log.entries`.
    """

    meta = encode({'version': '1.2', 'creator': creator(version), '_phantom': phantom})

    return '{"log":' + meta[:-1] + ',"entries":['


def entry_text(value: Dict[str, Any], first: bool) -> str:
    """
    One entry, preceded by a comma unless it is the first.
    """

    return ('' if first else ',') + encode(value)


def tail() -> str:
    """
    Everything after the last entry.
    """

    return ']}}'


def har_document(version: str, phantom: Dict[str, Any], entries: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    A whole HAR document.

    Args:
        version: Phantom version for `log.creator`.
        phantom: The log's `_phantom` field.
        entries: HAR entries.

    Returns:
        {log: {version, creator, _phantom, entries}}.
    """

    return {'log': {'version': '1.2', 'creator': creator(version), '_phantom': phantom, 'entries': entries}}
