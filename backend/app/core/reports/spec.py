"""
The shape of a report template: its sections, what each starts with and
which ones must be written before export.
"""

from dataclasses import dataclass
from typing import Tuple

from app.core.reports.kinds import ReportTemplate, ReportView, SectionKind


SCOPE_MARK = '{scope}'
"""
Replaced in a starter body with the vault's scope when a report is made.
"""


@dataclass(frozen=True)
class SectionSpec:
    """
    One section a template starts with.

    Attributes:
        kind: Section kind.
        title: Heading.
        body: Markdown starter text.
        required: Must be included and written before export.
        included: Rendered by default.
    """

    kind:     SectionKind
    title:    str
    body:     str
    required: bool = False
    included: bool = True


@dataclass(frozen=True)
class TemplateSpec:
    """
    A built-in report template.

    Attributes:
        name: Template id stored on reports.
        title: Default report title.
        description: What the template is for.
        audience: Default view of reports made from it.
        sections: Sections in order; finding sections go right after the
            `findings` section.
        finding_title: Heading of the block of finding sections, empty
            for none.
        finding_body: Starter text of each finding section.
        required_meta: Metadata fields that must be filled before export.
    """

    name:          ReportTemplate
    title:         str
    description:   str
    audience:      ReportView
    sections:      Tuple[SectionSpec, ...]
    finding_body:  str
    required_meta: Tuple[str, ...]

    def required(self) -> Tuple[SectionKind, ...]:
        """
        The kinds that must be present, included and written.
        """

        return tuple(spec.kind for spec in self.sections if spec.required)

    def starter(self, kind: SectionKind) -> str:
        """
        The starter body of a kind in this template, '' for none.
        """

        if kind == SectionKind.FINDING:
            return self.finding_body

        for spec in self.sections:
            if spec.kind == kind:
                return spec.body

        return ''
