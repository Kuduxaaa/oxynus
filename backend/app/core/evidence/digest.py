"""
The SHA-256 of a captured exchange, as it is when linked as evidence:
method, URL, status, both header lists and both bodies, each part
length-prefixed so no two different exchanges share an encoding.
Comparing the stored digest with a fresh one tells whether the stored
request still holds exactly what was linked.
"""

import hashlib
import json

from typing import Any, Iterable, Optional


def part(digest: Any, data: bytes) -> None:
    digest.update(len(data).to_bytes(8, 'big'))
    digest.update(data)


def headers_bytes(headers: Optional[Iterable[Any]]) -> bytes:
    return json.dumps([list(pair) for pair in headers or []], ensure_ascii=False, separators=(',', ':')).encode('utf-8')


def exchange_sha256(method: str, url: str, status: Optional[int], request_headers: Any, request_body: Optional[bytes], response_headers: Any, response_body: Optional[bytes]) -> str:
    digest = hashlib.sha256()

    for data in (
        (method or '').encode('utf-8'),
        (url or '').encode('utf-8'),
        str(status if status is not None else '').encode('utf-8'),
        headers_bytes(request_headers),
        request_body or b'',
        headers_bytes(response_headers),
        response_body or b'',
    ):
        part(digest, data)

    return digest.hexdigest()
