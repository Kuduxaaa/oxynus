"""
What an agent sees of Repeater tabs and sends, and how masked values in
a draft it edits are put back.

A raw request is redacted piece by piece: each head line (request line
and headers) as text, the body by its Content-Type. Restoring is the
exact inverse: a head line equal to the masked form of a stored line
that was actually masked gets the stored line back (each stored line at
most once, in order), and a body equal to the masked stored body gets
the stored body back. Line endings are compared without the trailing
CR and kept as the agent wrote them.

With the `reveal` policy everything is returned as stored.
"""

from typing import Any, Dict, List, Optional, Tuple

from app.core.exceptions import InvalidValueError
from app.core.redaction import redact_body, redact_text, redact_url
from app.mcp.disclosure import Disclosure
from app.mcp.restore import PLACEHOLDER


def split_raw(raw: str) -> Tuple[str, str, str]:
    """
    A raw request as (head, separator, body).
    """

    crlf = raw.find('\r\n\r\n')
    lf = raw.find('\n\n')

    if crlf >= 0 and (lf < 0 or crlf < lf):
        return raw[:crlf], '\r\n\r\n', raw[crlf + 4:]

    if lf >= 0:
        return raw[:lf], '\n\n', raw[lf + 2:]

    return raw, '', ''


def content_type(head: str) -> Optional[str]:
    """
    The Content-Type a request head declares, if any.
    """

    for line in head.split('\n')[1:]:
        name, separator, value = line.partition(':')

        if separator and name.strip().lower() == 'content-type':
            return value.strip()

    return None


def redact_line(line: str) -> str:
    """
    One head line redacted, its trailing CR kept.
    """

    stripped = line.rstrip('\r')

    return redact_text(stripped) + line[len(stripped):]


def redact_raw(raw: str) -> str:
    """
    A raw request with its credentials masked.
    """

    head, separator, body = split_raw(raw)
    lines = [redact_line(line) for line in head.split('\n')]

    return '\n'.join(lines) + separator + (redact_body(body, content_type(head)) if body else '')


def restore_raw(edited: str, original: str) -> str:
    """
    Swap masked values an agent copied back to the stored originals.

    Args:
        edited: Raw request from the agent.
        original: Stored raw request it was copied from.

    Returns:
        The request to store.
    """

    if edited == original:
        return edited

    edited_head, separator, edited_body = split_raw(edited)
    original_head, _, original_body = split_raw(original)

    originals = [line.rstrip('\r') for line in original_head.split('\n')]
    masked = [redact_text(line) for line in originals]
    used = [False] * len(originals)
    lines: List[str] = []

    for line in edited_head.split('\n'):
        bare = line.rstrip('\r')
        restored = bare

        for index, value in enumerate(masked):
            if used[index] or value == originals[index]:
                continue

            if value == bare:
                restored = originals[index]
                used[index] = True

                break

        lines.append(restored + line[len(bare):])

    body = edited_body

    if original_body and edited_body != original_body and edited_body == redact_body(original_body, content_type(original_head)):
        body = original_body

    return '\n'.join(lines) + separator + body


def refuse_masked_raw(raw: Optional[str]) -> None:
    """
    Refuse a draft that still carries a redaction placeholder.

    Raises:
        InvalidValueError: A placeholder could not be restored.
    """

    if raw and PLACEHOLDER.search(raw):
        raise InvalidValueError(
            'The request still contains masked values; edit the tab draft as returned by repeater_tab_get '
            '(masked values are restored) or open the tab from the flow (flow_id), or replace the placeholders',
            details = {'field': 'raw'},
        )


def send_record(record: Dict[str, Any], reveal: bool) -> Dict[str, Any]:
    """
    A serialised send (summary or with its request) for an agent.
    """

    if reveal:
        return record

    record['url'] = redact_url(record['url'])

    for field in ('error', 'note'):
        if record.get(field):
            record[field] = redact_text(record[field])

    if record.get('raw'):
        record['raw'] = redact_raw(record['raw'])

    return record


def tab_result(tab: Any, disclosure: Disclosure) -> Dict[str, Any]:
    """
    A tab (summary or with its draft) for an agent.
    """

    record = tab.model_dump(mode='json')

    if disclosure.reveal:
        return {**record, **disclosure.marker}

    record['request_line'] = redact_text(record['request_line'])

    for field in ('name', 'note'):
        if record.get(field):
            record[field] = redact_text(record[field])

    if record.get('raw'):
        record['raw'] = redact_raw(record['raw'])

    if record.get('last_send'):
        record['last_send'] = send_record(record['last_send'], False)

    return {**record, **disclosure.marker}
