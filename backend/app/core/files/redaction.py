"""
Credentials masked in file records before an agent reads them.

Files are untrusted research data: a saved response, a configuration
dump or pasted notes can carry tokens. Text content, names, revision
messages, and attachment notes and labels go through the text redactor
under the MCP policy; ids, sizes, checksums, flags and times are kept.
"""

from typing import Any, Dict, FrozenSet

from app.core.redaction import redact_text
from app.core.redaction.structures import as_record


TEXT_FIELDS: FrozenSet[str] = frozenset({'text', 'name', 'origin', 'message', 'title', 'note', 'file_name', 'object_label'})

NESTED_FIELDS: FrozenSet[str] = frozenset({'items', 'file', 'revisions', 'largest', 'folders', 'attachments', 'attachment'})


def redact_file_record(record: Any) -> Any:
    """
    A file, text read, revision or listing with its text masked.

    Args:
        record: Schema, dict or list of either.

    Returns:
        A redacted copy as plain data; the input is not changed.
    """

    data = as_record(record)

    if isinstance(data, list):
        return [redact_file_record(item) for item in data]

    if not isinstance(data, dict):
        return data

    redacted: Dict[str, Any] = {}

    for key, value in data.items():
        if key in TEXT_FIELDS and isinstance(value, str):
            redacted[key] = redact_text(value)

        elif key in NESTED_FIELDS and isinstance(value, (list, dict)):
            redacted[key] = redact_file_record(value)

        else:
            redacted[key] = value

    return redacted
