"""
Counts gathered while a HAR file is checked, turned into the import
result.
"""

from collections import Counter
from dataclasses import dataclass, field
from typing import Counter as CounterType, Dict, List, Optional, Tuple

from app.core.har import HarDocument, ImportedEntry
from app.core.har.limits import MAX_HOSTS_LISTED, MAX_SKIPPED_DETAILS
from app.schemas.har import HarEntrySummary, HarHost, HarImportResult, HarSkipped


def entry_summary(index: int, entry: ImportedEntry, in_scope: bool) -> HarEntrySummary:
    """
    Summarise one valid entry for the preview.
    """

    return HarEntrySummary(
        index          = index,
        method         = entry.method,
        url            = entry.url,
        host           = entry.target.host,
        status_code    = entry.status_code,
        in_scope       = in_scope,
        started_at     = entry.started_at,
        duration_ms    = entry.duration_ms,
        request_bytes  = entry.request.size,
        response_bytes = entry.response.size,
        mime_type      = entry.mime_type,
        truncated      = entry.request.truncated or entry.response.truncated,
    )


@dataclass
class ImportReport:
    """
    Running counts of one import.

    Attributes:
        preview_limit: Entry summaries to keep.
        in_scope_only: Out-of-scope entries are not imported.
    """

    preview_limit: int
    in_scope_only: bool

    valid:            int = 0
    in_scope:         int = 0
    imported:         int = 0
    body_bytes:       int = 0
    truncated_bodies: int = 0
    reasons:          CounterType[str] = field(default_factory=Counter)
    skipped:          List[HarSkipped] = field(default_factory=list)
    hosts:            Dict[Tuple[str, bool], int] = field(default_factory=dict)
    preview:          List[HarEntrySummary] = field(default_factory=list)

    def skip(self, index: int, reason: str) -> None:
        """
        Record an invalid entry.
        """

        self.reasons[reason] += 1

        if len(self.skipped) < MAX_SKIPPED_DETAILS:
            self.skipped.append(HarSkipped(index=index, reason=reason))

    def accept(self, index: int, entry: ImportedEntry, in_scope: bool) -> bool:
        """
        Record a valid entry.

        Returns:
            True when the entry is to be imported.
        """

        self.valid += 1
        self.in_scope += int(in_scope)

        key = (entry.target.host, in_scope)
        self.hosts[key] = self.hosts.get(key, 0) + 1

        if self.in_scope_only and not in_scope:
            return False

        self.imported += 1
        self.body_bytes += len(entry.request.data) + len(entry.response.data)
        self.truncated_bodies += int(entry.request.truncated) + int(entry.response.truncated)

        if len(self.preview) < self.preview_limit:
            self.preview.append(entry_summary(index, entry, in_scope))

        return True

    def result(self, document: HarDocument, dry_run: bool, batch: Optional[str]) -> HarImportResult:
        """
        The import result.
        """

        hosts = sorted(self.hosts.items(), key=lambda item: (-item[1], item[0][0]))

        return HarImportResult(
            dry_run          = dry_run,
            entries          = len(document.entries),
            valid            = self.valid,
            skipped          = sum(self.reasons.values()),
            skip_reasons     = dict(self.reasons.most_common()),
            skipped_entries  = self.skipped,
            in_scope         = self.in_scope,
            out_of_scope     = self.valid - self.in_scope,
            imported         = self.imported,
            hosts            = [HarHost(host=host, in_scope=scope, count=count) for (host, scope), count in hosts[:MAX_HOSTS_LISTED]],
            bytes            = document.bytes,
            body_bytes       = self.body_bytes,
            truncated_bodies = self.truncated_bodies,
            redacted_source  = document.phantom.get('redacted') is True,
            creator          = document.creator,
            batch            = batch,
            preview          = self.preview,
        )
