"""
The access decision made before every MCP capability
(`docs/agents/permissions.md`, "Enforcement").

Every tool and resource declares a `Requirement`: the resource and action
it needs and where its vault comes from:

- `argument`: the call's `vault_id` (no vault when it is absent or null);
- `proxy`: the vault the live proxy captures into (intercept, proxy stop);
- `all`: a workstation-wide change that needs a token permitted on every
  vault (a new vault, the proxy listener, intercept rules);
- `none`: workstation information that belongs to no vault.

Payload collections without a vault are the global library: changing it
needs `payloads_global`, reading it needs `payloads.read`. Global
collections reached from a vault are checked again in the payload
services, which know a collection's owner.
"""

from dataclasses import dataclass
from typing import Any, Dict, Literal, Mapping, Optional, Tuple

from app.core.agents.permissions import Action, Resource
from app.core.agents.principal import Principal
from app.core.exceptions import AuthenticationError
from app.runtime.container import Container


VaultSource = Literal['argument', 'proxy', 'all', 'none']

REF_LIMIT = 20


@dataclass(frozen=True)
class Requirement:
    """
    What one capability needs.

    Attributes:
        resource: Resource touched.
        action: Action performed.
        vault: Where the vault of the call comes from.
    """

    resource: Resource
    action:   Action
    vault:    VaultSource = 'argument'

    @property
    def label(self) -> str:
        """
        `resource.action`, as shown in tool metadata and the parity matrix.
        """

        suffix = '' if self.vault == 'argument' else f' ({self.vault})'

        return f'{self.resource.value}.{self.action.value}{suffix}'

    def effective(self, vault_id: Optional[int]) -> Tuple[Resource, Action]:
        """
        The grant actually checked: writes to the global payload library
        need `payloads_global`.
        """

        if self.resource == Resource.PAYLOADS and vault_id is None and self.action != Action.READ:
            return Resource.PAYLOADS_GLOBAL, self.action

        return self.resource, self.action


def requirement(requires: Optional[Tuple[Resource, Action]], vault: VaultSource) -> Requirement:
    """
    Build a requirement; every capability must declare one.

    Raises:
        TypeError: `requires` is missing or not (Resource, Action).
    """

    if not requires or len(requires) != 2 or not isinstance(requires[0], Resource) or not isinstance(requires[1], Action):
        raise TypeError('Every MCP capability must declare requires=(Resource, Action)')

    return Requirement(requires[0], requires[1], vault)


def call_vault(requirement: Requirement, arguments: Mapping[str, Any], container: Container) -> Optional[int]:
    """
    The vault a call touches.
    """

    if requirement.vault == 'proxy':
        return container.proxy.status().vault_id

    if requirement.vault != 'argument':
        return None

    value = arguments.get('vault_id')

    if isinstance(value, str) and value.isdigit():
        return int(value)

    return value if isinstance(value, int) else None


def authorize(principal: Optional[Principal], requirement: Requirement, arguments: Mapping[str, Any], container: Container) -> Optional[int]:
    """
    Decide one call.

    Args:
        principal: Principal of the call (None: not authenticated).
        requirement: What the capability needs.
        arguments: Call arguments.
        container: Runtime container (proxy vault).

    Returns:
        The vault the call touches.

    Raises:
        AuthenticationError: No principal (fail closed).
        PermissionDeniedError: The vault or grant is missing.
    """

    if principal is None:
        raise AuthenticationError('This call is not authenticated')

    vault_id = call_vault(requirement, arguments, container)
    resource, action = requirement.effective(vault_id)

    if requirement.vault == 'all':
        principal.require_all_vaults(resource, action)

    principal.check(resource, action, vault_id)

    return vault_id


def object_refs(arguments: Mapping[str, Any]) -> Dict[str, Any]:
    """
    The ids of the objects a call names, for the audit trail: `*_id`
    and `*_ids` arguments only, never other arguments or content.
    """

    refs: Dict[str, Any] = {}

    for key, value in arguments.items():
        if key == 'vault_id':
            continue

        if key.endswith('_id') and isinstance(value, (int, str)) and not isinstance(value, bool):
            refs[key] = value if isinstance(value, int) else str(value)[:64]

        elif key.endswith('_ids') and isinstance(value, (list, tuple)):
            refs[key] = [item for item in value if isinstance(item, int)][:REF_LIMIT]

    return refs
