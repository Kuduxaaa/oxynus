"""
Queries of the skill registry: skills by scope and id, their versions,
per-vault switches and usage records.
"""

from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from sqlalchemy import delete, func, or_, select

from app.models import Skill, SkillUsage, SkillVaultSetting, SkillVersion
from app.repositories.base import BaseRepository


def scope_key(scope: str, vault_id: Optional[int]) -> str:
    """
    The unique key of a scope: `builtin`, `global` or `vault:<id>`.
    """

    return f'vault:{vault_id}' if scope == 'vault' else scope


class SkillRepository(BaseRepository[Skill]):
    """
    Skills with their current version.
    """

    model = Skill

    async def find(self, scope: str, vault_id: Optional[int], slug: str) -> Optional[Skill]:
        """
        One skill of a scope by id.
        """

        query = select(Skill).where(Skill.scope_key == scope_key(scope, vault_id), Skill.slug == slug)

        return (await self.session.execute(query)).scalar_one_or_none()

    async def visible(self, vault_id: Optional[int]) -> List[Tuple[Skill, SkillVersion]]:
        """
        Built-in and global skills, plus the vault's own when a vault is
        given, each with its current version.
        """

        keys = ['builtin', 'global'] + ([scope_key('vault', vault_id)] if vault_id is not None else [])
        query = (
            select(Skill, SkillVersion)
            .join(SkillVersion, (SkillVersion.skill_id == Skill.id) & (SkillVersion.number == Skill.current_number))
            .where(Skill.scope_key.in_(keys))
            .order_by(Skill.slug, Skill.id)
        )

        return [(skill, version) for skill, version in (await self.session.execute(query)).all()]

    async def by_slugs(self, vault_id: Optional[int], slugs: Iterable[str]) -> List[Tuple[Skill, SkillVersion]]:
        """
        Visible skills with one of these ids, every scope.
        """

        wanted = set(slugs)

        return [(skill, version) for skill, version in await self.visible(vault_id) if skill.slug in wanted]

    async def builtin_slugs(self) -> Dict[str, Skill]:
        """
        Every built-in skill by id.
        """

        rows = await self.list(Skill.scope_key == 'builtin')

        return {row.slug: row for row in rows}


class SkillVersionRepository(BaseRepository[SkillVersion]):
    """
    Immutable versions of skills.
    """

    model = SkillVersion

    async def number(self, skill_id: int, number: int) -> Optional[SkillVersion]:
        """
        One version by number.
        """

        query = select(SkillVersion).where(SkillVersion.skill_id == skill_id, SkillVersion.number == number)

        return (await self.session.execute(query)).scalar_one_or_none()

    async def history(self, skill_id: int) -> List[SkillVersion]:
        """
        Every version, newest first.
        """

        return await self.list(SkillVersion.skill_id == skill_id, order_by=(SkillVersion.number.desc(),))

    async def latest_number(self, skill_id: int) -> int:
        """
        The highest version number, 0 when there is none.
        """

        query = select(func.max(SkillVersion.number)).where(SkillVersion.skill_id == skill_id)

        return (await self.session.execute(query)).scalar() or 0


class SkillVaultSettingRepository(BaseRepository[SkillVaultSetting]):
    """
    Built-in and global skills switched for one vault.
    """

    model = SkillVaultSetting

    async def of_vault(self, vault_id: int) -> Dict[int, bool]:
        """
        Switches of a vault by skill row id.
        """

        rows = await self.list(SkillVaultSetting.vault_id == vault_id)

        return {row.skill_id: bool(row.enabled) for row in rows}

    async def put(self, vault_id: int, skill_id: int, enabled: bool) -> None:
        """
        Set the switch of one skill in a vault.
        """

        found = await self.session.get(SkillVaultSetting, (vault_id, skill_id))

        if found is None:
            self.session.add(SkillVaultSetting(vault_id=vault_id, skill_id=skill_id, enabled=enabled))

        else:
            found.enabled = enabled

        await self.session.flush()

    async def clear(self, skill_id: int) -> None:
        """
        Remove every vault switch of a skill.
        """

        await self.session.execute(delete(SkillVaultSetting).where(SkillVaultSetting.skill_id == skill_id))


class SkillUsageRepository(BaseRepository[SkillUsage]):
    """
    Skill parts received by conversations.
    """

    model = SkillUsage

    async def of_conversation(self, conversation_id: int, limit: int = 200) -> List[SkillUsage]:
        """
        A conversation's usage, oldest first.
        """

        return await self.list(SkillUsage.conversation_id == conversation_id, order_by=(SkillUsage.id,), limit=limit)

    async def tokens_of(self, conversation_id: int) -> int:
        """
        Tokens of skill text a conversation has received.
        """

        query = select(func.coalesce(func.sum(SkillUsage.tokens), 0)).where(SkillUsage.conversation_id == conversation_id)

        return int((await self.session.execute(query)).scalar() or 0)

    async def of_vault(self, vault_id: int, conversation_ids: Optional[Sequence[int]] = None, limit: int = 200) -> List[SkillUsage]:
        """
        Usage of a vault's conversations, newest first.
        """

        conditions = [SkillUsage.vault_id == vault_id]

        if conversation_ids:
            conditions.append(or_(*(SkillUsage.conversation_id == item for item in conversation_ids)))

        return await self.list(*conditions, order_by=(SkillUsage.id.desc(),), limit=limit)
