"""
Static asset preset of the capture filter.

When `exclude_static` is on, an exchange is not recorded if its path ends
in one of STATIC_EXTENSIONS or its response media type is one of
STATIC_MIME_TYPES or starts with one of STATIC_MIME_PREFIXES. The preset
covers images, fonts, style sheets and audio/video; it is off by default
because an SVG or a style sheet can still matter to a researcher.
"""

from typing import Optional


STATIC_EXTENSIONS = frozenset({
    'png', 'jpg', 'jpeg', 'gif', 'webp', 'avif', 'bmp', 'ico', 'svg', 'tif', 'tiff', 'heic',
    'woff', 'woff2', 'ttf', 'otf', 'eot',
    'css',
    'mp4', 'webm', 'ogg', 'ogv', 'mp3', 'wav', 'flac', 'aac', 'm4a', 'mov', 'avi', 'mkv',
})

STATIC_MIME_PREFIXES = ('image/', 'font/', 'audio/', 'video/')

STATIC_MIME_TYPES = frozenset({
    'text/css',
    'application/font-woff',
    'application/font-woff2',
    'application/x-font-woff',
    'application/x-font-ttf',
    'application/x-font-otf',
    'application/vnd.ms-fontobject',
})


def path_extension(path: str) -> str:
    """
    File extension of a URL path.

    Args:
        path: Request path without the query string.

    Returns:
        Lower-cased extension without the dot, empty when the last path
        segment has none.
    """

    segment = path.rsplit('/', 1)[-1]

    if '.' not in segment.strip('.'):
        return ''

    return segment.rsplit('.', 1)[-1].lower()


def is_static(path: str, mime: Optional[str]) -> bool:
    """
    Whether an exchange is a static asset under the preset.

    Args:
        path: Request path.
        mime: Response media type without parameters, if any.

    Returns:
        True for a static extension or media type.
    """

    if path_extension(path) in STATIC_EXTENSIONS:
        return True

    if not mime:
        return False

    mime = mime.lower()

    return mime in STATIC_MIME_TYPES or mime.startswith(STATIC_MIME_PREFIXES)
