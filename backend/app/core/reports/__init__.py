"""
Report Studio core (`docs/guides/reports.md`): pure functions with no I/O.

| Module | Concern |
|---|---|
| `kinds` | Templates, status and transitions, views, section kinds, formats |
| `limits` | Fixed bounds |
| `spec`, `templates`, `starters_*` | Built-in templates and their starter text |
| `document` | The resolved report the renderers read, and snapshot data |
| `references` | `[[kind:id]]` references made readable, broken ones found |
| `severity` | Severity order, counts, findings and retest tables |
| `markdown`, `markdown_finding` | Rendering to Markdown, technical and executive views |
| `html_inline`, `html_blocks`, `html_tables` | The safe Markdown-to-HTML subset converter |
| `html_page`, `html_style` | The standalone printable page |
| `validation` | Checks before export and finalising |
| `redaction` | Report records masked for agents, documents for exports |
"""

from app.core.reports.document import DocSection, EvidenceData, FindingData, ReportDocument, checksum, document_from
from app.core.reports.html_page import render_html
from app.core.reports.kinds import RenderFormat, ReportStatus, ReportTemplate, ReportView, SectionKind, can_move
from app.core.reports.markdown import RenderOptions, render_markdown
from app.core.reports.templates import TEMPLATES, template_of
from app.core.reports.validation import Issue, Validation, validate


__all__ = [
    'DocSection',
    'EvidenceData',
    'FindingData',
    'Issue',
    'RenderFormat',
    'RenderOptions',
    'ReportDocument',
    'ReportStatus',
    'ReportTemplate',
    'ReportView',
    'SectionKind',
    'TEMPLATES',
    'Validation',
    'can_move',
    'checksum',
    'document_from',
    'render_html',
    'render_markdown',
    'template_of',
    'validate',
]
