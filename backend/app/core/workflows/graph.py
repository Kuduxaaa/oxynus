"""
Checking a workflow definition (`docs/guides/workflows.md`).

A definition is an ordered list of steps; a step takes its inputs from
outputs of earlier steps (`"step_id.output"`), so a definition is always
acyclic and runs top to bottom. `problems` lists every mistake at once,
each with the step and field it concerns; a definition with problems is
saved but cannot run.
"""

import re

from typing import Any, Dict, List, Mapping, Optional, Sequence

from pydantic import ValidationError

from app.core.workflows.nodes import NODES


MAX_STEPS = 30

MAX_RETRIES = 3

STEP_ID = re.compile(r'^[a-z][a-z0-9_-]{0,31}$')

TRIGGERS = ('manual', 'schedule', 'event')

EVENTS = ('scan.completed', 'finding.created')

MIN_EVERY, MAX_EVERY = 15, 10_080


def problem(step: Optional[str], field: str, message: str) -> Dict[str, Any]:
    return {'step': step, 'field': field, 'message': message}


def check_triggers(triggers: Sequence[Mapping[str, Any]]) -> List[Dict[str, Any]]:
    found: List[Dict[str, Any]] = []

    for index, trigger in enumerate(triggers):
        kind = trigger.get('kind')
        field = f'triggers[{index}]'

        if kind not in TRIGGERS:
            found.append(problem(None, field, f'Unknown trigger {kind!r}'))
        elif kind == 'schedule':
            every = trigger.get('every_minutes')

            if not isinstance(every, int) or not MIN_EVERY <= every <= MAX_EVERY:
                found.append(problem(None, field, f'A schedule runs every {MIN_EVERY} to {MAX_EVERY} minutes'))
        elif kind == 'event' and trigger.get('event') not in EVENTS:
            found.append(problem(None, field, f'Events are {", ".join(EVENTS)}'))

    return found


def problems(steps: Sequence[Mapping[str, Any]], triggers: Sequence[Mapping[str, Any]] = ()) -> List[Dict[str, Any]]:
    """
    Every mistake in a definition; empty when it can run.
    """

    found = check_triggers(triggers)
    unattended = any(trigger.get('kind') in ('schedule', 'event') for trigger in triggers)

    if not steps:
        found.append(problem(None, 'steps', 'A workflow needs at least one step'))

    if len(steps) > MAX_STEPS:
        found.append(problem(None, 'steps', f'A workflow has at most {MAX_STEPS} steps'))

    outputs: Dict[str, Dict[str, str]] = {}

    for step in steps:
        ident = step.get('id')

        if not isinstance(ident, str) or not STEP_ID.match(ident):
            found.append(problem(ident if isinstance(ident, str) else None, 'id', 'Step ids are lowercase letters, digits, - and _, starting with a letter'))
            continue

        if ident in outputs:
            found.append(problem(ident, 'id', 'Step ids must be unique'))
            continue

        spec = NODES.get(step.get('kind') or '')

        if spec is None:
            found.append(problem(ident, 'kind', f'Unknown node {step.get("kind")!r}'))
            outputs[ident] = {}
            continue

        try:
            spec.params.model_validate(step.get('params') or {})
        except ValidationError as error:
            for item in error.errors():
                found.append(problem(ident, 'params.' + '.'.join(str(part) for part in item['loc']), item['msg']))

        retries = step.get('retries', 0)

        if not isinstance(retries, int) or not 0 <= retries <= MAX_RETRIES:
            found.append(problem(ident, 'retries', f'Retries are 0 to {MAX_RETRIES}'))

        if spec.attended and unattended:
            found.append(problem(ident, 'kind', f'{spec.title} needs you present: it cannot run from a schedule or an event'))

        wired = step.get('inputs') or {}
        ports = {port.name: port for port in spec.inputs}

        for name in wired:
            if name not in ports:
                found.append(problem(ident, f'inputs.{name}', f'{spec.title} has no input {name!r}'))

        for port in spec.inputs:
            source = wired.get(port.name)

            if source is None:
                if not port.optional:
                    found.append(problem(ident, f'inputs.{port.name}', f'Connect {port.name} ({port.type}) to an earlier step'))

                continue

            origin, _, output = str(source).partition('.')

            if origin not in outputs:
                found.append(problem(ident, f'inputs.{port.name}', f'{source!r} is not an output of an earlier step'))
            elif output not in outputs[origin]:
                found.append(problem(ident, f'inputs.{port.name}', f'Step {origin!r} has no output {output!r}'))
            elif outputs[origin][output] != port.type:
                found.append(problem(ident, f'inputs.{port.name}', f'{port.name} takes {port.type}, {source!r} gives {outputs[origin][output]}'))

        outputs[ident] = {port.name: port.type for port in spec.outputs}

    return found
