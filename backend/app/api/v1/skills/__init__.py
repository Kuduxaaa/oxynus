"""
Skill registry endpoints (`docs/design/skills-engine.md`).

`/skills` is the global library (built-in and global skills);
`/vaults/{vault_id}/skills` is a vault's view, where the vault's own
skills shadow the library's and library skills can be turned off for
that vault alone.
"""

from typing import Tuple

from fastapi import APIRouter

from app.api.v1.skills.routes import build
from app.services.skills import Library


def global_library() -> Library:
    """
    The global library.
    """

    return Library()


def vault_library(vault_id: int) -> Library:
    """
    A vault's view of the library.
    """

    return Library(vault_id)


routers: Tuple[APIRouter, ...] = (
    build('/skills', global_library),
    build('/vaults/{vault_id}/skills', vault_library),
)
