"""
Issue trackers and finding tickets (`docs/guides/trackers.md`).
"""

from typing import List, Literal, Optional

from pydantic import BaseModel, Field

from app.schemas.common import UTCDateTime


TrackerKind = Literal['github', 'gitlab', 'jira', 'linear', 'defectdojo', 'plugin']


class TrackerCreate(BaseModel):
    """
    A tracker: `project` is owner/repo (GitHub), the project id or path
    (GitLab), the project key (Jira) or the team id (Linear). `base_url`
    defaults to the public service for GitHub, GitLab and Linear; Jira
    needs the site. Jira also needs the account email. DefectDojo needs its
    site, the numeric test ID as `project` and the test type ID as
    `issue_type`. A `plugin` tracker names a plugin service adapter as
    `plugin-id/adapter-id`, needs its address, and passes `project` to the
    plugin.
    """

    name:            str = Field(min_length=1, max_length=80)
    kind:            TrackerKind
    base_url:        Optional[str] = Field(default=None, max_length=500)
    project:         str = Field(min_length=1, max_length=200)
    account:         Optional[str] = Field(default=None, max_length=200)
    issue_type:      Optional[str] = Field(default=None, max_length=60)
    adapter:         Optional[str] = Field(default=None, max_length=102)
    labels:          List[str] = Field(default_factory=list, max_length=10)
    token:           str = Field(min_length=8, max_length=500)
    local_confirmed: bool = False


class TrackerRead(BaseModel):
    """
    A tracker; its token is never returned, only its last four
    characters.
    """

    id:         int
    name:       str
    kind:       TrackerKind
    base_url:   str
    project:    str
    account:    Optional[str] = None
    issue_type: Optional[str] = None
    adapter:    Optional[str] = None
    labels:     List[str]
    token_hint: str
    created_at: UTCDateTime


class TicketDraft(BaseModel):
    """
    The ticket the user reviews before it is created: credentials masked.
    """

    tracker_id: int
    title:      str = Field(min_length=1, max_length=250)
    body:       str = Field(max_length=60_000)
    labels:     List[str] = Field(default_factory=list, max_length=10)


class TicketRead(BaseModel):
    id:           int
    finding_id:   int
    tracker_id:   Optional[int] = None
    tracker_kind: TrackerKind
    key:          str
    url:          str
    closed:       bool
    synced_at:    Optional[UTCDateTime] = None
    created_at:   UTCDateTime
