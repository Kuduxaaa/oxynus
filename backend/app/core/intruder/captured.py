"""
Masking payloads lifted from captured traffic.

A payload taken from a collection item that was selected in a captured
message may be a session cookie or token recognisable only in its
original context. When results leave the workstation redacted (MCP
policy, export policy), such a payload is masked whole, and so is every
place it was substituted into: the URL, the request headers and body,
an error message, and a response that echoes it.
"""

import re

from typing import Any, Dict, Iterable, List, Optional

from app.core.redaction import placeholder


KIND = 'captured'


def captured_values(payloads: Iterable[Dict[str, Any]]) -> List[str]:
    """
    Values of the captured payloads of a result, longest first.

    Args:
        payloads: `[{position, value, captured}]`.

    Returns:
        Non-empty captured values.
    """

    found = {payload['value'] for payload in payloads if payload.get('captured') and payload.get('value')}

    return sorted(found, key=len, reverse=True)


def mask_captured(text: Optional[str], values: List[str]) -> Optional[str]:
    """
    Replace every occurrence of captured values in a text.

    Args:
        text: Text, or None.
        values: Captured values, longest first, so a longer value wins
            over a value it contains; one pass, so a placeholder is never
            masked again.

    Returns:
        The text with each occurrence replaced by its placeholder.
    """

    if not text or not values:
        return text

    pattern = re.compile('|'.join(re.escape(value) for value in values))

    return pattern.sub(lambda match: placeholder(match.group(0), KIND), text)
