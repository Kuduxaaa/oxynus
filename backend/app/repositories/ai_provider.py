"""
Model provider, usage and encrypted configuration queries.
"""

from datetime import datetime
from typing import Dict, List, Optional, Tuple

from sqlalchemy import case, func, select

from app.models import AiProvider, AiUsage, SystemConfig
from app.repositories.base import BaseRepository


class AiProviderRepository(BaseRepository[AiProvider]):
    """
    Data access for providers.
    """

    model = AiProvider

    async def ordered(self) -> List[AiProvider]:
        """
        Every provider, oldest first.
        """

        return await self.all(select(AiProvider).order_by(AiProvider.id))

    async def of_agent(self, agent_id: int) -> Optional[AiProvider]:
        """
        The provider behind a registry agent.
        """

        return (await self.session.execute(select(AiProvider).where(AiProvider.agent_id == agent_id))).scalar_one_or_none()


class AiUsageRepository(BaseRepository[AiUsage]):
    """
    Data access for usage rows.
    """

    model = AiUsage

    async def tokens(self, provider_id: Optional[int] = None, conversation_id: Optional[int] = None, since: Optional[datetime] = None) -> int:
        """
        Input plus output tokens matching the filters.
        """

        query = select(func.coalesce(func.sum(AiUsage.input_tokens + AiUsage.output_tokens), 0))

        if provider_id is not None:
            query = query.where(AiUsage.provider_id == provider_id)

        if conversation_id is not None:
            query = query.where(AiUsage.conversation_id == conversation_id)

        if since is not None:
            query = query.where(AiUsage.created_at >= since)

        return int((await self.session.execute(query)).scalar_one())

    async def grouped(self, column: str, since: datetime, provider_id: Optional[int] = None, limit: int = 100) -> List[Tuple]:
        """
        Totals grouped by a column (`provider_id`, `conversation_id` or
        `day`): key, calls, input, output, estimated cost, unpriced calls.
        """

        key = func.date(AiUsage.created_at) if column == 'day' else getattr(AiUsage, column)

        query = (
            select(
                key,
                func.count(AiUsage.id),
                func.coalesce(func.sum(AiUsage.input_tokens), 0),
                func.coalesce(func.sum(AiUsage.output_tokens), 0),
                func.sum(AiUsage.estimated_cost),
                func.sum(case((AiUsage.estimated_cost.is_(None), 1), else_=0)),
            )
            .where(AiUsage.created_at >= since)
            .group_by(key)
            .order_by(key.desc())
            .limit(limit)
        )

        if provider_id is not None:
            query = query.where(AiUsage.provider_id == provider_id)

        rows = (await self.session.execute(query)).all()

        if column == 'day':
            return [(str(key), *values) for key, *values in rows]

        return list(rows)


class SystemConfigRepository(BaseRepository[SystemConfig]):
    """
    Data access for key/value configuration.
    """

    model = SystemConfig

    async def by_key(self, key: str) -> Optional[SystemConfig]:
        """
        The entry of a key.
        """

        return (await self.session.execute(select(SystemConfig).where(SystemConfig.key == key))).scalar_one_or_none()

    async def keys_in(self, group: str) -> Dict[str, bool]:
        """
        Keys of a group and whether each is encrypted (never values).
        """

        rows = await self.session.execute(select(SystemConfig.key, SystemConfig.is_encrypted).where(SystemConfig.group == group))

        return {key: bool(encrypted) for key, encrypted in rows}
