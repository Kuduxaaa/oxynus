"""
What an agent sees of payload items.

Payloads are stored exactly as the user gave them, because they exist to
be sent during active testing. Agents read them through the MCP redaction
policy like any other captured data:

- an item lifted from captured traffic (source `flow`) may be a session
  cookie or a token that only its context made recognisable, so its whole
  value is replaced with a placeholder;
- every other item (typed, pasted, imported, written by an agent) is
  scanned for credential formats (JWTs, cloud keys, PEM keys, ...), and
  only those spans are masked; ordinary attack strings pass unchanged.

Redaction is a view: records are copied, never changed in place.
"""

from typing import Any, Dict, List

from app.core.redaction import placeholder, redact_text
from app.core.redaction.structures import as_record


CAPTURED = 'captured'


def redact_item(item: Any) -> Dict[str, Any]:
    """
    Redact one payload item record.

    Args:
        item: `PayloadItemRead` or its JSON form.

    Returns:
        A redacted JSON copy.
    """

    record = as_record(item)
    value = record.get('value') or ''

    if (record.get('source') or {}).get('kind') == 'flow':
        record['value'] = placeholder(value, CAPTURED) if value else value

    else:
        record['value'] = redact_text(value)

    return record


def redact_items(items: List[Any]) -> List[Dict[str, Any]]:
    """
    Redact payload item records.

    Args:
        items: Item records.

    Returns:
        Redacted JSON copies.
    """

    return [redact_item(item) for item in items]
