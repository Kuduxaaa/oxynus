"""
Agent registry queries.
"""

from typing import List, Optional

from sqlalchemy import select

from app.models import Agent
from app.repositories.base import BaseRepository


class AgentRepository(BaseRepository[Agent]):
    """
    Data access for agents.
    """

    model = Agent

    async def by_public_id(self, public_id: str) -> Optional[Agent]:
        """
        The agent with a public id.
        """

        return (await self.session.execute(select(Agent).where(Agent.public_id == public_id))).scalar_one_or_none()

    async def keyed(self, token_id: int, client_key: str) -> Optional[Agent]:
        """
        The agent of a token and client name.
        """

        query = select(Agent).where(Agent.token_id == token_id, Agent.client_key == client_key)

        return (await self.session.execute(query)).scalar_one_or_none()

    async def latest_of(self, token_id: int) -> Optional[Agent]:
        """
        The token's agent seen most recently.
        """

        query = (
            select(Agent)
            .where(Agent.token_id == token_id)
            .order_by(Agent.last_seen_at.desc().nulls_last(), Agent.id.desc())
            .limit(1)
        )

        return (await self.session.execute(query)).scalar_one_or_none()

    async def of_token(self, token_id: int) -> List[Agent]:
        """
        Every agent of a token.
        """

        return await self.list(Agent.token_id == token_id, order_by=(Agent.id,))

    async def recent_first(self) -> List[Agent]:
        """
        Every agent, most recently seen first.
        """

        return await self.all(select(Agent).order_by(Agent.last_seen_at.desc().nulls_last(), Agent.id.desc()))
