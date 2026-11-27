"""
Automatic position suggestions ("Auto" in the editor).

Given a clean request, `suggest` finds the values a researcher usually
attacks: query parameter values, form field values of an
`application/x-www-form-urlencoded` body, scalar values of a JSON body
(strings without their quotes, numbers, booleans and null) and cookie
values. Spans are character offsets into the clean text; an empty value
gives an empty span, which is a pure insertion point.
"""

import json
import re

from dataclasses import dataclass
from typing import List, Optional, Tuple

from app.core.intruder.limits import MAX_POSITIONS


JSON_TOKEN = re.compile(r'"(?:[^"\\]|\\.)*"|-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?|true|false|null|[{}\[\]:,]|\s+')


@dataclass(frozen=True)
class Suggestion:
    """
    One suggested position.

    Attributes:
        kind: `query`, `form`, `json` or `cookie`.
        key: Parameter, field or cookie name.
        start: First character of the value in the clean text.
        end: Character after the value.
    """

    kind:  str
    key:   str
    start: int
    end:   int


def pairs(text: str, offset: int, separator: str, kind: str) -> List[Suggestion]:
    """
    Values of `key=value` pairs.

    Args:
        text: The pairs, e.g. a query string.
        offset: Character offset of `text` in the request.
        separator: Pair separator (`&` or `;`).
        kind: Suggestion kind.

    Returns:
        One suggestion per pair that has an `=`.
    """

    found: List[Suggestion] = []
    cursor = 0

    for part in text.split(separator):
        name, equals, _value = part.partition('=')

        if equals and name.strip():
            start = offset + cursor + len(name) + 1
            found.append(Suggestion(kind, name.strip(), start, offset + cursor + len(part)))

        cursor += len(part) + len(separator)

    return found


def json_values(body: str, offset: int) -> List[Suggestion]:
    """
    Scalar values of a JSON document.

    Args:
        body: JSON text that `json.loads` accepts.
        offset: Character offset of the body in the request.

    Returns:
        Suggestions named after the closest key.
    """

    found: List[Suggestion] = []
    index = 0
    key = ''

    while index < len(body):
        match = JSON_TOKEN.match(body, index)

        if match is None:
            return []

        token = match.group(0)
        index = match.end()

        if token[0] == '"':
            rest = body[index:].lstrip()

            if rest.startswith(':'):
                key = json.loads(token)

                continue

            found.append(Suggestion('json', key, offset + match.start() + 1, offset + match.end() - 1))

        elif token in ('true', 'false', 'null') or token[0] == '-' or token[0].isdigit():
            found.append(Suggestion('json', key, offset + match.start(), offset + match.end()))

    return found


def head_and_body(text: str) -> Tuple[List[Tuple[int, str]], Optional[int]]:
    """
    Lines of the request head with their offsets, and where the body starts.

    Args:
        text: Clean request.

    Returns:
        ([(offset, line)], body offset or None).
    """

    lines: List[Tuple[int, str]] = []
    cursor = 0

    while cursor <= len(text):
        end = text.find('\n', cursor)
        line_end = len(text) if end < 0 else end
        line = text[cursor:line_end].rstrip('\r')

        if not line and lines:
            return lines, None if end < 0 else end + 1

        lines.append((cursor, line))

        if end < 0:
            return lines, None

        cursor = end + 1

    return lines, None


def suggest(text: str) -> List[Suggestion]:
    """
    Suggest positions in a clean request.

    Args:
        text: Request without markers.

    Returns:
        Suggestions in text order, at most MAX_POSITIONS.
    """

    lines, body_at = head_and_body(text)

    if not lines:
        return []

    found: List[Suggestion] = []
    offset, request_line = lines[0]
    target = request_line.split(' ')[1] if request_line.count(' ') >= 1 else ''
    question = target.find('?')

    if question >= 0:
        query_at = offset + request_line.find(target) + question + 1
        query = target[question + 1:].split('#', 1)[0]
        found.extend(pairs(query, query_at, '&', 'query'))

    content_type = ''

    for line_at, line in lines[1:]:
        name, _colon, value = line.partition(':')
        lowered = name.strip().lower()

        if lowered == 'content-type':
            content_type = value.strip().lower()

        if lowered == 'cookie':
            value_at = line_at + len(name) + 1
            found.extend(pairs(value, value_at, ';', 'cookie'))

    if body_at is not None and body_at < len(text):
        found.extend(body_suggestions(text[body_at:], body_at, content_type))

    found.sort(key=lambda item: item.start)

    return found[:MAX_POSITIONS]


def body_suggestions(body: str, offset: int, content_type: str) -> List[Suggestion]:
    """
    Suggestions in a request body.

    Args:
        body: Body text.
        offset: Character offset of the body.
        content_type: Lower-cased Content-Type value.

    Returns:
        JSON values, form values, or nothing for other bodies.
    """

    stripped = body.strip()

    if 'json' in content_type or (not content_type and stripped[:1] in ('{', '[')):
        try:
            json.loads(body)

        except ValueError:
            return []

        return json_values(body, offset)

    if 'x-www-form-urlencoded' in content_type or (not content_type and '=' in stripped and not any(c.isspace() for c in stripped)):
        trailing = body.rstrip('\r\n')

        return pairs(trailing, offset, '&', 'form')

    return []
