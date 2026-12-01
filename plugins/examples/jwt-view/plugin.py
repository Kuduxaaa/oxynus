"""
JWT view: finds JSON Web Tokens in a body and shows each one's header
and claims as indented JSON, with `exp`, `iat` and `nbf` as UTC times.
The signature is shown as its length only; nothing is verified.

When Phantom masked credentials in the body (the export policy), tokens
are masked too and the view says so instead of showing nothing.
"""

import base64
import json
import re

from datetime import datetime, timezone

import phantom_plugin as sdk


TOKEN = re.compile(r'eyJ[A-Za-z0-9_-]{4,}\.eyJ[A-Za-z0-9_-]{4,}\.[A-Za-z0-9_-]*')
TIMES = ('exp', 'iat', 'nbf')
MASK = '••••••••'


def part(segment: str) -> dict:
    """
    One base64url JSON segment.
    """

    padded = segment + '=' * (-len(segment) % 4)

    return json.loads(base64.urlsafe_b64decode(padded))


def when(value) -> str:
    """
    A NumericDate as a UTC time.
    """

    try:
        return datetime.fromtimestamp(float(value), timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')

    except (TypeError, ValueError, OverflowError, OSError):
        return 'not a time'


def describe(token: str, number: int) -> str:
    """
    One token, decoded.
    """

    header, claims, signature = token.split('.')

    try:
        head, body = part(header), part(claims)

    except (ValueError, json.JSONDecodeError):
        return f'Token {number}: not decodable'

    lines = [f'Token {number}', '', 'Header', json.dumps(head, indent=2, ensure_ascii=False), '', 'Claims', json.dumps(body, indent=2, ensure_ascii=False)]
    times = [f'  {name}: {when(body[name])}' for name in TIMES if name in body]

    if times:
        lines += ['', 'Times'] + times

    lines += ['', f'Signature: {len(signature)} characters, not verified']

    return '\n'.join(lines)


def show_tokens(request: sdk.RenderRequest) -> sdk.RenderResult:
    """
    Every distinct token in the body.
    """

    tokens = list(dict.fromkeys(TOKEN.findall(request['body'])))

    if not tokens:
        hidden = request['masked'] and MASK in request['body']
        note = ' Phantom masked credentials in this body; reveal them to decode tokens.' if hidden else ''

        return {'text': f'No JSON Web Token in this body.{note}'}

    return {'text': '\n\n'.join(describe(token, index) for index, token in enumerate(tokens, 1))}
