"""
The parts of a skill document: object matches, `applies_to`,
dependencies, typed settings, provenance, checklist items and sections.
Every part refuses unknown keys and strips its text.
"""

import re

from typing import List, Literal, Optional, Union

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.core.skills.limits import MAX_CHECK_CHARS, MAX_LIST_ITEMS, MAX_SECTION_NAME, MAX_TEXT_CHARS
from app.core.skills.semver import valid_range
from app.core.skills.vocabulary import MODULES, OBJECT_KINDS, SkillOrigin


SLUG = r'^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?$'

CHECK_ID = r'^[a-z0-9][a-z0-9_-]{0,47}$'

CONFIG_KEY = r'^[a-z][a-z0-9_]{0,39}$'

STATE = r'^[a-z0-9_-]{1,40}$'

Text = Field(default=None, max_length=MAX_TEXT_CHARS)


class Strict(BaseModel):
    """
    Base of every part: unknown keys are refused, text is stripped.
    """

    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)


class ObjectMatch(Strict):
    """
    An object kind a skill applies to, optionally only in some states
    (e.g. a finding with status `triaging`).
    """

    kind:   str
    status: List[str] = Field(default_factory=list, max_length=MAX_LIST_ITEMS)

    @field_validator('kind')
    @classmethod
    def known_kind(cls, value: str) -> str:
        """
        Only object kinds the workspace knows.
        """

        if value not in OBJECT_KINDS:
            raise ValueError(f'unknown object kind {value!r}')

        return value

    @field_validator('status')
    @classmethod
    def plain_states(cls, value: List[str]) -> List[str]:
        """
        States are short lowercase words.
        """

        for state in value:
            if not re.match(STATE, state):
                raise ValueError(f'{state!r} is not a state name')

        return list(dict.fromkeys(value))


class AppliesTo(Strict):
    """
    When a skill is relevant: modules, object kinds and states, asset
    technologies.
    """

    modules:      List[str] = Field(default_factory=list, max_length=MAX_LIST_ITEMS)
    objects:      List[ObjectMatch] = Field(default_factory=list, max_length=MAX_LIST_ITEMS)
    technologies: List[str] = Field(default_factory=list, max_length=MAX_LIST_ITEMS)

    @field_validator('modules')
    @classmethod
    def known_modules(cls, value: List[str]) -> List[str]:
        """
        Only modules of the interface.
        """

        unknown = [item for item in value if item not in MODULES]

        if unknown:
            raise ValueError(f'unknown modules: {", ".join(unknown)}')

        return list(dict.fromkeys(value))

    @field_validator('technologies')
    @classmethod
    def short_names(cls, value: List[str]) -> List[str]:
        """
        Technologies are short names, compared case-insensitively.
        """

        if any(not 0 < len(item) <= 80 for item in value):
            raise ValueError('technology names are 1 to 80 characters')

        return list(dict.fromkeys(item.lower() for item in value))


class Dependency(Strict):
    """
    Another skill this one builds on, with a version range.
    """

    id:      str = Field(pattern=SLUG)
    version: str = '*'

    @field_validator('version')
    @classmethod
    def range_syntax(cls, value: str) -> str:
        """
        A valid version range.
        """

        if not valid_range(value):
            raise ValueError(f'{value!r} is not a version range')

        return value


class ConfigField(Strict):
    """
    One small typed setting the user may change.
    """

    type:        Literal['enum', 'bool', 'int', 'string']
    values:      List[str] = Field(default_factory=list, max_length=MAX_LIST_ITEMS)
    default:     Union[bool, int, str, None] = None
    description: Optional[str] = Field(default=None, max_length=300)

    @model_validator(mode='after')
    def default_fits(self) -> 'ConfigField':
        """
        An enum names its values; a default matches the type.
        """

        if self.type == 'enum' and not self.values:
            raise ValueError('an enum lists its values')

        if self.default is None:
            return self

        fits = {
            'enum':   lambda value: value in self.values,
            'bool':   lambda value: isinstance(value, bool),
            'int':    lambda value: isinstance(value, int) and not isinstance(value, bool),
            'string': lambda value: isinstance(value, str) and len(value) <= 300,
        }

        if not fits[self.type](self.default):
            raise ValueError(f'the default does not fit type {self.type}')

        return self


class Provenance(Strict):
    """
    Who wrote a skill, where it came from and under which license.
    """

    author:      str = Field(min_length=1, max_length=120)
    origin:      SkillOrigin
    license:     str = Field(min_length=1, max_length=64)
    attribution: Optional[str] = Text
    source:      Optional[str] = Field(default=None, max_length=500)
    changes:     Optional[str] = Text


class CheckItem(Strict):
    """
    One checklist item: a stable id and a yes or no question.
    """

    id:    str = Field(pattern=CHECK_ID)
    check: str = Field(min_length=1, max_length=MAX_CHECK_CHARS)


class Section(Strict):
    """
    A named section, loaded on demand.
    """

    name: str = Field(min_length=1, max_length=MAX_SECTION_NAME, pattern=r'^[^\n\]\[]+$')
    body: str = ''
