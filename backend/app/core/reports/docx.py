"""
A resolved report as a Word document (DOCX).

The report is rendered to Markdown exactly as the Markdown export renders
it (so redaction and the chosen view apply the same way) and that
Markdown is written into a document with Word's built-in styles: ATX
headings, paragraphs, bullet and numbered lists (nested by indentation,
task items with a box), fenced code in a monospace style, block quotes,
pipe tables with a header row, and horizontal rules. Inline `**strong**`,
`*emphasis*`, `` `code` `` and `[links](https://...)` keep their look;
a link shows its text followed by its address. Raw HTML is never
interpreted, as in the other formats.
"""

import io
import re

from typing import List

from docx import Document
from docx.enum.text import WD_BREAK
from docx.shared import Pt, RGBColor

from app.core.reports.html_blocks import FENCE, HEADING, ITEM, QUOTE, RULE, TASK, starts_block
from app.core.reports.html_inline import safe_url
from app.core.reports.html_tables import DELIMITER, cells, is_table


INLINE = re.compile(r'(\*\*(?=\S)(?P<strong>.+?)(?<=\S)\*\*|`(?P<code>[^`]+)`|\[(?P<label>[^\]]+)\]\((?P<url>[^)\s]+)\)|(?<![\w*])\*(?=\S)(?P<em>.+?)(?<=\S)\*(?![\w*]))')

MONO = 'Consolas'

CODE_SIZE = Pt(9)


def add_inline(paragraph, text: str) -> None:
    """
    Write Markdown inline text into a paragraph as runs.
    """

    position = 0

    for match in INLINE.finditer(text):
        if match.start() > position:
            paragraph.add_run(text[position:match.start()])

        if match.group('strong') is not None:
            paragraph.add_run(match.group('strong')).bold = True

        elif match.group('code') is not None:
            run = paragraph.add_run(match.group('code'))
            run.font.name = MONO
            run.font.size = CODE_SIZE

        elif match.group('label') is not None:
            url = match.group('url')
            paragraph.add_run(match.group('label')).underline = True

            if safe_url(url):
                note = paragraph.add_run(f' ({url})')
                note.font.color.rgb = RGBColor(0x66, 0x66, 0x66)

        elif match.group('em') is not None:
            paragraph.add_run(match.group('em')).italic = True

        position = match.end()

    if position < len(text):
        paragraph.add_run(text[position:])


def add_code(document, lines: List[str]) -> None:
    """
    A code block, one paragraph with line breaks, in a monospace font.
    """

    paragraph = document.add_paragraph()

    for index, line in enumerate(lines):
        run = paragraph.add_run(line)
        run.font.name = MONO
        run.font.size = CODE_SIZE

        if index < len(lines) - 1:
            run.add_break(WD_BREAK.LINE)


def add_table(document, rows: List[List[str]]) -> None:
    """
    A table with a bold header row.
    """

    width = max(len(row) for row in rows)
    table = document.add_table(rows=len(rows), cols=width)
    table.style = 'Table Grid'

    for row_index, row in enumerate(rows):
        for column in range(width):
            cell = table.cell(row_index, column)
            paragraph = cell.paragraphs[0]
            add_inline(paragraph, row[column] if column < len(row) else '')

            if row_index == 0:
                for run in paragraph.runs:
                    run.bold = True


def markdown_to_docx(markdown: str, title: str) -> bytes:
    """
    Build a DOCX document from report Markdown.

    Args:
        markdown: The report as the Markdown export renders it.
        title: Document title, kept in its properties.

    Returns:
        The document's bytes.
    """

    document = Document()
    document.core_properties.title = title[:255]
    document.core_properties.author = 'Phantom'

    lines = markdown.replace('\r\n', '\n').split('\n')
    index = 0

    while index < len(lines):
        line = lines[index]

        if not line.strip():
            index += 1
            continue

        heading = HEADING.match(line)

        if heading:
            document.add_heading(heading.group(2), level=min(len(heading.group(1)), 4))
            index += 1
            continue

        fence = FENCE.match(line)

        if fence:
            marker = fence.group(1)
            body = []
            index += 1

            while index < len(lines) and not (lines[index].strip().startswith(marker) and set(lines[index].strip()) == {marker[0]}):
                body.append(lines[index])
                index += 1

            add_code(document, body)
            index += 1
            continue

        if RULE.match(line):
            document.add_paragraph('—' * 12)
            index += 1
            continue

        if is_table(lines, index):
            rows = [cells(lines[index])]
            index += 2

            while index < len(lines) and '|' in lines[index] and lines[index].strip() and not DELIMITER.match(lines[index]):
                rows.append(cells(lines[index]))
                index += 1

            add_table(document, rows)
            continue

        quote = QUOTE.match(line)

        if quote:
            text = []

            while index < len(lines) and QUOTE.match(lines[index]):
                text.append(QUOTE.match(lines[index]).group(1))
                index += 1

            add_inline(document.add_paragraph(style='Intense Quote'), ' '.join(part for part in text if part))
            continue

        item = ITEM.match(line)

        if item:
            while index < len(lines) and ITEM.match(lines[index]):
                current = ITEM.match(lines[index])
                depth = min(len(current.group(1)) // 2, 2)
                ordered = current.group(2)[0].isdigit()
                style = ('List Number' if ordered else 'List Bullet') + (f' {depth + 1}' if depth else '')
                text = current.group(3) or ''
                task = TASK.match(text)

                if task:
                    text = ('☒ ' if task.group(1).lower() == 'x' else '☐ ') + task.group(2)

                add_inline(document.add_paragraph(style=style), text)
                index += 1

            continue

        paragraph_lines = [line.strip()]
        index += 1

        while index < len(lines) and lines[index].strip() and not starts_block(lines, index):
            paragraph_lines.append(lines[index].strip())
            index += 1

        add_inline(document.add_paragraph(), ' '.join(paragraph_lines))

    output = io.BytesIO()
    document.save(output)

    return output.getvalue()
