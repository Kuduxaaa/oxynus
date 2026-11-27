"""
Put masked values back before a request is sent.

An agent that sees redacted data can still resend or forward a captured
request: header values and bodies it copies unchanged from a redacted
result are swapped back to the stored originals just before sending. The
agent uses the credential without ever reading it, and a request is never
sent with a placeholder where a credential was.
"""

import re

from typing import List, Optional, Sequence, Tuple

from app.core.exceptions import InvalidValueError
from app.core.redaction import redact_headers
from app.core.redaction.structures import redact_encoded


Pairs = List[Tuple[str, str]]


def restore_headers(edited: Sequence[Sequence[str]], original: Sequence[Sequence[str]]) -> Pairs:
    """
    Swap redacted header values back to their originals.

    A pair is restored when it equals the redacted form of an original
    pair that was actually masked. Each original is used at most once, in
    order, so repeated headers map one to one.

    Args:
        edited: Header pairs sent by the agent.
        original: Stored header pairs.

    Returns:
        The pairs to send.
    """

    originals = [(name, value) for name, value in original]
    masked = redact_headers(originals)
    used = [False] * len(originals)
    result: Pairs = []

    for name, value in edited:
        restored = value

        for index, (masked_name, masked_value) in enumerate(masked):
            if used[index] or masked_value == originals[index][1]:
                continue

            if masked_name.lower() == name.lower() and masked_value == value:
                restored = originals[index][1]
                used[index] = True

                break

        result.append((name, restored))

    return result


def restore_body(edited: Optional[str], original: Optional[str], encoding: str, mime: Optional[str]) -> Optional[str]:
    """
    Swap a redacted body back to its original.

    Args:
        edited: Body sent by the agent.
        original: Stored body in the same encoding.
        encoding: 'utf-8' or 'base64'.
        mime: Media type, if known.

    Returns:
        The original when the agent sent its redacted form unchanged,
        otherwise the agent's body.
    """

    if edited is None or original is None:
        return edited

    if edited != original and edited == redact_encoded(original, encoding, mime):
        return original

    return edited


PLACEHOLDER = re.compile(r'•{8} \([^,()]+, [\d,]+ chars\)')


def refuse_placeholders(headers: Sequence[Sequence[str]], body: Optional[str]) -> None:
    """
    Refuse to send a request that still carries a redaction placeholder.

    Args:
        headers: Header pairs about to be sent.
        body: Body about to be sent.

    Raises:
        InvalidValueError: A header value or the body contains a
            placeholder that could not be restored.
    """

    fields = [f'headers.{name}' for name, value in headers if PLACEHOLDER.search(value)]

    if body and PLACEHOLDER.search(body):
        fields.append('body')

    if fields:
        raise InvalidValueError(
            'The request still contains masked values; copy it from the flow or held message it came from '
            '(flow_replay: pass from_flow_id) or replace the placeholders',
            details = {'fields': fields},
        )
