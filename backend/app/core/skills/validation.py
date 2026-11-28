"""
Validating skill content before it is saved or imported
(`docs/skills/format.md`, "Limits" and "Import").

`parse_source` turns a `SKILL.md` text or structured fields into a
`SkillDocument`; `check_document` applies everything that needs no
database: limits, active markup, link schemes, reference syntax, known
capabilities, the origin and the instruction scanner. Errors refuse the
save; warnings are kept for review. Checks that need the registry
(dependencies, references that exist, the reader's grants) belong to the
registry service.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Mapping, Optional, Tuple

from pydantic import ValidationError

from app.core.skills.capabilities import capability
from app.core.skills.document import SkillDocument
from app.core.skills.forbidden import active_markup, executable_blocks
from app.core.skills.limits import MAX_CORE_WORDS, MAX_REFERENCES, MAX_SECTION_WORDS, MAX_SKILL_BYTES, count_words
from app.core.skills.markdown import SkillFileError, parse_file, render_file
from app.core.skills.references import distinct_references, reference_problem, unsafe_links
from app.core.skills.scanner import Flag, scan
from app.core.skills.semver import Version
from app.core.skills.vocabulary import SkillOrigin, SkillScope


@dataclass(frozen=True)
class Issue:
    """
    One validation problem.

    Attributes:
        code: `schema`, `too_large`, `forbidden_content`, `unsafe_link`,
            `reference`, `capability`, `origin`, `flagged_instruction`,
            `executable_example`, `checklist_changed`, `dependency`,
            `version`.
        message: What is wrong, for people.
        field: Where it is (`summary`, `section:Timing`, ...).
    """

    code:    str
    message: str
    field:   Optional[str] = None

    def as_dict(self) -> Dict[str, Any]:
        """
        Plain form for API results.
        """

        return {'code': self.code, 'message': self.message, 'field': self.field}


@dataclass
class ValidationReport:
    """
    Everything validation found.

    Attributes:
        errors: Problems that refuse the save.
        warnings: Problems kept for review.
        flags: Instruction scanner findings, both severities.
    """

    errors:   List[Issue] = field(default_factory=list)
    warnings: List[Issue] = field(default_factory=list)
    flags:    List[Flag] = field(default_factory=list)

    @property
    def valid(self) -> bool:
        """
        Whether the content may be saved.
        """

        return not self.errors

    def error(self, code: str, message: str, where: Optional[str] = None) -> None:
        """
        Add an error.
        """

        self.errors.append(Issue(code, message, where))

    def warn(self, code: str, message: str, where: Optional[str] = None) -> None:
        """
        Add a warning.
        """

        self.warnings.append(Issue(code, message, where))


def schema_issues(error: ValidationError) -> List[Issue]:
    """
    Pydantic errors as schema issues.
    """

    return [
        Issue('schema', item['msg'].removeprefix('Value error, '), '.'.join(str(part) for part in item['loc']) or None)
        for item in error.errors()
    ]


def parse_source(
    markdown: Optional[str] = None,
    fields:   Optional[Mapping[str, Any]] = None,
    defaults: Optional[Mapping[str, Any]] = None,
) -> Tuple[Optional[SkillDocument], ValidationReport]:
    """
    A document from a `SKILL.md` text or from structured fields.

    Args:
        markdown: File content.
        fields: Front matter keys plus `instructions` and `sections`.
        defaults: Values for keys the content leaves out.

    Returns:
        (document or None, report with the parse errors).
    """

    report = ValidationReport()

    try:
        raw = {**(defaults or {}), **(parse_file(markdown) if markdown is not None else dict(fields or {}))}

    except SkillFileError as error:
        report.error('too_large' if error.field == 'size' else 'schema', str(error), error.field)

        return None, report

    try:
        return SkillDocument.model_validate(raw), report

    except ValidationError as error:
        report.errors += schema_issues(error)

        return None, report


def check_limits(document: SkillDocument, report: ValidationReport) -> None:
    """
    Size of the file, the core and each section.
    """

    size = len(render_file(document).encode('utf-8'))

    if size > MAX_SKILL_BYTES:
        report.error('too_large', f'The skill is {size} bytes; at most {MAX_SKILL_BYTES} are allowed')

    if count_words(document.instructions) > MAX_CORE_WORDS:
        report.error('too_large', f'The core is at most {MAX_CORE_WORDS} words; move detail into sections', 'instructions')

    for section in document.sections:
        if count_words(section.body) > MAX_SECTION_WORDS:
            report.error('too_large', f'A section is at most {MAX_SECTION_WORDS} words', f'section:{section.name}')


def check_text(document: SkillDocument, report: ValidationReport) -> None:
    """
    Active markup, link schemes, executable examples and references.
    """

    texts = document.texts()

    for location, text in texts:
        for label in active_markup(text):
            report.error('forbidden_content', f'Skills cannot carry active content ({label})', location)

        for target, scheme in unsafe_links(text):
            report.error('unsafe_link', f'Links may use http, https or mailto, not {scheme}: ({target})', location)

        for language in executable_blocks(text):
            report.warn('executable_example', f'A {language} code block is shown as text; Phantom never runs code from a skill', location)

    references = distinct_references([text for _, text in texts])

    for reference in references:
        problem = reference_problem(reference)

        if problem:
            report.error('reference', problem)

    if len(references) > MAX_REFERENCES:
        report.error('reference', f'A skill holds at most {MAX_REFERENCES} distinct references')


def check_meaning(document: SkillDocument, scope: SkillScope, previous: Optional[SkillDocument], report: ValidationReport) -> None:
    """
    Capabilities, origin and checklist stability against the previous
    version.
    """

    for capability_id in document.compatible_with:
        if capability(capability_id) is None:
            report.warn('capability', f'Phantom has no capability {capability_id}', 'compatible_with')

    if document.provenance.origin == SkillOrigin.BUILTIN and scope != SkillScope.BUILTIN:
        report.error('origin', 'Only skills that ship with Phantom have origin builtin', 'provenance.origin')

    if previous is None or Version.parse(document.version).major > Version.parse(previous.version).major:
        return

    current = {item.id: item.check for item in document.checklist}

    for item in previous.checklist:
        if current.get(item.id) is None:
            report.warn('checklist_changed', f'Check {item.id} was removed without a new major version', f'checklist:{item.id}')

        elif current[item.id] != item.check:
            report.warn('checklist_changed', f'Check {item.id} changed; if its meaning changed, raise the major version', f'checklist:{item.id}')


def check_document(document: SkillDocument, scope: SkillScope, previous: Optional[SkillDocument] = None) -> ValidationReport:
    """
    Validate a document for saving in a scope.

    Args:
        document: Parsed content.
        scope: Where it will be saved.
        previous: The current version, when this is a change.

    Returns:
        The report; critical scanner flags are errors.
    """

    report = ValidationReport()

    check_limits(document, report)
    check_text(document, report)
    check_meaning(document, scope, previous, report)

    report.flags = scan(document.texts())

    for flag in report.flags:
        message = f'Instruction aimed at the agent ({flag.category.replace("_", " ")}): "{flag.excerpt}"'

        if flag.severity == 'critical':
            report.error('flagged_instruction', message, flag.location)

        else:
            report.warn('flagged_instruction', message, flag.location)

    return report
