"""
Pipe tables in the safe Markdown subset: a header row, a delimiter row
with optional `:` alignment, then body rows. Cells are split on
unescaped pipes and rendered as inline Markdown.
"""

import re

from typing import List, Tuple

from app.core.reports.html_inline import inline


DELIMITER = re.compile(r'^\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*$')


def cells(line: str) -> List[str]:
    """
    The cells of a table row, split on unescaped pipes.
    """

    row = line.strip()
    row = row[1:] if row.startswith('|') else row
    row = row[:-1] if row.endswith('|') and not row.endswith('\\|') else row

    return [cell.strip() for cell in re.split(r'(?<!\\)\|', row)]


def is_table(lines: List[str], index: int) -> bool:
    """
    Whether a table starts at a line: a row then a delimiter row.
    """

    return index + 1 < len(lines) and '|' in lines[index] and bool(DELIMITER.match(lines[index + 1])) and '-' in lines[index + 1]


def table(lines: List[str], index: int) -> Tuple[str, int]:
    """
    A pipe table and the index after it.
    """

    head = cells(lines[index])
    aligns = []

    for spec in cells(lines[index + 1]):
        left, right = spec.startswith(':'), spec.endswith(':')
        aligns.append('center' if left and right else 'right' if right else 'left' if left else None)

    def row(values: List[str], tag: str) -> str:
        """
        One table row.
        """

        out = []

        for column, value in enumerate(values[:len(head)] + [''] * (len(head) - len(values))):
            align = aligns[column] if column < len(aligns) else None
            style = f' style="text-align:{align}"' if align else ''
            out.append(f'<{tag}{style}>{inline(value)}</{tag}>')

        return '<tr>' + ''.join(out) + '</tr>'

    body = []
    index += 2

    while index < len(lines) and lines[index].strip() and '|' in lines[index]:
        body.append(row(cells(lines[index]), 'td'))
        index += 1

    return f'<table><thead>{row(head, "th")}</thead><tbody>{"".join(body)}</tbody></table>', index
