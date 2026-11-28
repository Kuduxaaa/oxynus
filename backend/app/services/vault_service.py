"""
Vault use cases.

An agent changes a vault's scope only with the `vault_meta.update`
grant (`docs/agents/permissions.md`); without it the scope is read only.
"""

import ipaddress

from typing import List

from app.core.agents.context import require
from app.core.agents.permissions import Action, Resource
from app.core.exceptions import NotFoundError
from app.models import Vault
from app.repositories import ProxyFlowRepository, VaultRepository, rescope_assets
from app.schemas.vault import VaultCreate, VaultRead, VaultStats, VaultUpdate
from app.services.base import BaseService


def default_scope(target_domain: str) -> dict:
    """
    Scope rules used when a vault is created without explicit rules.

    Args:
        target_domain: Primary domain of the program.

    Returns:
        Rules covering the domain and all of its subdomains, or only the
        address itself when the primary domain is an IP address.
    """

    domain = target_domain.lower().removeprefix('*.')

    try:
        ipaddress.ip_address(domain)

    except ValueError:
        return {'in': [domain, f'*.{domain}'], 'out': []}

    return {'in': [domain], 'out': []}


class VaultService(BaseService):
    """
    Create, read, update and delete vaults.
    """

    @property
    def vaults(self) -> VaultRepository:
        """
        Vault repository bound to this unit of work.
        """

        return VaultRepository(self.session)

    async def get(self, vault_id: int) -> Vault:
        """
        Fetch a vault or fail.

        Args:
            vault_id: Vault primary key.

        Returns:
            The vault.

        Raises:
            NotFoundError: If the vault does not exist.
        """

        vault = await self.vaults.get(vault_id)

        if vault is None:
            raise NotFoundError('Vault', vault_id)

        return vault

    async def read(self, vault: Vault) -> VaultRead:
        """
        Serialise a vault together with its statistics.

        Args:
            vault: Vault entity.

        Returns:
            API representation.
        """

        stats = await self.vaults.statistics(vault.id)

        return VaultRead.model_validate(vault).model_copy(update={'stats': VaultStats(**stats)})

    async def list(self) -> List[VaultRead]:
        """
        List all vaults with statistics.

        Returns:
            Vaults ordered by name.
        """

        return [await self.read(vault) for vault in await self.vaults.list_ordered()]

    async def create(self, payload: VaultCreate) -> VaultRead:
        """
        Create a vault.

        Args:
            payload: Validated input.

        Returns:
            The created vault.

        Raises:
            PermissionDeniedError: An agent without `vault_meta.create`.
        """

        require(Resource.VAULT_META, Action.CREATE)

        rules = payload.scope_rules.to_rules() if payload.scope_rules else default_scope(payload.target_domain)

        vault = await self.vaults.create({
            'name':          payload.name,
            'platform':      payload.platform,
            'target_domain': payload.target_domain,
            'program_url':   str(payload.program_url) if payload.program_url else None,
            'scope_rules':   rules,
        })

        await self.commit()

        result = await self.read(vault)
        await self.announce('vault.created', result.model_dump(mode='json'))

        return result

    async def update(self, vault_id: int, payload: VaultUpdate) -> VaultRead:
        """
        Update a vault.

        Args:
            vault_id: Vault primary key.
            payload: Fields to change.

        Returns:
            The updated vault.

        Raises:
            PermissionDeniedError: An agent without `vault_meta.update` on
                the vault.
        """

        require(Resource.VAULT_META, Action.UPDATE, vault_id)

        vault = await self.get(vault_id)
        changes = payload.model_dump(exclude_unset=True, exclude={'scope_rules', 'program_url'})

        if 'program_url' in payload.model_fields_set:
            changes['program_url'] = str(payload.program_url) if payload.program_url else None

        if payload.scope_rules is not None:
            changes['scope_rules'] = payload.scope_rules.to_rules()

        await self.vaults.update(vault, changes)

        rescoped = await self.rescope_history(vault) if 'scope_rules' in changes else 0
        assets = await rescope_assets(self.session, vault.id, vault.scope) if 'scope_rules' in changes else []

        await self.commit()

        result = await self.read(vault)
        await self.announce('vault.updated', result.model_dump(mode='json'))

        if rescoped:
            await self.announce('proxy.rescoped', {'vault_id': vault_id, 'changed': rescoped}, vault_id=vault_id)

        if assets:
            await self.announce('asset.updated', {'action': 'scoped', 'vault_id': vault_id, 'count': len(assets), 'ids': [asset_id for asset_id, _old, _new in assets[:100]]}, vault_id=vault_id)

        return result

    async def rescope_history(self, vault: Vault) -> int:
        """
        Re-flag stored history against the vault's current scope, in the
        same transaction as the scope change.

        Scope depends only on the host, so each distinct host is checked
        once and flows are updated in bulk.

        Args:
            vault: Vault with its new scope rules.

        Returns:
            Number of flows whose in-scope flag changed.
        """

        flows = ProxyFlowRepository(self.session)
        hosts = await flows.distinct_hosts(vault.id)
        scope = vault.scope

        inside = [host for host in hosts if scope.allows(f'http://[{host}]/' if ':' in host else host)]
        chosen = set(inside)
        outside = [host for host in hosts if host not in chosen]

        return await flows.set_in_scope(vault.id, inside, True) + await flows.set_in_scope(vault.id, outside, False)

    async def delete(self, vault_id: int) -> None:
        """
        Delete a vault and everything that belongs to it, including its
        tags, annotations and saved views (ON DELETE CASCADE, same
        statement).

        Args:
            vault_id: Vault primary key.

        Raises:
            PermissionDeniedError: An agent without `vault_meta.delete` on
                the vault.
        """

        require(Resource.VAULT_META, Action.DELETE, vault_id)

        vault = await self.get(vault_id)

        await self.vaults.delete(vault)
        await self.commit()

        await self.announce('vault.deleted', {'id': vault_id})
