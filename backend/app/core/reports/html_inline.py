"""
Inline Markdown to HTML, escaping everything else.

The subset reports use: code spans, `**strong**`, `*em*` / `_em_`,
`[text](url)` and `<url>` links, backslash escapes and hard line breaks
(two trailing spaces). Raw HTML is never passed through: every character
of the text is escaped, and only `http:`, `https:` and `mailto:` URLs
become links (with `rel="noopener noreferrer nofollow"`); any other URL
is written as text next to the link text.
"""

import html
import re

from typing import List


TOKEN = re.compile(
    r'(?P<code>(?P<ticks>`+)(?P<inner>.+?)(?P=ticks))'
    r'|(?P<link>\[(?P<text>[^\]\n]+)\]\((?P<url>[^)\s]+)\))'
    r'|(?P<auto><(?P<bare>(?:https?://|mailto:)[^>\s]+)>)'
    r'|(?P<escape>\\(?P<char>[\\`*_{}\[\]()#+\-.!|>~]))',
    re.S,
)

STRONG = re.compile(r'\*\*(?=\S)(.+?)(?<=\S)\*\*', re.S)

EMPHASIS = re.compile(r'(?<![\w*])\*(?=\S)(.+?)(?<=\S)\*(?![\w*])|(?<!\w)_(?=\S)(.+?)(?<=\S)_(?!\w)', re.S)

SAFE_URL = re.compile(r'^(?:https?://[^\s<>"]+|mailto:[^\s<>"]+)$', re.I)

LINK_REL = 'noopener noreferrer nofollow'


def escape(text: str) -> str:
    """
    Text escaped for HTML content and attribute values.
    """

    return html.escape(text, quote=True)


def safe_url(url: str) -> bool:
    """
    Whether a URL may become a link: http(s) or mailto only.
    """

    return bool(SAFE_URL.match(url.strip()))


def anchor(url: str, label_html: str) -> str:
    """
    A link that opens outside the report.
    """

    return f'<a href="{escape(url)}" rel="{LINK_REL}" target="_blank">{label_html}</a>'


def emphasis(text: str) -> str:
    """
    Escaped text with strong and emphasis marks applied.
    """

    escaped = STRONG.sub(lambda match: f'<strong>{match.group(1)}</strong>', escape(text))

    return EMPHASIS.sub(lambda match: f'<em>{match.group(1) or match.group(2)}</em>', escaped)


def plain(text: str) -> str:
    """
    A run of text without inline tokens: emphasis and hard breaks.
    """

    lines = text.split('\n')
    joined: List[str] = []

    for index, line in enumerate(lines):
        last = index == len(lines) - 1
        hard = line.endswith('  ') and not last
        joined.append(emphasis(line.rstrip(' ') if hard else line) + ('<br>' if hard else ''))

    return '\n'.join(joined)


def inline(text: str) -> str:
    """
    Inline Markdown as safe HTML.

    Args:
        text: Markdown of one paragraph, cell or heading.

    Returns:
        HTML with every character of the text escaped.
    """

    parts: List[str] = []
    cursor = 0

    for match in TOKEN.finditer(text):
        parts.append(plain(text[cursor:match.start()]))
        cursor = match.end()

        if match.group('code'):
            parts.append(f'<code>{escape(match.group("inner").strip() or match.group("inner"))}</code>')

        elif match.group('link'):
            label = inline(match.group('text'))
            url = match.group('url')
            parts.append(anchor(url, label) if safe_url(url) else f'{label} ({escape(url)})')

        elif match.group('auto'):
            parts.append(anchor(match.group('bare'), escape(match.group('bare'))))

        else:
            parts.append(escape(match.group('char')))

    parts.append(plain(text[cursor:]))

    return ''.join(parts)
