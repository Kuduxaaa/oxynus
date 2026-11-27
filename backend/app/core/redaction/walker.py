"""
Redact structured data: decoded JSON bodies, finding evidence, scan
configuration and progress.

Header maps and [name, value] pair lists stored under a key ending in
`headers` are masked like headers. Values under a sensitive key are
masked whatever their type, nested values included. Every other string is
scanned like text.
"""

from typing import Any

from app.core.redaction.patterns import is_sensitive_key
from app.core.redaction.text import placeholder, redact_header, redact_headers, redact_text


def is_header_pairs(value: Any) -> bool:
    """
    Whether a value is a non-empty list of [name, value] string pairs.

    Args:
        value: Any decoded value.

    Returns:
        True for header pair lists.
    """

    return isinstance(value, list) and bool(value) and all(
        isinstance(pair, (list, tuple)) and len(pair) == 2 and all(isinstance(part, str) for part in pair)
        for pair in value
    )


def redact_headers_value(value: Any) -> Any:
    """
    Redact a value stored under a `headers` key, if it looks like headers.

    Args:
        value: Header map, header pair list, or anything else.

    Returns:
        The masked headers, or None when the value is not headers.
    """

    if isinstance(value, dict) and value and all(isinstance(item, str) for item in value.values()):
        return {name: redact_header(str(name), item) for name, item in value.items()}

    if is_header_pairs(value):
        return [list(pair) for pair in redact_headers(value)]

    return None


def redact_data(value: Any, sensitive: bool = False, key: str = '') -> Any:
    """
    Redact decoded JSON-compatible data.

    Args:
        value: Decoded value.
        sensitive: The value sits under a sensitive key.
        key: Key the value is stored under.

    Returns:
        A new, redacted value; the input is not modified.
    """

    if not sensitive and key.lower().endswith('headers'):
        headers = redact_headers_value(value)

        if headers is not None:
            return headers

    if isinstance(value, dict):
        return {
            name: redact_data(item, sensitive or is_sensitive_key(str(name)), str(name))
            for name, item in value.items()
        }

    if isinstance(value, list):
        return [redact_data(item, sensitive, key) for item in value]

    if isinstance(value, str):
        return placeholder(value, 'field') if sensitive and value else redact_text(value)

    if sensitive and isinstance(value, (int, float)) and not isinstance(value, bool):
        return placeholder(str(value), 'field')

    return value
