"""
HTTP responses of file contents.

Contents are untrusted. Every response carries `nosniff`, `no-store`
and a same-origin resource policy. Downloads are attachments; active
content (HTML, SVG) and quarantined files are sent as
`application/octet-stream` so no browser renders them. Inline display is
limited to text (always `text/plain`), raster images and PDF, and
everything but PDF is sandboxed with a content security policy that
allows no scripts, no requests and no plugins.
"""

from urllib.parse import quote

from fastapi.responses import StreamingResponse

from app.core.files import TEXT_KINDS, extension, stem
from app.services.files import Download


SANDBOX = "sandbox; default-src 'none'; img-src 'self'; style-src 'unsafe-inline'"

PDF_POLICY = "default-src 'none'; object-src 'self'"

OPAQUE = 'application/octet-stream'


def disposition(kind: str, name: str) -> str:
    """
    A Content-Disposition header with the name in ASCII and in UTF-8
    (RFC 6266).
    """

    suffix = extension(name)
    ascii_stem = stem(name).encode('ascii', 'ignore').decode('ascii').strip() or 'file'
    ascii_stem = ascii_stem.replace('"', '').replace('\\', '')
    ascii_name = f'{ascii_stem}.{suffix}' if suffix else ascii_stem

    return f'{kind}; filename="{ascii_name}"; filename*=UTF-8\'\'{quote(name)}'


def content_type(download: Download) -> str:
    """
    The Content-Type a file's bytes are served with.
    """

    text = download.kind in TEXT_KINDS

    if download.inline:
        return 'text/plain; charset=utf-8' if text else download.mime

    if download.quarantined or 'active_content' in download.flags:
        return OPAQUE

    return f'{download.mime}; charset=utf-8' if text and download.mime.startswith('text/') else download.mime


def file_response(download: Download) -> StreamingResponse:
    """
    Stream a file's bytes with the headers above.
    """

    policy = PDF_POLICY if download.inline and download.mime == 'application/pdf' else SANDBOX

    return StreamingResponse(
        download.chunks,
        media_type = content_type(download),
        headers    = {
            'Content-Disposition':          disposition('inline' if download.inline else 'attachment', download.name),
            'Content-Length':               str(download.size),
            'Content-Security-Policy':      policy,
            'X-Content-Type-Options':       'nosniff',
            'Cross-Origin-Resource-Policy': 'same-origin',
            'Cache-Control':                'no-store',
            'ETag':                         f'"{download.sha256}"',
            'X-Phantom-Sha256':             download.sha256,
        },
    )
