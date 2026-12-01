"""
The researcher's cockpit over programs (`docs/guides/programs.md`):
dashboards, the research overview and analytics. Reward amounts are
only those a platform recorded as earned; nothing is an estimate.
"""

from datetime import date
from typing import Any, Dict, List, Optional

from pydantic import Field

from app.schemas.common import ReadSchema, UTCDateTime


class DashboardRead(ReadSchema):
    """
    One program: the scope version (snapshots kept), its latest change,
    and, with a vault, the engagement rules in force and the research done.
    """

    program_id:       int
    scope_version:    int
    scope_items:      int
    scope_fetched_at: Optional[UTCDateTime] = None
    last_change_at:   Optional[UTCDateTime] = None
    last_change:      Optional[Dict[str, int]] = None
    pending_review:   bool = False
    notes:            Optional[str] = None
    vault_id:         Optional[int] = None
    vault_name:       Optional[str] = None
    active_testing:   Optional[bool] = None
    paused_reason:    Optional[str] = None
    starts_on:        Optional[date] = None
    ends_on:          Optional[date] = None
    daily_budget:     Optional[int] = None
    targets:          int = 0
    findings:         Dict[str, int] = Field(default_factory=dict)
    drafts:           Dict[str, int] = Field(default_factory=dict)
    last_activity:    Optional[UTCDateTime] = None


class OverviewRow(ReadSchema):
    """
    A program with a vault, for the research overview.
    """

    program_id:    int
    program_name:  str
    provider:      str
    submissions:   str
    vault_id:      int
    vault_name:    str
    last_activity: Optional[UTCDateTime] = None
    findings:      Dict[str, int] = Field(default_factory=dict)
    drafts:        Dict[str, int] = Field(default_factory=dict)
    notes:         Optional[str] = None


class AnalyticsRead(ReadSchema):
    """
    The researcher's own report outcomes (platform states as given) and
    the rewards platforms recorded as earned, per program and in total by
    provider and currency.
    """

    reports:       int
    by_state:      Dict[str, int]
    by_severity:   Dict[str, int]
    by_outcome:    Dict[str, int] = Field(default_factory=dict)
    accepted:      int
    duplicates:    int
    earned:        List[Dict[str, Any]]
    earned_totals: Dict[str, float]
