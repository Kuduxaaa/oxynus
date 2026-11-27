"""
Field types and per-tab settings shared by the Repeater schemas.
"""

from typing import Annotated, Literal, Optional

from pydantic import Field, StringConstraints

from app.core.repeater.limits import DEFAULT_TIMEOUT, MAX_DRAFT_CHARS, MAX_NAME_CHARS, MAX_NOTE_CHARS, MAX_TIMEOUT, MIN_TIMEOUT
from app.schemas.common import Schema


Scheme = Literal['http', 'https']

TabName = Annotated[str, StringConstraints(min_length=1, max_length=MAX_NAME_CHARS, strip_whitespace=True)]

DraftText = Annotated[str, StringConstraints(max_length=MAX_DRAFT_CHARS, strip_whitespace=False)]

NoteText = Annotated[str, StringConstraints(max_length=MAX_NOTE_CHARS)]

TargetHost = Annotated[str, StringConstraints(min_length=1, max_length=255, strip_whitespace=True, pattern=r'^[^\s/@?#]+$')]

Port = Annotated[int, Field(ge=1, le=65535)]

Timeout = Annotated[int, Field(ge=MIN_TIMEOUT, le=MAX_TIMEOUT)]


class TabSettings(Schema):
    """
    How a tab sends.

    Attributes:
        follow_redirects: Follow up to 5 redirects, each hop scope-checked.
        timeout: Seconds to wait for the response.
        update_content_length: Replace Content-Length with the real body
            length (added for POST, PUT and PATCH or any body).
    """

    follow_redirects:      bool = False
    timeout:               Timeout = DEFAULT_TIMEOUT
    update_content_length: bool = True


class TabSettingsUpdate(Schema):
    """
    Changes to a tab's settings; omitted fields are unchanged.
    """

    follow_redirects:      Optional[bool] = None
    timeout:               Optional[Timeout] = None
    update_content_length: Optional[bool] = None
