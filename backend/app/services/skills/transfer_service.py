"""
Validating, importing and exporting skills as `SKILL.md`
(`docs/skills/format.md`, "Import").

An imported file is untrusted: it is validated and scanned exactly like
a save, its provenance must be stated, and critical flags (instructions
that try to override the agent's rules, hide things from the user, send
data elsewhere, ...) refuse it. Validation alone saves nothing.
"""

from dataclasses import dataclass
from typing import Optional

from app.core.exceptions import ConflictError, NotFoundError
from app.core.skills.markdown import render_file
from app.core.skills.validation import parse_source
from app.core.skills.vocabulary import SkillScope
from app.schemas.skills import SkillImport, SkillRead, SkillSource, ValidationRead
from app.services.skills.access import Library, document_of, refuse_agents
from app.services.skills.change_service import SkillChangeService
from app.services.skills.views import validation_read
from app.services.skills.writer import refuse_invalid


@dataclass(frozen=True)
class SkillExport:
    """
    One exported skill.

    Attributes:
        filename: Suggested file name.
        text: `SKILL.md` content.
    """

    filename: str
    text:     str


class SkillTransferService(SkillChangeService):
    """
    Validation without saving, import and export.
    """

    async def validate(self, library: Library, source: SkillSource) -> ValidationRead:
        """
        Everything a save would check, without saving; content with the
        id of an existing skill is compared with its current version.

        Args:
            library: Where the skill would be saved.
            source: Content.

        Returns:
            The report, the registry checks and the parsed document.
        """

        await self.open(library)

        document, report = parse_source(source.markdown, source.document)

        if document is None:
            return validation_read(report, None)

        existing = await self.skills.find(library.scope, library.vault_id, document.id)
        previous = (await self.entry(library, document.id, existing.scope)).document if existing else None
        report, checks = await self.examine(library, document, library.scope, previous, report)

        return validation_read(report, document, checks)

    async def import_skill(self, library: Library, payload: SkillImport) -> SkillRead:
        """
        Import a `SKILL.md` into the library's own scope.

        With `replace`, an existing skill with the same id gets the file
        as a new version (its version must be greater); otherwise the id
        must be free.

        Raises:
            PermissionDeniedError: Called by an agent.
            InvalidValueError: The file is not valid or is refused.
            ConflictError: The id is taken and `replace` is false.
        """

        refuse_agents('skill_import')
        await self.open(library)

        document, report, _ = await self.review(library, payload, library.scope)
        refuse_invalid(report)

        existing = await self.skills.find(library.scope, library.vault_id, document.id)

        if existing is None:
            return await self.create(library, payload, defaults={})

        if not payload.replace:
            raise ConflictError(f'A skill with id {document.id} already exists here; import with replace to add a version', details={'id': document.id})

        return await self.save(library, document.id, payload)

    async def export(self, library: Library, slug: str, number: Optional[int] = None, scope: Optional[str] = None) -> SkillExport:
        """
        A skill (its current version, or one by number) as `SKILL.md`.

        Raises:
            NotFoundError: No such skill or version.
        """

        entry = await self.entry(library, slug, scope)
        version = entry.version if number is None else await self.versions.number(entry.skill.id, number)

        if version is None:
            raise NotFoundError('Skill version', number)

        document = document_of(entry.skill, version)
        suffix = '' if entry.skill.scope != SkillScope.VAULT.value else f'-vault-{entry.skill.vault_id}'

        return SkillExport(filename=f'{slug}{suffix}-{version.version}.SKILL.md', text=render_file(document))
