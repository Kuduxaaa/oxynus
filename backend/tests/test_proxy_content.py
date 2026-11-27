"""
Body presentation tests: bounded content decoding, media type sniffing and
display kind.
"""

import base64
import gzip
import zlib

import pytest

from app.core.proxy import content
from app.core.proxy.constants import DECODE_LIMIT
from app.core.proxy.content import decode_content, sniff_mime
from app.runtime.flows import present_body


brotli = pytest.importorskip('brotli')

HTML = ('<!doctype html><title>ok</title><p>' + 'phantom ' * 2000 + '</p>').encode('utf-8')

PNG = b'\x89PNG\r\n\x1a\n' + bytes(range(256))

SVG = b'<?xml version="1.0"?>\n<svg xmlns="http://www.w3.org/2000/svg" width="1" height="1"></svg>'


def zstd_compress(data: bytes) -> bytes:
    """
    Compress with whichever zstd implementation is available.

    Args:
        data: Plain bytes.

    Returns:
        A zstd frame.
    """

    if content.stdlib_zstd is not None:
        return content.stdlib_zstd.compress(data)

    zstandard = pytest.importorskip('zstandard')

    return zstandard.ZstdCompressor().compress(data)


def show(data: bytes, headers: list, truncated: bool = False):
    """
    Present a body the way the flow detail endpoint does.

    Args:
        data: Stored bytes.
        headers: Message headers.
        truncated: Storage truncation flag.

    Returns:
        MessageBody.
    """

    return present_body(data, len(data), truncated, headers)


@pytest.mark.parametrize('coding, encode', [
    ('gzip',     gzip.compress),
    ('x-gzip',   gzip.compress),
    ('deflate',  zlib.compress),
    ('deflate',  lambda data: zlib.compress(data, wbits=-zlib.MAX_WBITS)),
    ('br',       lambda data: brotli.compress(data)),
    ('zstd',     zstd_compress),
    ('gzip, br', lambda data: brotli.compress(gzip.compress(data))),
    ('br, zstd', lambda data: zstd_compress(brotli.compress(data))),
])
def test_content_codings_are_decoded_for_display(coding: str, encode) -> None:
    """
    Every supported coding, including stacked ones, is removed.
    """

    body = show(encode(HTML), [('Content-Type', 'text/html; charset=utf-8'), ('Content-Encoding', coding)])

    assert body.encoding == 'utf-8'
    assert body.content == HTML.decode('utf-8')
    assert body.mime == 'text/html'
    assert body.kind == 'text'
    assert body.content_encoding == coding
    assert body.decoded is True
    assert body.decoded_truncated is False


def test_multi_member_gzip_is_fully_decoded() -> None:
    """
    Concatenated gzip members decode to the concatenated payloads.
    """

    result = decode_content(gzip.compress(b'first ') + gzip.compress(b'second'), 'gzip')

    assert result.data == b'first second'
    assert result.truncated is False


@pytest.mark.parametrize('coding, encode', [
    ('gzip',    gzip.compress),
    ('deflate', zlib.compress),
    ('br',      lambda data: brotli.compress(data)),
    ('zstd',    zstd_compress),
])
def test_decoding_is_capped(coding: str, encode) -> None:
    """
    A decompression bomb is cut at the cap and flagged.
    """

    result = decode_content(encode(b'\0' * 4_000_000), coding, limit=1000)

    assert result.decoded is True
    assert result.truncated is True
    assert result.data == b'\0' * 1000


def test_zstandard_package_backend_is_capped() -> None:
    """
    The zstandard fallback (used before Python 3.14) obeys the cap too.
    """

    zstandard = pytest.importorskip('zstandard')
    frame = zstandard.ZstdCompressor().compress(b'x' * 100_000)

    assert content._unzstd_package(frame, 100_000) == (b'x' * 100_000, True)
    assert content._unzstd_package(frame, 10) == (b'x' * 10, False)


def test_bomb_is_capped_at_decode_limit() -> None:
    """
    present_body never returns more than DECODE_LIMIT decoded bytes.
    """

    bomb = gzip.compress(b'a' * (DECODE_LIMIT * 2))
    body = show(bomb, [('Content-Type', 'text/plain'), ('Content-Encoding', 'gzip')])

    assert len(body.content) == DECODE_LIMIT
    assert body.decoded_truncated is True


