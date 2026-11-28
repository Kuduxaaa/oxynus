"""
Resolve the object of an interface action in the conversation's vault
(`docs/agents/ui-control.md`, "What an agent can open").

An object of another vault, or one that does not exist, is reported the
same way (`not_found`), so an agent cannot probe other vaults. The label
shown in the user's toast is short and has credentials masked.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, Optional, Tuple

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.core.redaction import redact_text
from app.models import Comparison, Finding, Note, ProxyFlow, RepeaterTab, Report, ReportSection, ResearchAsset, Target


LABEL_LIMIT = 80

KIND_NAMES: Dict[str, str] = {
    'flow':           'request',
    'note':           'note',
    'finding':        'finding',
    'report':         'report',
    'report_section': 'report section',
    'comparison':     'comparison',
    'repeater_tab':   'Repeater tab',
    'asset':          'asset',
}


@dataclass(frozen=True)
class Resolved:
    """
    An object the interface can open.

    Attributes:
        kind: Reference kind.
        id: Object id.
        label: Short, masked label for the user's toast.
        extra: What the interface needs to route to it (a section's report).
    """

    kind:  str
    id:    int
    label: str
    extra: Dict[str, Any] = field(default_factory=dict)

    def payload(self) -> Dict[str, Any]:
        """
        The reference as sent to the interface.
        """

        return {'kind': self.kind, 'id': self.id, 'label': self.label, **self.extra}


def short(text: Optional[str]) -> str:
    """
    A label bounded in length with credentials masked.
    """

    value = redact_text(' '.join((text or '').split()))

    return value if len(value) <= LABEL_LIMIT else value[:LABEL_LIMIT - 1] + '…'


async def row(session: AsyncSession, kind: str, object_id: int) -> Optional[Tuple[Optional[int], str, Dict[str, Any]]]:
    """
    (vault id, label, extra) of one object, or None when it does not exist.
    """

    if kind == 'flow':
        found = (await session.execute(select(ProxyFlow.vault_id, ProxyFlow.method, ProxyFlow.host, ProxyFlow.path).where(ProxyFlow.id == object_id))).first()

        return (found[0], f'{found[1]} {found[2]}{found[3]}', {}) if found else None

    if kind == 'finding':
        found = (await session.execute(select(Target.vault_id, Finding.title).join(Target, Target.id == Finding.target_id).where(Finding.id == object_id))).first()

        return (found[0], found[1], {}) if found else None

    if kind == 'report_section':
        query = select(Report.vault_id, ReportSection.title, ReportSection.report_id).join(Report, Report.id == ReportSection.report_id)
        found = (await session.execute(query.where(ReportSection.id == object_id))).first()

        return (found[0], found[1], {'report_id': found[2]}) if found else None

    model, label = {
        'note':         (Note, Note.title),
        'report':       (Report, Report.title),
        'comparison':   (Comparison, Comparison.title),
        'repeater_tab': (RepeaterTab, RepeaterTab.name),
        'asset':        (ResearchAsset, ResearchAsset.value),
    }[kind]

    found = (await session.execute(select(model.vault_id, label).where(model.id == object_id))).first()

    return (found[0], found[1] or f'{KIND_NAMES[kind]} {object_id}', {}) if found else None


async def resolve(session: AsyncSession, kind: str, object_id: int, vault_id: int) -> Resolved:
    """
    The object of an action, in the conversation's vault.

    Raises:
        NotFoundError: Unknown, or in another vault.
    """

    found = await row(session, kind, object_id)

    if found is None or found[0] != vault_id:
        raise NotFoundError(KIND_NAMES[kind].capitalize(), object_id)

    return Resolved(kind, object_id, short(found[1]), found[2])
