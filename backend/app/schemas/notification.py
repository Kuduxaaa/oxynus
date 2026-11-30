"""
In-app notifications (`docs/guides/notifications.md`).
"""

from typing import List, Optional

from pydantic import Field

from app.schemas.common import ReadSchema, Schema, UTCDateTime


class NotificationRead(ReadSchema):
    """
    One notification: what changed, where it leads, how many times it
    repeated within the hour, and whether it was read.
    """

    id:         int
    vault_id:   Optional[int] = None
    kind:       str
    title:      str
    body:       Optional[str] = None
    link:       Optional[str] = None
    count:      int = 1
    created_at: Optional[UTCDateTime] = None
    updated_at: Optional[UTCDateTime] = None
    read_at:    Optional[UTCDateTime] = None


class MarkRead(Schema):
    """
    Notifications to mark read; leave `ids` out for every unread one.
    """

    ids: Optional[List[int]] = Field(default=None, max_length=500)