def test_truncated_capture_is_partially_decoded() -> None:
    """
    A body cut by the storage limit still shows its decoded prefix, even
    when the cut lands inside a multi-byte character.
    """

    text = ''.join(f'héllo {index} wörld ' for index in range(20_000)).encode('utf-8')
    compressed = gzip.compress(text, compresslevel=1)
    stored = compressed[:len(compressed) // 2]
    body = show(stored, [('Content-Type', 'text/plain'), ('Content-Encoding', 'gzip')], truncated=True)

    assert body.encoding == 'utf-8'
    assert body.decoded is True
    assert body.decoded_truncated is True
    assert text.decode('utf-8').startswith(body.content)
    assert len(body.content) > 100


def test_unknown_or_invalid_coding_is_shown_as_stored() -> None:
    """
    Bodies whose coding cannot be removed are returned untouched.
    """

    unknown = show(b'\x1f\x9d\x90raw', [('Content-Encoding', 'compress')])
    invalid = show(b'not gzip at all', [('Content-Type', 'text/plain'), ('Content-Encoding', 'gzip')])

    assert unknown.decoded is False
    assert unknown.kind == 'binary'
    assert base64.b64decode(unknown.content) == b'\x1f\x9d\x90raw'
    assert invalid.decoded is False
    assert invalid.content == 'not gzip at all'


def test_identity_coding_is_ignored() -> None:
    """
    'identity' is not a coding to remove.
    """

    body = show(b'plain', [('Content-Encoding', 'identity')])

    assert body.content == 'plain'
    assert body.content_encoding == 'identity'
    assert body.decoded is False


@pytest.mark.parametrize('data, mime', [
    (PNG,                                     'image/png'),
    (b'\xff\xd8\xff\xe0\x00\x10JFIF',         'image/jpeg'),
    (b'GIF89a\x01\x00\x01\x00',               'image/gif'),
    (b'RIFF\x24\x00\x00\x00WEBPVP8 ',         'image/webp'),
    (SVG,                                     'image/svg+xml'),
    (b'<svg xmlns="x"/>',                     'image/svg+xml'),
    (b'<?xml version="1.0"?><feed/>',         'application/xml'),
    (b'%PDF-1.7\n',                           'application/pdf'),
    (b'PK\x03\x04\x14\x00',                   'application/zip'),
    (b'\x1f\x8b\x08\x00',                     'application/gzip'),
    (b'\x00asm\x01\x00\x00\x00',              'application/wasm'),
    (b'  {"ok": true}',                       'application/json'),
    (b'<!DOCTYPE html><html></html>',         'text/html'),
    (b'\x00\x01\x02\xfe',                     None),
])
def test_mime_sniffing(data: bytes, mime) -> None:
    """
    Magic bytes identify common formats.
    """

    assert sniff_mime(data) == mime


def test_kind_and_encoding_follow_media_type() -> None:
    """
    Images are previewed, text is shown as text, the rest as hex.
    """

    png = show(PNG, [])
    svg = show(SVG, [('Content-Type', 'image/svg+xml')])
    blob = show(b'\x00\x01\x02\xfe\xff', [])
    plain = show(b'just words', [])
    declared_binary = show(b'utf-8 but declared binary', [('Content-Type', 'application/octet-stream')])
    declared_png = show(b'not really a png', [('Content-Type', 'image/png')])

    assert (png.mime, png.kind, png.encoding) == ('image/png', 'image', 'base64')
    assert base64.b64decode(png.content) == PNG
    assert (svg.mime, svg.kind, svg.encoding) == ('image/svg+xml', 'image', 'utf-8')
    assert (blob.mime, blob.kind, blob.encoding) == ('application/octet-stream', 'binary', 'base64')
    assert (plain.mime, plain.kind, plain.encoding) == ('text/plain', 'text', 'utf-8')
    assert (declared_binary.kind, declared_binary.encoding) == ('binary', 'base64')
    assert (declared_png.kind, declared_png.encoding) == ('image', 'base64')


def test_sniffing_runs_on_decoded_bytes() -> None:
    """
    A gzip-encoded PNG without Content-Type is recognised after decoding.
    """

    body = show(gzip.compress(PNG), [('Content-Encoding', 'gzip')])

    assert body.mime == 'image/png'
    assert body.kind == 'image'
