"""
What an agent may see of captured data.

Every MCP result that can carry captured data (flows and their bodies,
held intercept messages, findings, scans and their logs, replay results,
payload items, annotation notes, research notes, reports) goes through a
`Disclosure`. It applies the MCP redaction policy that the user sets in
the interface; agents can read that policy's effect but have no tool that
changes it.

Tools that return captured data in detail accept `reveal_secrets`. It is
honoured only when the user allowed the argument; otherwise the call is
refused with `permission_denied`, never silently downgraded.
"""

from dataclasses import dataclass
from typing import Annotated, Any, Dict, List, Optional

from pydantic import Field

from app.core.redaction import (
    mcp_reveals,
    redact_annotation,
    redact_finding,
    redact_flow,
    redact_intercept_item,
    redact_log,
    redact_scan,
)
from app.core.notes.redaction import redact_note_record
from app.core.reports.redaction import redact_report_record
from app.core.payloads import redact_items
from app.core.redaction.structures import as_record
from app.schemas.settings import McpRedactionPolicy


RevealSecrets = Annotated[Optional[bool], Field(description=(
    'Return captured credentials unmasked for this call. Refused with "permission_denied" unless the user '
    'allowed the reveal argument in the MCP redaction policy.'
))]


@dataclass(frozen=True)
class Disclosure:
    """
    Applies the MCP redaction policy to one tool result.

    Attributes:
        reveal: Return data as stored instead of redacted.
    """

    reveal: bool

    @classmethod
    def resolve(cls, policy: McpRedactionPolicy, reveal_secrets: Optional[bool] = None) -> 'Disclosure':
        """
        Decide how one call discloses captured data.

        Args:
            policy: MCP redaction policy.
            reveal_secrets: The agent's per-call request, if any.

        Returns:
            Disclosure for the call.

        Raises:
            PermissionDeniedError: Reveal was requested but is not allowed.
        """

        return cls(mcp_reveals(policy.mode, policy.allow_reveal_argument, reveal_secrets))

    @property
    def marker(self) -> Dict[str, Any]:
        """
        The `redacted` flag added to detailed results.
        """

        return {'redacted': not self.reveal}

    def flow(self, flow: Any) -> Dict[str, Any]:
        """
        A flow summary or detail.
        """

        return as_record(flow) if self.reveal else redact_flow(flow)

    def flows(self, flows: List[Any]) -> List[Dict[str, Any]]:
        """
        Flow summaries.
        """

        return [self.flow(flow) for flow in flows]

    def item(self, item: Any) -> Dict[str, Any]:
        """
        A held intercept message.
        """

        return as_record(item) if self.reveal else redact_intercept_item(item)

    def state(self, state: Any) -> Dict[str, Any]:
        """
        The intercept state with its held messages.
        """

        record = as_record(state)
        record['held'] = [self.item(item) for item in record.get('held') or []]

        return record

    def finding(self, finding: Any) -> Dict[str, Any]:
        """
        A finding with its evidence and PoC.
        """

        return as_record(finding) if self.reveal else redact_finding(finding)

    def findings(self, findings: List[Any]) -> List[Dict[str, Any]]:
        """
        Findings.
        """

        return [self.finding(finding) for finding in findings]

    def scan(self, scan: Any) -> Dict[str, Any]:
        """
        A scan with its configuration, summary and progress.
        """

        return as_record(scan) if self.reveal else redact_scan(scan)

    def scans(self, scans: List[Any]) -> List[Dict[str, Any]]:
        """
        Scans.
        """

        return [self.scan(scan) for scan in scans]

    def log(self, lines: List[Any]) -> List[Dict[str, Any]]:
        """
        Scan log lines.
        """

        return as_record(lines) if self.reveal else redact_log(lines)

    def payload_items(self, items: List[Any]) -> List[Dict[str, Any]]:
        """
        Payload items: values lifted from captured traffic are masked whole,
        other values have credential formats masked.
        """

        return as_record(items) if self.reveal else redact_items(items)

    def annotations(self, annotations: List[Any]) -> List[Dict[str, Any]]:
        """
        Annotations: notes are user-written, but go through the text
        redactor in case a credential was pasted into one.
        """

        return as_record(annotations) if self.reveal else [redact_annotation(item) for item in annotations]

    def notes(self, record: Any) -> Any:
        """
        Research notes, revisions or reference records: titles, bodies,
        excerpts and labels go through the text redactor, like annotation
        notes.
        """

        return as_record(record) if self.reveal else redact_note_record(record)

    def reports(self, record: Any) -> Any:
        """
        Reports, sections, comments, snapshots, validations and
        renderings: every text field goes through the text redactor,
        since reports repeat captured data and pasted text.
        """

        return as_record(record) if self.reveal else redact_report_record(record)
