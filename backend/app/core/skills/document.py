"""
The content of one skill version, validated (`docs/skills/format.md`).

`SkillDocument` is the front matter of a `SKILL.md` plus its body split
into the core (`instructions`) and named `sections`. Unknown keys are
refused, so nothing a skill carries can sneak in a script, a tool
definition or an installer: a skill is data. Structure is checked here
and in `app.core.skills.parts`; limits, links, scanning and anything that
needs the database are checked by `app.core.skills.validation` and the
registry.
"""

import hashlib
import json
import re

from typing import Any, Dict, List, Optional

from pydantic import Field, field_validator, model_validator

from app.core.skills.limits import MAX_CHECKLIST, MAX_CONFIG, MAX_DEPENDENCIES, MAX_LIST_ITEMS, MAX_NAME_CHARS, MAX_SECTIONS, MAX_SUMMARY_CHARS
from app.core.skills.parts import (
    SLUG,
    AppliesTo,
    CheckItem,
    ConfigField,
    CONFIG_KEY,
    Dependency,
    ObjectMatch,
    Provenance,
    Section,
    Strict,
)
from app.core.skills.semver import valid_version
from app.core.skills.vocabulary import CATEGORY_IDS, parse_grant


__all__ = ['SLUG', 'SkillDocument']


class SkillDocument(Strict):
    """
    The whole content of one skill version.
    """

    id:               str = Field(pattern=SLUG)
    name:             str = Field(min_length=1, max_length=MAX_NAME_CHARS)
    summary:          str = Field(min_length=1, max_length=MAX_SUMMARY_CHARS)
    category:         str
    version:          str
    applies_to:       AppliesTo = Field(default_factory=AppliesTo)
    requires_context: List[ObjectMatch] = Field(default_factory=list, max_length=MAX_LIST_ITEMS)
    requires_grants:  List[str] = Field(default_factory=list, max_length=MAX_LIST_ITEMS)
    compatible_with:  List[str] = Field(default_factory=list, max_length=MAX_LIST_ITEMS)
    depends_on:       List[Dependency] = Field(default_factory=list, max_length=MAX_DEPENDENCIES)
    config:           Dict[str, ConfigField] = Field(default_factory=dict, max_length=MAX_CONFIG)
    provenance:       Provenance
    checklist:        List[CheckItem] = Field(default_factory=list, max_length=MAX_CHECKLIST)
    instructions:     str = ''
    sections:         List[Section] = Field(default_factory=list, max_length=MAX_SECTIONS)

    @field_validator('category')
    @classmethod
    def known_category(cls, value: str) -> str:
        """
        A built-in category or `custom`.
        """

        if value not in CATEGORY_IDS:
            raise ValueError(f'unknown category {value!r}')

        return value

    @field_validator('version')
    @classmethod
    def semantic(cls, value: str) -> str:
        """
        A semantic version.
        """

        if not valid_version(value):
            raise ValueError(f'{value!r} is not a semantic version (MAJOR.MINOR.PATCH)')

        return value

    @field_validator('requires_grants')
    @classmethod
    def grantable(cls, value: List[str]) -> List[str]:
        """
        Only `resource.action` pairs the permission model can grant.
        """

        refused = [item for item in value if parse_grant(item) is None]

        if refused:
            raise ValueError(f'not grantable: {", ".join(refused)}')

        return list(dict.fromkeys(value))

    @field_validator('compatible_with')
    @classmethod
    def capability_syntax(cls, value: List[str]) -> List[str]:
        """
        Capability ids look like `area.verb`.
        """

        if any(not re.match(r'^[a-z_]{1,32}\.[a-z_]{1,32}$', item) for item in value):
            raise ValueError('capability ids look like area.verb')

        return list(dict.fromkeys(value))

    @field_validator('config')
    @classmethod
    def config_keys(cls, value: Dict[str, ConfigField]) -> Dict[str, ConfigField]:
        """
        Setting names are short identifiers.
        """

        if any(not re.match(CONFIG_KEY, key) for key in value):
            raise ValueError('setting names are lowercase identifiers')

        return value

    @model_validator(mode='after')
    def unique_parts(self) -> 'SkillDocument':
        """
        Check ids, section names and dependencies are unique, and a skill
        does not depend on itself.
        """

        checks = [item.id for item in self.checklist]
        names = [item.name.lower() for item in self.sections]
        needs = [item.id for item in self.depends_on]

        if len(set(checks)) != len(checks):
            raise ValueError('checklist ids must be unique')

        if len(set(names)) != len(names):
            raise ValueError('section names must be unique')

        if len(set(needs)) != len(needs) or self.id in needs:
            raise ValueError('dependencies must be unique and not the skill itself')

        return self

    def canonical(self) -> Dict[str, Any]:
        """
        The content as plain data with defaults, in a stable shape.
        """

        return self.model_dump(mode='json')

    def checksum(self) -> str:
        """
        SHA-256 of the canonical content.
        """

        text = json.dumps(self.canonical(), sort_keys=True, separators=(',', ':'), ensure_ascii=False)

        return hashlib.sha256(text.encode('utf-8')).hexdigest()

    def section(self, name: str) -> Optional[Section]:
        """
        A section by name, case-insensitively.
        """

        wanted = name.strip().lower()

        return next((item for item in self.sections if item.name.lower() == wanted), None)

    def texts(self) -> List[tuple]:
        """
        Every free text with where it lives, for scanning and references.

        Returns:
            (location, text) pairs.
        """

        found = [('name', self.name), ('summary', self.summary), ('instructions', self.instructions)]
        found += [(f'section:{item.name}', item.body) for item in self.sections]
        found += [(f'checklist:{item.id}', item.check) for item in self.checklist]
        found += [(f'config:{key}', item.description or '') for key, item in self.config.items()]
        found += [('provenance', ' '.join(filter(None, (self.provenance.attribution, self.provenance.changes))))]

        return [(location, text) for location, text in found if text]
