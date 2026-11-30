"""
The research browser (`docs/guides/research-browser.md`).
"""

from typing import List, Optional

from app.schemas.common import ReadSchema, UTCDateTime


class BrowserSessionRead(ReadSchema):
    """
    A running research browser. The DevTools port is not exposed.
    """

    vault_id:   int
    pid:        int
    profile:    str
    executable: str
    started_at: UTCDateTime


class BrowserStatus(ReadSchema):
    """
    Whether a browser can be launched, and which are running.

    Attributes:
        executable: The browser that would be launched, or None.
        headless: Launches run without a window.
        sessions: Running research browsers.
        profiles: Vaults whose profile directory exists.
    """

    executable: Optional[str] = None
    headless:   bool = False
    sessions:   List[BrowserSessionRead]
    profiles:   List[int]
