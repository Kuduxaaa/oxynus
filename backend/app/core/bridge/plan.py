"""
Task plans (`docs/agents/bridge-protocol.md`, Tasks).

An agent or a model publishes the steps it intends to take for a task
and updates their states as it works; the plan is kept in the task's
progress and shown to the user as a checklist, so what the agent is
about to do is visible before it does it. A plan is a statement of
intent, never a permission: every step still goes through grants,
scope and approvals.
"""

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError


MAX_STEPS = 20

PLAN_FUNCTION = 'show_plan'


class PlanStep(BaseModel):
    """
    One step: what it is, and how far it got.
    """

    model_config = ConfigDict(extra='forbid')

    title: str = Field(min_length=1, max_length=200)
    state: Literal['pending', 'running', 'done', 'skipped', 'failed'] = 'pending'


Plan = List[PlanStep]

_PLAN = TypeAdapter(List[PlanStep])


def plan_value(steps: Optional[List[PlanStep]], previous: Optional[Dict[str, Any]]) -> Optional[List[Dict[str, Any]]]:
    """
    The plan to keep in a progress report: the new one when given,
    otherwise the one already reported.
    """

    if steps is not None:
        return [step.model_dump() for step in steps[:MAX_STEPS]]

    return (previous or {}).get('plan')


def parse_plan(value: Any) -> List[PlanStep]:
    """
    A plan from a model's function arguments.

    Raises:
        ValueError: Not a list of at most MAX_STEPS valid steps.
    """

    try:
        steps = _PLAN.validate_python(value)

    except ValidationError as error:
        raise ValueError(error.errors()[0]['msg']) from error

    if not steps or len(steps) > MAX_STEPS:
        raise ValueError(f'a plan has 1 to {MAX_STEPS} steps')

    return steps


PLAN_SCHEMA: Dict[str, Any] = {
    'type': 'object',
    'properties': {
        'steps': {
            'type':        'array',
            'minItems':    1,
            'maxItems':    MAX_STEPS,
            'description': 'The whole plan, in order, every time: each step with its current state.',
            'items': {
                'type': 'object',
                'properties': {
                    'title': {'type': 'string', 'maxLength': 200, 'description': 'What the step does, in a few words.'},
                    'state': {'type': 'string', 'enum': ['pending', 'running', 'done', 'skipped', 'failed']},
                },
                'required': ['title', 'state'],
            },
        },
    },
    'required': ['steps'],
}

PLAN_DESCRIPTION = (
    'Show the user your plan for this request as a checklist, before you start and whenever a step changes state. '
    'Send the whole list each time. It is shown to the user only; it grants nothing and needs no approval.'
)
