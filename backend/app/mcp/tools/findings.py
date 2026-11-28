"""
Finding tools: record, triage and remove vulnerabilities.

Findings pass through the MCP redaction policy: credentials in the
description, affected URL, PoC and evidence are masked unless revealed.
"""

from typing import Annotated, Any, Dict, List, Optional

from pydantic import Field

from app.core.agents.permissions import Action, Resource
from app.models import FindingStatus, Severity
from app.mcp.disclosure import RevealSecrets
from app.mcp.toolkit import Toolkit
from app.mcp.tools.params import FindingId, TargetId, VaultId
from app.repositories import FindingFilter
from app.schemas.finding import FindingCreate, FindingUpdate


Text = Annotated[Optional[str], Field(description='Markdown text.')]


def register(toolkit: Toolkit) -> None:
    """
    Register the finding tools.

    Args:
        toolkit: Tool registry bound to the runtime.
    """

    @toolkit.tool('finding_list', requires=(Resource.FINDINGS, Action.READ), read_only=True)
    async def finding_list(
        vault_id:  VaultId,
        severity:  Annotated[Optional[List[Severity]], Field(description='Only these severities.')] = None,
        status:    Annotated[Optional[List[FindingStatus]], Field(description='Only these triage states.')] = None,
        target_id: Annotated[Optional[int], Field(description='Only findings of this target.')] = None,
        search:    Annotated[Optional[str], Field(description='Title or URL substring.', max_length=255)] = None,
    ) -> List[Dict[str, Any]]:
        """
        List the findings of a vault, most severe first.

        Includes findings reported by scans and recorded manually.

        Returns:
            [Finding] with id, target_id, target_identifier, scan_id, title,
            severity, status, affected_url, evidence, poc, remediation, ...
        """

        criteria = FindingFilter(
            severities = severity or [],
            statuses   = status or [],
            target_id  = target_id,
            search     = search,
        )

        disclosure = await toolkit.disclosure()

        async with toolkit.services() as services:
            return disclosure.findings(await services.findings.list(vault_id, criteria))

    @toolkit.tool('finding_get', requires=(Resource.FINDINGS, Action.READ), read_only=True)
    async def finding_get(vault_id: VaultId, finding_id: FindingId, reveal_secrets: RevealSecrets = None) -> Dict[str, Any]:
        """
        Get one finding with its evidence.

        Returns:
            Finding, plus `redacted`.
        """

        disclosure = await toolkit.disclosure(reveal_secrets)

        async with toolkit.services() as services:
            finding = services.findings.serialize(await services.findings.get(vault_id, finding_id))

        return {**disclosure.finding(finding), **disclosure.marker}

    @toolkit.tool('finding_create', requires=(Resource.FINDINGS, Action.CREATE))
    async def finding_create(
        vault_id:           VaultId,
        target_id:          TargetId,
        title:              Annotated[str, Field(description='Short title, e.g. "Reflected XSS in q".')],
        severity:           Annotated[Severity, Field(description='Severity.')] = Severity.INFO,
        description:        Text = None,
        affected_url:       Annotated[Optional[str], Field(description='Affected URL.')] = None,
        affected_parameter: Annotated[Optional[str], Field(description='Affected parameter name.')] = None,
        poc:                Annotated[Optional[str], Field(description='Proof of concept / reproduction steps.')] = None,
        remediation:        Text = None,
        cvss_score:         Annotated[Optional[str], Field(description='CVSS score, e.g. "6.1".')] = None,
        cwe_id:             Annotated[Optional[str], Field(description='CWE id, e.g. "CWE-79".')] = None,
        cve_id:             Annotated[Optional[str], Field(description='CVE id.')] = None,
    ) -> Dict[str, Any]:
        """
        Record a finding manually on a target of the vault.

        The finding starts in status "new". Use finding_update to triage it.

        Returns:
            The created finding.
        """

        payload = FindingCreate.model_validate({
            key: value
            for key, value in {
                'target_id':          target_id,
                'title':              title,
                'severity':           severity,
                'description':        description,
                'affected_url':       affected_url,
                'affected_parameter': affected_parameter,
                'poc':                poc,
                'remediation':        remediation,
                'cvss_score':         cvss_score,
                'cwe_id':             cwe_id,
                'cve_id':             cve_id,
            }.items()
            if value is not None
        })

        disclosure = await toolkit.disclosure()

        async with toolkit.services() as services:
            return disclosure.finding(await services.findings.create(vault_id, payload))

    @toolkit.tool('finding_update', requires=(Resource.FINDINGS, Action.UPDATE), idempotent=True)
    async def finding_update(
        vault_id:      VaultId,
        finding_id:    FindingId,
        status:        Annotated[Optional[FindingStatus], Field(description='New triage state.')] = None,
        severity:      Annotated[Optional[Severity], Field(description='New severity.')] = None,
        title:         Annotated[Optional[str], Field(description='New title.')] = None,
        description:   Text = None,
        remediation:   Text = None,
        poc:           Annotated[Optional[str], Field(description='New proof of concept / notes.')] = None,
        bounty_amount: Annotated[Optional[int], Field(description='Awarded bounty.', ge=0)] = None,
    ) -> Dict[str, Any]:
        """
        Triage or edit a finding; omitted arguments keep their value.

        Setting status "reported" records the report time once.

        Returns:
            The updated finding.
        """

        changes = {
            key: value
            for key, value in {
                'status':        status,
                'severity':      severity,
                'title':         title,
                'description':   description,
                'remediation':   remediation,
                'poc':           poc,
                'bounty_amount': bounty_amount,
            }.items()
            if value is not None
        }

        disclosure = await toolkit.disclosure()

        async with toolkit.services() as services:
            return disclosure.finding(await services.findings.update(vault_id, finding_id, FindingUpdate.model_validate(changes)))

    @toolkit.tool('finding_delete', requires=(Resource.FINDINGS, Action.DELETE), destructive=True)
    async def finding_delete(vault_id: VaultId, finding_id: FindingId) -> Dict[str, Any]:
        """
        Delete a finding.

        Returns:
            {deleted: finding_id}.
        """

        async with toolkit.services() as services:
            await services.findings.delete(vault_id, finding_id)

        return {'deleted': finding_id}
