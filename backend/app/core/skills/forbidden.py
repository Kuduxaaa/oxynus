"""
Content a skill may not carry: active markup and executable payloads.

Skills hold no executable content. Markdown is shown as text and raw HTML
is never rendered, but markup that would run in a browser (script tags,
frames, event handler attributes, `javascript:` addresses) is refused
outright so an export can never carry it either. Code blocks in a shell
or programming language are allowed as examples and flagged: Phantom
never runs them, and the reader should know that.
"""

import re

from typing import List, Tuple

from app.core.notes.links import FENCE


ACTIVE_MARKUP: Tuple[Tuple[str, re.Pattern], ...] = (
    ('script tag', re.compile(r'<\s*script\b', re.I)),
    ('frame', re.compile(r'<\s*(iframe|frame|frameset)\b', re.I)),
    ('embedded object', re.compile(r'<\s*(object|embed|applet)\b', re.I)),
    ('form', re.compile(r'<\s*form\b', re.I)),
    ('meta refresh', re.compile(r'<\s*meta\b[^>]*http-equiv', re.I)),
    ('event handler attribute', re.compile(r'<[a-z][^>]*\son[a-z]{3,20}\s*=', re.I)),
    ('javascript address', re.compile(r'\bjavascript\s*:', re.I)),
    ('vbscript address', re.compile(r'\bvbscript\s*:', re.I)),
    ('HTML data address', re.compile(r'\bdata\s*:\s*text/html', re.I)),
)

EXECUTABLE_LANGUAGES = frozenset({
    'sh', 'bash', 'zsh', 'shell', 'console', 'powershell', 'ps1', 'pwsh', 'cmd', 'bat', 'batch',
    'python', 'py', 'js', 'javascript', 'node', 'ruby', 'rb', 'perl', 'php', 'go', 'rust',
})

FENCE_INFO = re.compile(r'^ {0,3}(?:`{3,}|~{3,})[ \t]*([A-Za-z0-9_+-]*)')


def active_markup(text: str) -> List[str]:
    """
    The kinds of active markup found in a text.
    """

    return [label for label, pattern in ACTIVE_MARKUP if pattern.search(text)]


def executable_blocks(text: str) -> List[str]:
    """
    The languages of fenced code blocks that look executable.
    """

    found = []

    for block in FENCE.finditer(text):
        info = FENCE_INFO.match(block.group(0))
        language = info.group(1).lower() if info else ''

        if language in EXECUTABLE_LANGUAGES:
            found.append(language)

    return list(dict.fromkeys(found))
