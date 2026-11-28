"""
`SKILL.md` import and export (`docs/skills/format.md`).

A file is YAML front matter between `---` lines followed by Markdown. The
part of the body before the first `## Section: <name>` heading is the
core; each such heading starts a section. Headings inside fenced code are
text. Rendering a document and parsing the result gives the same
document, so export and import round-trip.
"""

import re

from typing import Any, Dict, List, Tuple

import yaml

from app.core.notes.links import mask_code
from app.core.skills.document import SkillDocument
from app.core.skills.limits import MAX_SKILL_BYTES


FRONT = re.compile(r'\A﻿?---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)', re.S)

SECTION = re.compile(r'^## Section:[ \t]*(.+?)[ \t]*$', re.M)

ORDER = (
    'id', 'name', 'summary', 'category', 'version', 'applies_to', 'requires_context', 'requires_grants',
    'compatible_with', 'depends_on', 'config', 'provenance', 'checklist',
)


class SkillFileError(ValueError):
    """
    Raised when a text is not a `SKILL.md` file.

    Attributes:
        field: Where the problem is (`front_matter`, `size`).
    """

    def __init__(self, message: str, field: str = 'front_matter'):
        super().__init__(message)

        self.field = field


class NoAliasLoader(yaml.SafeLoader):
    """
    Safe YAML without anchors and aliases, so a small file cannot expand
    into a large structure.
    """

    def fetch_alias(self) -> None:
        """
        Refuse an alias.
        """

        raise yaml.YAMLError('YAML aliases are not allowed in a skill')

    def fetch_anchor(self) -> None:
        """
        Refuse an anchor.
        """

        raise yaml.YAMLError('YAML anchors are not allowed in a skill')


def split_body(body: str) -> Tuple[str, List[Dict[str, str]]]:
    """
    The core and the named sections of a Markdown body.

    Args:
        body: Markdown after the front matter.

    Returns:
        (core, [{name, body}]), every part stripped.
    """

    headings = list(SECTION.finditer(mask_code(body)))

    if not headings:
        return body.strip(), []

    sections = []

    for index, match in enumerate(headings):
        end = headings[index + 1].start() if index + 1 < len(headings) else len(body)
        name = body[match.start(1):match.end(1)].strip()
        sections.append({'name': name, 'body': body[match.end():end].strip()})

    return body[:headings[0].start()].strip(), sections


def parse_file(text: str) -> Dict[str, Any]:
    """
    The raw fields of a `SKILL.md`, ready for `SkillDocument`.

    Args:
        text: File content.

    Returns:
        Front matter keys plus `instructions` and `sections`.

    Raises:
        SkillFileError: Too large, no front matter, or front matter that
            is not a YAML mapping.
    """

    if len(text.encode('utf-8')) > MAX_SKILL_BYTES:
        raise SkillFileError(f'A skill is at most {MAX_SKILL_BYTES // 1024} KiB', field='size')

    match = FRONT.match(text)

    if not match:
        raise SkillFileError('A SKILL.md starts with YAML front matter between --- lines')

    try:
        front = yaml.load(match.group(1), Loader=NoAliasLoader)

    except yaml.YAMLError as error:
        raise SkillFileError(f'The front matter is not valid YAML: {str(error).splitlines()[0]}') from None

    if not isinstance(front, dict):
        raise SkillFileError('The front matter is a mapping of keys to values')

    for key in ('instructions', 'sections'):
        if key in front:
            raise SkillFileError(f'{key} come from the Markdown body, not the front matter')

    core, sections = split_body(text[match.end():])

    return {**front, 'instructions': core, 'sections': sections}


def front_matter(document: SkillDocument) -> Dict[str, Any]:
    """
    The front matter of a document, empty optional keys left out.
    """

    data = document.model_dump(mode='json', exclude_none=True)
    data['applies_to'] = {key: value for key, value in data['applies_to'].items() if value}

    for item in data['applies_to'].get('objects', []) + data['requires_context']:
        if not item['status']:
            item.pop('status')

    for item in data['config'].values():
        if not item.get('values'):
            item.pop('values', None)

    required = {'id', 'name', 'summary', 'category', 'version', 'provenance'}

    return {key: data[key] for key in ORDER if key in required or data.get(key)}


def render_file(document: SkillDocument) -> str:
    """
    A document as `SKILL.md` text.

    Args:
        document: Validated content.

    Returns:
        Front matter and Markdown, ending in a newline.
    """

    front = yaml.safe_dump(front_matter(document), sort_keys=False, allow_unicode=True, width=100, default_flow_style=False)
    parts = [f'---\n{front}---\n']

    if document.instructions:
        parts.append(f'\n{document.instructions}\n')

    for section in document.sections:
        body = f'\n{section.body}\n' if section.body else ''
        parts.append(f'\n## Section: {section.name}\n{body}')

    return ''.join(parts)
