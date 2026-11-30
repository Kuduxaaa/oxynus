"""
Provider-neutral bounty types and the adapter contract.

Engagement states are kept distinct, never folded into a boolean: a
program can be open, paused, closed or unavailable to submissions, and
public, private or invited. Each scope item keeps whether it is in scope
for submissions and whether it is eligible for a bounty, separately, with
the provider's own wording.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Protocol, Tuple


VISIBILITY = ('public', 'private', 'invited', 'unknown')

SUBMISSIONS = ('open', 'paused', 'closed', 'unknown')

CAPABILITIES = ('account', 'programs', 'program_details', 'scopes', 'reports')


class ProviderError(Exception):
    """
    A provider call that failed, with a stable code: `auth_failed`
    (credentials refused), `forbidden` (the account may not read this),
    `not_found`, `rate_limited`, `unavailable` (the platform or network
    failed), `bad_response` (one item could not be read), `token_expired`,
    `token_revoked`, `api_disabled`, `unverified` (identity not verified),
    `no_scope` (the token lacks a scope the call needs) or
    `api_changed` (answers no longer have the shape Phantom reads: the
    platform's API probably changed).
    """

    def __init__(self, code: str, message: str, status: Optional[int] = None):
        super().__init__(message)

        self.code = code
        self.status = status


REFUSALS = frozenset({'auth_failed', 'token_expired', 'token_revoked', 'api_disabled', 'unverified', 'forbidden'})
"""
Codes that mean the platform refused the account itself (credentials
invalid, expired or revoked, API disabled, identity not verified,
account banned), as opposed to one call failing.
"""


@dataclass(frozen=True)
class ProviderIdentity:
    """
    Who the credentials belong to.
    """

    username: str
    provider_id: Optional[str] = None


@dataclass(frozen=True)
class ProviderScope:
    """
    One structured scope item as the provider lists it.

    Attributes:
        provider_id: The provider's id of the item.
        asset_type: The provider's asset type (`URL`, `WILDCARD`, ...).
        identifier: The asset as written.
        in_scope: Whether submissions for it are accepted.
        bounty: Whether it is eligible for a bounty (None when unknown).
        instruction: The provider's instructions for it.
        max_severity: The highest severity accepted, when given.
    """

    provider_id:  str
    asset_type:   str
    identifier:   str
    in_scope:     bool
    bounty:       Optional[bool] = None
    instruction:  Optional[str] = None
    max_severity: Optional[str] = None
    updated_at:   Optional[str] = None

    def to_json(self) -> Dict[str, Any]:
        return {
            'provider_id': self.provider_id, 'asset_type': self.asset_type, 'identifier': self.identifier, 'in_scope': self.in_scope,
            'bounty': self.bounty, 'instruction': self.instruction, 'max_severity': self.max_severity, 'updated_at': self.updated_at,
        }


FACTS = ('triage_active', 'fast_payments', 'safe_harbor', 'open_scope', 'bounty_splitting', 'my_reports', 'my_valid_reports', 'my_earned')


@dataclass(frozen=True)
class ProviderProgram:
    """
    One program the account can see. `facts` holds what the directory
    filters and sorts by, under provider-neutral names (`FACTS`).
    """

    provider_id:     str
    handle:          str
    name:            str
    url:             str
    visibility:      str = 'unknown'
    submissions:     str = 'unknown'
    offers_bounties: Optional[bool] = None
    currency:        Optional[str] = None
    policy:          Optional[str] = None
    started_at:      Optional[str] = None
    facts:           Dict[str, Any] = field(default_factory=dict)
    raw:             Dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ProviderReport:
    """
    One of the researcher's reports on the platform. `state` is the
    platform's own value, kept as given (never mapped onto Phantom's
    finding states, so nothing unknown is lost).
    """

    provider_id:    str
    title:          str
    state:          str
    url:            str
    program_handle: Optional[str] = None
    severity:       Optional[str] = None
    created_at:     Optional[str] = None
    closed_at:      Optional[str] = None
    raw:            Dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ProgramPage:
    programs: Tuple[ProviderProgram, ...]
    next_page: Optional[str] = None


class BountyProvider(Protocol):
    """
    What an adapter offers. Every call is read-only.
    """

    name: str
    capabilities: Tuple[str, ...]

    async def identity(self) -> ProviderIdentity: ...

    async def programs(self, page: Optional[str] = None) -> ProgramPage: ...

    async def program(self, handle: str) -> ProviderProgram: ...

    async def scopes(self, handle: str) -> List[ProviderScope]: ...

    async def reports(self) -> List['ProviderReport']: ...

    async def close(self) -> None: ...


def parse_time(value: Any) -> Optional[datetime]:
    if not value:
        return None

    try:
        return datetime.fromisoformat(str(value).replace('Z', '+00:00'))
    except ValueError:
        return None
