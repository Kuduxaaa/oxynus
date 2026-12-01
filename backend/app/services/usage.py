"""
Workspace usage (`docs/guides/usage.md`).

What this installation holds and did over a period, per vault and in
total, so its owner can see what Phantom consumes before limits or
costs are discussed: captured exchanges and their recorded sizes,
stored body bytes (shared, content-addressed), file sizes, findings,
scans run in the period, requests Phantom sent to targets (counted by
the engagement gate) and model tokens with their estimated cost. Counts
are taken when asked; nothing about targets or content is included.
"""

from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AiUsage, EngagementUsage, Finding, ProxyFlow, Scan, Target, Vault, VaultFile
from app.models.flow_blob import FlowBlob
from app.schemas.usage import UsageRead, VaultUsage


def grouped(rows: Any) -> Dict[Any, Any]:
    return {key: value for key, value in rows}


async def summary(session: AsyncSession, days: int) -> UsageRead:
    """
    Usage per vault and in total over the last `days` days.
    """

    since = datetime.now(timezone.utc) - timedelta(days=days)
    since_day: date = since.date()

    vaults = (await session.execute(select(Vault.id, Vault.name).order_by(Vault.name))).all()
    flows = grouped((await session.execute(select(ProxyFlow.vault_id, func.count()).group_by(ProxyFlow.vault_id))).all())
    traffic = grouped((await session.execute(
        select(ProxyFlow.vault_id, func.coalesce(func.sum(ProxyFlow.request_size), 0) + func.coalesce(func.sum(ProxyFlow.response_size), 0)).group_by(ProxyFlow.vault_id)
    )).all())
    files = grouped((await session.execute(select(VaultFile.vault_id, func.coalesce(func.sum(VaultFile.size), 0)).group_by(VaultFile.vault_id))).all())
    findings = grouped((await session.execute(select(Target.vault_id, func.count()).select_from(Finding).join(Target, Target.id == Finding.target_id).group_by(Target.vault_id))).all())
    scans = grouped((await session.execute(select(Target.vault_id, func.count()).select_from(Scan).join(Target, Target.id == Scan.target_id).where(Scan.created_at >= since).group_by(Target.vault_id))).all())
    sent = grouped((await session.execute(
        select(EngagementUsage.vault_id, func.coalesce(func.sum(EngagementUsage.requests), 0)).where(EngagementUsage.day >= since_day).group_by(EngagementUsage.vault_id)
    )).all())
    tokens = {
        vault_id: (int(used or 0), float(cost or 0.0))
        for vault_id, used, cost in (await session.execute(
            select(AiUsage.vault_id, func.sum(AiUsage.input_tokens + AiUsage.output_tokens), func.sum(AiUsage.estimated_cost))
            .where(AiUsage.created_at >= since).group_by(AiUsage.vault_id)
        )).all()
    }
    blob_bytes = int((await session.execute(select(func.coalesce(func.sum(FlowBlob.size), 0)))).scalar_one())

    rows: List[VaultUsage] = [
        VaultUsage(
            vault_id        = vault_id,
            name            = name,
            flows           = int(flows.get(vault_id, 0)),
            traffic_bytes   = int(traffic.get(vault_id, 0)),
            file_bytes      = int(files.get(vault_id, 0)),
            findings        = int(findings.get(vault_id, 0)),
            scans           = int(scans.get(vault_id, 0)),
            requests_sent   = int(sent.get(vault_id, 0)),
            model_tokens    = tokens.get(vault_id, (0, 0.0))[0],
            estimated_cost  = round(tokens.get(vault_id, (0, 0.0))[1], 4),
        )
        for vault_id, name in vaults
    ]

    unassigned = tokens.get(None, (0, 0.0))

    return UsageRead(
        days                = days,
        vaults              = rows,
        body_store_bytes    = blob_bytes,
        flows               = sum(row.flows for row in rows),
        file_bytes          = sum(row.file_bytes for row in rows),
        requests_sent       = sum(row.requests_sent for row in rows),
        model_tokens        = sum(row.model_tokens for row in rows) + unassigned[0],
        estimated_cost      = round(sum(row.estimated_cost for row in rows) + unassigned[1], 4),
        unassigned_tokens   = unassigned[0],
    )
