"""
Note excerpts are plain text: lists and previews never show Markdown
syntax.
"""

from app.core.notes.text import excerpt, plain_line


def test_excerpt_drops_markdown_syntax() -> None:
    """
    Headings, emphasis, code marks, quotes, tasks, rules and fences are
    dropped; links keep their text; references show alias or kind and id.
    """

    body = '\n'.join([
        '# Recon plan',
        '',
        'The **login** endpoint leaks *timing*; see `POST /api/login`.',
        '> Hypothesis: user enumeration.',
        '- [x] Map every auth endpoint',
        '1. First',
        '---',
        '```',
        'raw',
        '```',
        'With [[target:1]] and [[note:2|plan]], [docs](https://example.com).',
    ])

    assert excerpt(body) == (
        'Recon plan The login endpoint leaks timing; see POST /api/login. Hypothesis: user enumeration. '
        'Map every auth endpoint First raw With target 1 and plan, docs.'
    )


def test_plain_line_keeps_ordinary_text() -> None:
    """
    Text without Markdown is left as written, including symbols that only
    look like markers mid-line.
    """

    assert plain_line('a > b and 2 * 3 = 6') == 'a > b and 2 * 3 = 6'


def test_excerpt_respects_the_limit() -> None:
    """
    The excerpt never exceeds the requested length.
    """

    assert len(excerpt('word ' * 500, limit=40)) <= 40
