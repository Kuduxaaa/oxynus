"""
Attack estimates and quotas.

`estimate` reports what an attack would send before it starts: the exact
number of requests, each position with its set and set size, warnings,
and the problems and quota excesses that stop it from starting. Start
runs the same checks (`blocking`), so the estimate and the refusal never
disagree.

Quotas (`app.core.intruder.limits`): an attack sends at most 100,000
requests, or 10,000 at no more than 10 requests per second when an
agent starts it.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Mapping

from app.core.intruder.limits import AGENT_MAX_RATE, AGENT_MAX_REQUESTS, MAX_REQUESTS
from app.core.intruder.plan import AttackPlan
from app.core.intruder.sources import CollectionSource


@dataclass(frozen=True)
class Quota:
    """
    Limits that apply to whoever starts the attack.

    Attributes:
        max_requests: Requests per attack.
        max_rate: Requests per second, or None for the option range.
        agent: The quota is the agent quota.
    """

    max_requests: int
    max_rate:     float | None
    agent:        bool

    @classmethod
    def for_actor(cls, agent: bool) -> 'Quota':
        """
        The user or the agent quota.
        """

        return cls(AGENT_MAX_REQUESTS, AGENT_MAX_RATE, True) if agent else cls(MAX_REQUESTS, None, False)


@dataclass(frozen=True)
class Estimate:
    """
    What an attack would send.

    Attributes:
        total: Requests.
        positions: [{name, base, set, count}].
        sets: [{key, kind, count, steps, collection_id}].
        warnings: Things worth knowing.
        problems: Things that stop the attack from starting.
        seconds: Least run time at the configured rate.
        quota: The quota that applies.
    """

    total:     int
    positions: List[Dict[str, Any]]
    sets:      List[Dict[str, Any]]
    warnings:  List[str] = field(default_factory=list)
    problems:  List[str] = field(default_factory=list)
    seconds:   float = 0.0
    quota:     Quota = Quota(MAX_REQUESTS, None, False)


def blocking(plan: AttackPlan, total: int, quota: Quota) -> List[str]:
    """
    Problems and quota excesses that stop an attack from starting.
    """

    found = list(plan.problems())

    if not found and total == 0:
        found.append('The attack would send no requests: a payload set is empty')

    if total > quota.max_requests:
        who = 'an agent' if quota.agent else 'one attack'
        found.append(f'{total:,} requests is more than {who} may send ({quota.max_requests:,})')

    if quota.max_rate is not None and plan.options.rate > quota.max_rate:
        found.append(f'An agent may send at most {quota.max_rate:g} requests per second; lower the rate')

    return found


def estimate(plan: AttackPlan, counts: Mapping[str, int], quota: Quota) -> Estimate:
    """
    Estimate an attack.

    Args:
        plan: Compiled attack.
        counts: Size of every set.
        quota: The quota of whoever would start it.

    Returns:
        Estimate.
    """

    total = plan.total(counts)
    warnings: List[str] = []

    positions = [
        {'name': position.name, 'base': position.base, 'set': plan.set_for.get(position.name), 'count': counts.get(plan.set_for.get(position.name, ''), 0)}
        for position in plan.template.positions
    ]

    sets = [
        {
            'key':           key,
            'kind':          payload_set.source.kind,
            'count':         counts.get(key, 0),
            'steps':         [step.op for step in payload_set.steps],
            'collection_id': payload_set.source.collection_id if isinstance(payload_set.source, CollectionSource) else None,
        }
        for key, payload_set in plan.sets.items()
    ]

    for key in plan.unused:
        warnings.append(f'Payload set {key} feeds no position and is ignored')

    for item in sets:
        if item['count'] == 0:
            warnings.append(f'Payload set {item["key"]} is empty')

    used = sorted({counts.get(key, 0) for key in plan.set_for.values()})

    if plan.strategy == 'pitchfork' and len(used) > 1:
        warnings.append(f'The sets differ in size; pitchfork stops after the shortest ({used[0]:,})')

    return Estimate(
        total     = total,
        positions = positions,
        sets      = sets,
        warnings  = warnings,
        problems  = blocking(plan, total, quota),
        seconds   = round(total / plan.options.rate, 1) if total else 0.0,
        quota     = quota,
    )
