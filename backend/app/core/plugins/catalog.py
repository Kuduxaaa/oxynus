"""
Plugin catalogs (`docs/plugins/catalog.md`).

A catalog is a JSON index a community or a team publishes over https;
Phantom reads only the catalogs the user adds. Each entry names a
plugin release and everything needed to judge it before installing:
its license, where its source lives, who publishes it and how to report
a security problem, the permissions it asks for, and the package's
address with its SHA-256 and, when signed, its signature. Installing
from a catalog downloads the package and refuses it unless its digest
is the one the catalog published; the signature is then checked against
the user's trusted publishers like any other install.
"""

import re

from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from app.core.plugins.manifest import PLUGIN_ID, SEMVER, Permission


CATALOG_VERSION = 1
MAX_INDEX = 1_048_576
MAX_ENTRIES = 500
DIGEST = re.compile(r'^[0-9a-f]{64}$')


class CatalogError(ValueError):
    """
    The catalog cannot be used; the message says why.
    """


class Entry(BaseModel):
    """
    One plugin release in a catalog.
    """

    model_config = ConfigDict(extra='ignore', frozen=True)

    id:          str
    name:        str = Field(min_length=1, max_length=80)
    version:     str
    description: str = Field(default='', max_length=500)
    license:     str = Field(min_length=1, max_length=60)
    source:      str = Field(max_length=300)
    publisher:   str = Field(min_length=1, max_length=80)
    security:    str = Field(min_length=3, max_length=300)
    permissions: List[Permission] = Field(default_factory=list)
    package:     str = Field(max_length=500)
    sha256:      str
    signature:   Optional[str] = Field(default=None, max_length=200)

    @field_validator('id')
    @classmethod
    def check_id(cls, value: str) -> str:
        if not PLUGIN_ID.match(value):
            raise ValueError('a plugin id')

        return value

    @field_validator('version')
    @classmethod
    def check_version(cls, value: str) -> str:
        if not SEMVER.match(value):
            raise ValueError('MAJOR.MINOR.PATCH')

        return value

    @field_validator('source', 'package')
    @classmethod
    def check_https(cls, value: str) -> str:
        if not value.startswith('https://'):
            raise ValueError('an https:// address')

        return value

    @field_validator('sha256')
    @classmethod
    def check_digest(cls, value: str) -> str:
        if not DIGEST.match(value.lower()):
            raise ValueError('64 hex characters')

        return value.lower()


class Index(BaseModel):
    """
    A catalog document.
    """

    model_config = ConfigDict(extra='ignore', frozen=True)

    catalog: int
    name:    str = Field(min_length=1, max_length=80)
    plugins: List[Entry] = Field(default_factory=list, max_length=MAX_ENTRIES)

    @field_validator('catalog')
    @classmethod
    def check_version(cls, value: int) -> int:
        if value != CATALOG_VERSION:
            raise ValueError(f'this Phantom reads catalog format {CATALOG_VERSION}')

        return value


def read_index(data: bytes) -> Index:
    """
    A catalog document, validated.

    Raises:
        CatalogError: Too large, not JSON, or not a catalog.
    """

    if len(data) > MAX_INDEX:
        raise CatalogError('A catalog is at most 1 MiB')

    try:
        return Index.model_validate_json(data)

    except ValidationError as error:
        first = error.errors()[0]
        where = '.'.join(str(part) for part in first.get('loc', ()))

        raise CatalogError(f'Not a plugin catalog: {where}: {first.get("msg")}') from None
