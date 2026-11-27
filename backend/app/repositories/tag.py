"""
Tag queries.
"""

from typing import Dict, Iterable, List, Optional, Set

from sqlalchemy import func, select

from app.models import Tag, annotation_tags
from app.repositories.base import BaseRepository


class TagRepository(BaseRepository[Tag]):
    """
    Data access for vault tags.
    """

    model = Tag

    async def list_for_vault(self, vault_id: int) -> List[Tag]:
        """
        A vault's tags by name.

        Args:
            vault_id: Owning vault.

        Returns:
            Tags.
        """

        return await self.list(Tag.vault_id == vault_id, order_by=(func.lower(Tag.name), Tag.id))

    async def usage(self, tag_ids: Iterable[int]) -> Dict[int, int]:
        """
        How many annotations carry each tag.

        Args:
            tag_ids: Tag primary keys.

        Returns:
            Counts by tag id; unused tags are missing.
        """

        ids = sorted(set(tag_ids))

        if not ids:
            return {}

        result = await self.session.execute(
            select(annotation_tags.c.tag_id, func.count())
            .where(annotation_tags.c.tag_id.in_(ids))
            .group_by(annotation_tags.c.tag_id)
        )

        return {tag_id: int(count) for tag_id, count in result.all()}

    async def of_vault(self, vault_id: int, tag_ids: Iterable[int]) -> List[Tag]:
        """
        The tags among the given ids that belong to a vault.

        Args:
            vault_id: Owning vault.
            tag_ids: Candidate tag ids.

        Returns:
            Matching tags, by id.
        """

        ids = sorted(set(tag_ids))

        if not ids:
            return []

        return await self.list(Tag.vault_id == vault_id, Tag.id.in_(ids), order_by=(Tag.id,))

    async def ids_of_vault(self, vault_id: int, tag_ids: Iterable[int]) -> Set[int]:
        """
        The ids among the given ones that are tags of a vault.
        """

        return {tag.id for tag in await self.of_vault(vault_id, tag_ids)}

    async def name_taken(self, vault_id: int, name: str, exclude_id: Optional[int] = None) -> bool:
        """
        Whether a vault already has a tag of this name (case-insensitive).

        Args:
            vault_id: Owning vault.
            name: Candidate name.
            exclude_id: Tag being renamed.

        Returns:
            True when another tag uses the name.
        """

        conditions = [Tag.vault_id == vault_id, func.lower(Tag.name) == name.lower()]

        if exclude_id is not None:
            conditions.append(Tag.id != exclude_id)

        return await self.count(*conditions) > 0

    async def count_for_vault(self, vault_id: int) -> int:
        """
        Number of tags of a vault.
        """

        return await self.count(Tag.vault_id == vault_id)
