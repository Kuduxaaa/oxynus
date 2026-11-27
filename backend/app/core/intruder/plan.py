"""
An attack compiled from its stored configuration.

`build_plan` validates everything that can be validated without the
database (template, sources, processing, matchers, options, which set
feeds which position) and raises `PlanError` naming the first problem.
A draft may still be incomplete: positions without a payload set are
listed by `AttackPlan.problems`, and an attack cannot start while there
are any.

Payload sets are keyed by the position they feed, or `*` for the shared
set that feeds every position without one of its own. A battering ram
uses one set for every position: the shared set, or else the set of
position 1.
"""

from dataclasses import dataclass
from typing import Any, Dict, Iterator, List, Mapping, Optional, Sequence, Tuple

from app.core.intruder.matchers import Matcher, MatcherError, compile_matchers
from app.core.intruder.options import OptionsError, RunOptions, build_options
from app.core.intruder.processing import Step, StepError, compile_steps
from app.core.intruder.request import Endpoint
from app.core.intruder.sources import CollectionSource, Source, SourceError, build_source
from app.core.intruder.strategies import STRATEGIES, Request, plan as strategy_plan, total as strategy_total
from app.core.intruder.template import Template, TemplateError, parse_template


SHARED = '*'


class PlanError(ValueError):
    """
    Raised when a stored configuration is not acceptable.

    Attributes:
        field: Path of the offending value, e.g. `payload_sets[0].source.step`.
        message: Human readable explanation.
    """

    def __init__(self, field: str, message: str):
        super().__init__(f'{field}: {message}')

        self.field = field
        self.message = message


@dataclass(frozen=True)
class PayloadSet:
    """
    A compiled payload set.

    Attributes:
        key: Position name, or `*` for the shared set.
        source: Where values come from.
        steps: Processing steps.
    """

    key:    str
    source: Source
    steps:  Tuple[Step, ...]


@dataclass(frozen=True)
class AttackPlan:
    """
    A compiled attack.

    Attributes:
        template: Parsed template.
        endpoint: Default destination.
        strategy: Strategy name.
        sets: Payload sets by key.
        set_for: Set key of each position that has one.
        matchers: Compiled matchers.
        options: Run options.
        unused: Keys of sets that feed no position.
    """

    template: Template
    endpoint: Endpoint
    strategy: str
    sets:     Dict[str, PayloadSet]
    set_for:  Dict[str, str]
    matchers: Tuple[Matcher, ...]
    options:  RunOptions
    unused:   Tuple[str, ...] = ()

    @property
    def positions(self) -> Tuple[str, ...]:
        """
        Position names in order.
        """

        return self.template.names

    def collection_ids(self) -> List[int]:
        """
        Collections the sets read, without duplicates.
        """

        found: List[int] = []

        for payload_set in self.sets.values():
            if isinstance(payload_set.source, CollectionSource) and payload_set.source.collection_id not in found:
                found.append(payload_set.source.collection_id)

        return found

    def counts(self, collection_sizes: Mapping[int, int]) -> Dict[str, int]:
        """
        Size of every set.

        Args:
            collection_sizes: Item count of each collection.

        Returns:
            {set key: number of values}.
        """

        found: Dict[str, int] = {}

        for key, payload_set in self.sets.items():
            source = payload_set.source
            found[key] = collection_sizes.get(source.collection_id, 0) if isinstance(source, CollectionSource) else source.count

        return found

    def problems(self) -> List[str]:
        """
        What stops the attack from starting.
        """

        if not self.positions:
            return ['The template has no positions; mark at least one with §...§']

        return [f'Position {name} has no payload set' for name in self.positions if name not in self.set_for]

    def total(self, counts: Mapping[str, int]) -> int:
        """
        Exact number of requests; 0 while there are problems.
        """

        if self.problems():
            return 0

        return strategy_total(self.strategy, self.positions, self.set_for, counts)

    def requests(self, counts: Mapping[str, int], start: int = 0) -> Iterator[Request]:
        """
        The requests from an index on, generated lazily.
        """

        return strategy_plan(self.strategy, self.positions, self.set_for, counts, start)


def compile_sets(specs: Sequence[Mapping[str, Any]], positions: Sequence[str]) -> Dict[str, PayloadSet]:
    """
    Compile payload set specs.

    Raises:
        PlanError: A set names an unknown position, two sets feed the same
            position, or a source or step is invalid.
    """

    sets: Dict[str, PayloadSet] = {}

    for index, spec in enumerate(specs):
        position = spec.get('position')
        key = SHARED if position in (None, '', SHARED) else str(position)
        path = f'payload_sets[{index}]'

        if key != SHARED and key not in positions:
            raise PlanError(f'{path}.position', f'the template has no position {key}')

        if key in sets:
            raise PlanError(f'{path}.position', 'two payload sets feed the same position' if key != SHARED else 'only one shared payload set is allowed')

        try:
            source = build_source(spec.get('source') or {})

        except SourceError as error:
            raise PlanError(f'{path}.source.{error.field}', error.message) from error

        try:
            steps = compile_steps(spec.get('processing'))

        except StepError as error:
            raise PlanError(f'{path}.processing[{error.index}].{error.field}', error.message) from error

        sets[key] = PayloadSet(key, source, steps)

    return sets


def assign(strategy: str, positions: Sequence[str], sets: Mapping[str, PayloadSet]) -> Tuple[Dict[str, str], Tuple[str, ...]]:
    """
    Decide which set feeds each position.

    Returns:
        ({position: set key}, keys of unused sets).
    """

    set_for: Dict[str, str] = {}

    if strategy == 'battering_ram':
        key: Optional[str] = SHARED if SHARED in sets else (positions[0] if positions and positions[0] in sets else None)

        if key is not None:
            set_for = {name: key for name in positions}

    else:
        for name in positions:
            if name in sets:
                set_for[name] = name

            elif SHARED in sets:
                set_for[name] = SHARED

    used = set(set_for.values())

    return set_for, tuple(key for key in sets if key not in used)


def build_plan(config: Mapping[str, Any]) -> AttackPlan:
    """
    Compile a stored configuration.

    Args:
        config: `{scheme, host, port, template, strategy, payload_sets,
            matchers, options}`.

    Returns:
        The plan.

    Raises:
        PlanError: Naming the first problem.
    """

    strategy = config.get('strategy', 'sniper')

    if strategy not in STRATEGIES:
        raise PlanError('strategy', f'must be one of {", ".join(STRATEGIES)}')

    try:
        template = parse_template(config.get('template') or '')

    except TemplateError as error:
        raise PlanError('template', str(error)) from error

    sets = compile_sets(config.get('payload_sets') or [], template.names)
    set_for, unused = assign(strategy, template.names, sets)

    try:
        matchers = compile_matchers(config.get('matchers'))

    except MatcherError as error:
        raise PlanError(f'matchers[{error.index}].{error.field}', error.message) from error

    try:
        options = build_options(config.get('options') or {})

    except OptionsError as error:
        raise PlanError(f'options.{error.field}', error.message) from error

    endpoint = Endpoint(str(config.get('scheme', 'https')), str(config.get('host', '')).lower(), int(config.get('port') or 0))

    return AttackPlan(template, endpoint, strategy, sets, set_for, matchers, options, unused)
