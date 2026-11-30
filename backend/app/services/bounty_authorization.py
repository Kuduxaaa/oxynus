"""
Withdrawn or stale authorization (`docs/guides/programs.md`).

When the platform stops confirming that a vault may be tested (its
program closes, stops being listed for the account, or the account
itself is refused), Phantom turns active testing off for the linked
vault, with the reason, instead of carrying on: the engagement gate then
refuses new scans, attacks, Repeater sends and replays, and
`vault.testing_suspended` lets the runtime stop the scans and attacks
already running (`runtime/suspensions.py`). Only the user turns testing
back on.
"""

from dataclasses import replace
from typing import Iterable, List, Tuple

from app.core.engagement import rules_from
from app.models import BountyProgram, Vault
from app.services.base import BaseService
from app.services.notifications import notify


SUSPENDED = 'vault.testing_suspended'

ENGAGEMENT = 'engagement.updated'


async def suspend_testing(service: BaseService, withdrawn: Iterable[Tuple[BountyProgram, str]]) -> List[int]:
    """
    Turn active testing off for the vaults of programs whose authorization
    was withdrawn; vaults already off are left as they are.

    Returns:
        The vaults suspended now.
    """

    suspended: List[int] = []

    for program, reason in withdrawn:
        if program.vault_id is None or program.vault_id in suspended:
            continue

        vault = await service.session.get(Vault, program.vault_id)

        if vault is None:
            continue

        rules = rules_from(vault.engagement)

        if not rules.active_testing:
            continue

        vault.engagement = replace(rules, active_testing=False, paused_reason=reason[:300]).to_json()
        vault.policy_version = (vault.policy_version or 1) + 1
        suspended.append(vault.id)

        await service.session.commit()
        await service.announce(ENGAGEMENT, {'vault_id': vault.id, 'suspended': True}, vault_id=vault.id)
        await service.announce(SUSPENDED, {'vault_id': vault.id, 'program_id': program.id, 'reason': reason}, vault_id=vault.id)
        await notify(
            service.session, service.bus, vault.id, 'testing_suspended',
            f'{vault.name}: active testing turned off',
            f'{reason} Running scans and attacks were stopped. Check the program, then turn active testing on again if you may still test it.',
            f'/programs?program={program.id}', f'suspended:{vault.id}',
        )

    return suspended
