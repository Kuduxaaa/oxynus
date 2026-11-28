"""
In-memory state of the Agent Bridge shared by its services: the window
contexts and the text of messages being streamed.

A streamed message is stored when it is created and when it is
finalized; the text in between lives here only (deltas are ephemeral), so
a restart fails the streams that were open (`app.services.bridge.recovery`).
"""

from dataclasses import dataclass, field
from typing import Dict

from app.runtime.workspace_context import ContextStore


@dataclass
class BridgeState:
    """
    Bridge state of this process.

    Attributes:
        contexts: Latest workspace context per window.
        streams: Text streamed so far, by message id.
    """

    contexts: ContextStore = field(default_factory=ContextStore)
    streams:  Dict[int, str] = field(default_factory=dict)
