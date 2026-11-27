"""
Block Markdown to HTML.

The subset reports are written in: ATX headings, paragraphs, fenced code
(``` or ~~~, with a language), block quotes, bullet, ordered and task
lists (nested by indentation), pipe tables with alignment, and
horizontal rules. Anything else is a paragraph of escaped text; raw HTML
is never interpreted. Tables are built by `app.core.reports.html_tables`,
inline content by `app.core.reports.html_inline`.
"""

import re

from typing import List, Optional, Tuple

from app.core.reports.html_inline import escape, inline
from app.core.reports.html_tables import is_table, table


HEADING = re.compile(r'^ {0,3}(#{1,6})\s+(.*?)\s*#*\s*$')

FENCE = re.compile(r'^ {0,3}(`{3,}|~{3,})\s*([^`\s]*)[^`]*$')

RULE = re.compile(r'^ {0,3}([-*_])(\s*\1){2,}\s*$')

QUOTE = re.compile(r'^ {0,3}> ?(.*)$')

ITEM = re.compile(r'^( {0,12})([-*+]|\d{1,9}[.)])(?:\s+(.*))?$')

TASK = re.compile(r'^\[([ xX])\]\s+(.*)$', re.S)

LANGUAGE = re.compile(r'[^A-Za-z0-9_+-]')


def starts_block(lines: List[str], index: int) -> bool:
    """
    Whether a line starts something other than paragraph text.
    """

    line = lines[index]

    return bool(HEADING.match(line) or FENCE.match(line) or RULE.match(line) or QUOTE.match(line) or ITEM.match(line)) or is_table(lines, index)


def code_block(lines: List[str], index: int) -> Tuple[str, int]:
    """
    A fenced code block and the index after its closing fence.
    """

    opening = FENCE.match(lines[index])
    fence = opening.group(1)
    language = LANGUAGE.sub('', opening.group(2))[:32]
    body = []
    index += 1

    while index < len(lines) and not (lines[index].strip().startswith(fence) and set(lines[index].strip()) == {fence[0]}):
        body.append(lines[index])
        index += 1

    attribute = f' class="language-{language}"' if language else ''

    return f'<pre><code{attribute}>{escape(chr(10).join(body))}</code></pre>', index + 1


def list_block(lines: List[str], index: int) -> Tuple[str, int]:
    """
    A bullet or ordered list, nested lists inside its items.
    """

    first = ITEM.match(lines[index])
    indent = len(first.group(1))
    ordered = first.group(2)[0].isdigit()
    items: List[List[str]] = []

    def sibling(line: str) -> Optional[re.Match]:
        """
        An item of this list on a line.
        """

        match = ITEM.match(line)

        return match if match and len(match.group(1)) == indent and match.group(2)[0].isdigit() == ordered else None

    while index < len(lines):
        line = lines[index]
        match = sibling(line)

        if match:
            items.append([match.group(3) or ''])

        elif not line.strip():
            following = lines[index + 1] if index + 1 < len(lines) else ''

            if not (sibling(following) or (following.strip() and following.startswith(' ' * (indent + 2)))):
                break

            items[-1].append('')

        elif line.startswith(' ' * (indent + 2)):
            items[-1].append(line[indent + 2:])

        elif items[-1][-1].strip() and not starts_block(lines, index):
            items[-1].append(line)

        else:
            break

        index += 1

    tag = 'ol' if ordered else 'ul'
    start = int(first.group(2)[:-1]) if ordered else 1
    opening = f'<ol start="{start}">' if ordered and start != 1 else f'<{tag}>'

    return opening + ''.join(list_item(item) for item in items) + f'</{tag}>', index


def list_item(content: List[str]) -> str:
    """
    One list item; a task item shows its box as a character.
    """

    task = TASK.match(content[0]) if content else None
    marker = ''

    if task:
        marker = '<span class="task">' + ('&#9745;' if task.group(1) in 'xX' else '&#9744;') + '</span> '
        content = [task.group(2)] + content[1:]

    rendered = render_blocks(content)

    if '' not in content and rendered.startswith('<p>'):
        end = rendered.index('</p>')
        rendered = rendered[3:end] + rendered[end + 4:]

    css = ' class="task-item"' if task else ''

    return f'<li{css}>{marker}{rendered}</li>'


def render_blocks(lines: List[str]) -> str:
    """
    Markdown lines as HTML blocks.
    """

    out: List[str] = []
    index = 0

    while index < len(lines):
        line = lines[index]

        if not line.strip():
            index += 1

        elif FENCE.match(line):
            block, index = code_block(lines, index)
            out.append(block)

        elif HEADING.match(line):
            match = HEADING.match(line)
            level = len(match.group(1))
            out.append(f'<h{level}>{inline(match.group(2))}</h{level}>')
            index += 1

        elif RULE.match(line):
            out.append('<hr>')
            index += 1

        elif is_table(lines, index):
            block, index = table(lines, index)
            out.append(block)

        elif QUOTE.match(line):
            quoted = []

            while index < len(lines) and QUOTE.match(lines[index]):
                quoted.append(QUOTE.match(lines[index]).group(1))
                index += 1

            out.append(f'<blockquote>{render_blocks(quoted)}</blockquote>')

        elif ITEM.match(line):
            block, index = list_block(lines, index)
            out.append(block)

        else:
            paragraph = [line.strip() if not line.endswith('  ') else line.lstrip()]
            index += 1

            while index < len(lines) and lines[index].strip() and not starts_block(lines, index):
                paragraph.append(lines[index].lstrip())
                index += 1

            out.append(f'<p>{inline(chr(10).join(paragraph))}</p>')

    return '\n'.join(out)


def markdown_to_html(text: str) -> str:
    """
    Markdown as safe HTML.

    Args:
        text: Markdown.

    Returns:
        HTML fragment; no raw HTML from the text survives.
    """

    return render_blocks(text.replace('\r\n', '\n').replace('\r', '\n').split('\n'))
