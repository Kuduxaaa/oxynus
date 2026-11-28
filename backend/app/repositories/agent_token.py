"""
Personal access token queries, including the permitted-vault links.
"""

from typing import Dict, Iterable, List, Optional, Set

from sqlalchemy import delete, insert, select

from app.models import AgentToken, agent_token_vaults
from app.repositories.base import BaseRepository


class AgentTokenRepository(BaseRepository[AgentToken]):
    """
    Data access for tokens.
    """

    model = AgentToken

    async def by_lookup(self, lookup: str) -> Optional[AgentToken]:
        """
        The personal access token with a lookup, revoked or not (a
        provider's internal token never authenticates).
        """

        query = select(AgentToken).where(AgentToken.lookup == lookup, AgentToken.purpose == 'pat')

        return (await self.session.execute(query)).scalar_one_or_none()

    async def newest_first(self, purpose: Optional[str] = 'pat') -> List[AgentToken]:
        """
        Every token of a purpose (`pat` by default, None for all),
        active ones first, newest first.
        """

        query = select(AgentToken).order_by(AgentToken.revoked_at.is_not(None), AgentToken.id.desc())

        if purpose is not None:
            query = query.where(AgentToken.purpose == purpose)

        return await self.all(query)

    async def vaults_of(self, token_ids: Iterable[int]) -> Dict[int, List[int]]:
        """
        Permitted vault ids per token.
        """

        ids = list(token_ids)
        found: Dict[int, List[int]] = {token_id: [] for token_id in ids}

        if not ids:
            return found

        rows = await self.session.execute(
            select(agent_token_vaults.c.token_id, agent_token_vaults.c.vault_id)
            .where(agent_token_vaults.c.token_id.in_(ids))
            .order_by(agent_token_vaults.c.vault_id)
        )

        for token_id, vault_id in rows:
            found[token_id].append(vault_id)

        return found

    async def set_vaults(self, token_id: int, vault_ids: Set[int]) -> None:
        """
        Replace a token's permitted vaults.
        """

        await self.session.execute(delete(agent_token_vaults).where(agent_token_vaults.c.token_id == token_id))

        if vault_ids:
            await self.session.execute(
                insert(agent_token_vaults),
                [{'token_id': token_id, 'vault_id': vault_id} for vault_id in sorted(vault_ids)],
            )

        await self.session.flush()
