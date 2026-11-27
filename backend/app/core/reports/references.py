"""
`[[kind:id]]` references in report text.

Reports reuse the note syntax (`app.core.notes.links`): a section body,
an embedded note and a finding's own text may reference flows, findings,
targets, notes and the other research objects. Nothing is copied; the
document carries each object's current label (or None when it is gone),
and rendering turns a reference into the text a reader sees.
"""

from typing import Dict, Iterable, List, Optional, Tuple

from app.core.notes.links import LinkKind, LinkMatch, distinct_links, replace_links
from app.core.reports.document import ReportDocument


Labels = Dict[str, Optional[str]]


def label_key(kind: LinkKind, object_id: int) -> str:
    """
    The key of an object in a document's labels, `kind:id`.
    """

    return f'{kind.value}:{object_id}'


def reference_text(match: LinkMatch, labels: Labels) -> str:
    """
    What a reader sees for a reference: the alias written, else the
    object's label, else a marker that it was removed.
    """

    if match.alias:
        return match.alias

    label = labels.get(label_key(match.kind, match.object_id))

    return label if label else f'(removed {match.kind.value})'


def as_text(body: Optional[str], labels: Labels, raw: bool = False) -> str:
    """
    Markdown with its references made readable; code is left as written.

    Args:
        body: Markdown, possibly None.
        labels: Current labels by `kind:id`.
        raw: Keep the `[[kind:id]]` syntax instead.

    Returns:
        The text.
    """

    if not body:
        return ''

    return body if raw else replace_links(body, lambda match: reference_text(match, labels))


def texts(document: ReportDocument) -> Iterable[Tuple[int, str]]:
    """
    Every text of a document that may hold references, with the id of
    the section it belongs to.
    """

    for section in document.sections:
        yield section.id, section.body
        yield section.id, section.note_body

        if section.finding is not None:
            for value in (section.finding.description, section.finding.poc, section.finding.remediation):
                yield section.id, value or ''


def collect(bodies: Iterable[str]) -> List[Tuple[LinkKind, int]]:
    """
    The distinct objects a set of texts references, first mention first.
    """

    found: Dict[Tuple[LinkKind, int], None] = {}

    for body in bodies:
        for pair in distinct_links(body or ''):
            found.setdefault(pair, None)

    return list(found)


def broken(document: ReportDocument) -> List[Tuple[int, str]]:
    """
    References to objects that no longer exist, as (section id, `kind:id`).
    """

    found: List[Tuple[int, str]] = []

    for section_id, body in texts(document):
        for kind, object_id in distinct_links(body or ''):
            key = label_key(kind, object_id)

            if document.labels.get(key) is None and (section_id, key) not in found:
                found.append((section_id, key))

    return found
