"""
Credentials masked in note records before an agent reads them.

Notes are user-written knowledge, not captured data, but a user may paste
a token into one, and reference labels repeat object text (a request
path, a finding title). Every free-text field therefore goes through the
text redactor under the MCP policy. Ids, kinds, flags and times are kept.
"""

from typing import Any, Dict, FrozenSet

from app.core.redaction import redact_text
from app.core.redaction.structures import as_record


TEXT_FIELDS: FrozenSet[str] = frozenset({'title', 'body', 'excerpt', 'label', 'alias', 'name'})

NESTED_FIELDS: FrozenSet[str] = frozenset({'links', 'backlinks', 'notes', 'items', 'revisions', 'nodes', 'object'})


def redact_note_record(record: Any) -> Any:
    """
    A note, revision, folder or link record with its text masked.

    Args:
        record: Schema, dict or list of either.

    Returns:
        A redacted copy as plain data; the input is not changed.
    """

    data = as_record(record)

    if isinstance(data, list):
        return [redact_note_record(item) for item in data]

    if not isinstance(data, dict):
        return data

    redacted: Dict[str, Any] = {}

    for key, value in data.items():
        if key in TEXT_FIELDS and isinstance(value, str):
            redacted[key] = redact_text(value)

        elif key in NESTED_FIELDS and isinstance(value, (list, dict)):
            redacted[key] = redact_note_record(value)

        else:
            redacted[key] = value

    return redacted
