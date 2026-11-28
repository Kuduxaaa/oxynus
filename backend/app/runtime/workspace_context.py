"""
The latest workspace context of each browser window, in memory
(`docs/design/workspace-context.md`).

The interface sends replacements and patches with increasing versions per
window. A patch applies only on top of the version just before it; on a
gap (or an unknown window after a restart) the store answers `resync` and
the interface sends a replacement. Windows are bounded in number and
forgotten after a time without updates. The contexts of vaults that
changed are taken by the Bridge sweep and persisted, last one per vault.
"""

import json
import time

from collections import OrderedDict
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, Iterable, List, Literal, Optional, Tuple

from app.core.bridge.context_schema import MAX_CONTEXT_BYTES, ContextOp, WorkspaceContext
from app.core.bridge.context_view import summary_of
from app.core.exceptions import InvalidValueError


MAX_WINDOWS = 32

WINDOW_TTL_SECONDS = 1800

Outcome = Literal['ok', 'stale', 'resync']


@dataclass
class WindowContext:
    """
    The latest context of one window.

    Attributes:
        window: Window id chosen by the interface.
        version: Version of the last applied update.
        context: Validated context with the server-kept `previous`.
        updated_at: When it was applied.
        touched: Monotonic time of the last update.
    """

    window:     str
    version:    int
    context:    Dict[str, Any]
    updated_at: datetime
    touched:    float

    @property
    def vault_id(self) -> Optional[int]:
        """
        The vault the window shows.
        """

        return self.context.get('vault_id')


class ContextStore:
    """
    Window contexts of this process.
    """

    def __init__(self, max_windows: int = MAX_WINDOWS, ttl: float = WINDOW_TTL_SECONDS):
        self.max_windows = max_windows
        self.ttl = ttl
        self._windows: 'OrderedDict[str, WindowContext]' = OrderedDict()
        self._dirty: Dict[int, WindowContext] = {}

    def expire(self) -> None:
        """
        Forget windows without updates for longer than the TTL.
        """

        cutoff = time.monotonic() - self.ttl

        for window, entry in list(self._windows.items()):
            if entry.touched < cutoff:
                self._windows.pop(window, None)

    def apply(self, op: ContextOp) -> Tuple[Outcome, Optional[WindowContext]]:
        """
        Apply one update from the interface.

        Args:
            op: Validated context message.

        Returns:
            (`ok`, the window) when applied; (`stale`, the window) for a
            version not newer than the stored one; (`resync`, None) for a
            patch without its base.

        Raises:
            InvalidValueError: The merged context is invalid or too large.
        """

        self.expire()

        current = self._windows.get(op.window)

        if current is not None and op.version <= current.version:
            return 'stale', current

        if op.replace is not None:
            context = op.replace.model_dump(mode='json', exclude_none=True)

        elif current is None or op.version != current.version + 1:
            return 'resync', None

        else:
            base = {key: value for key, value in current.context.items() if key != 'previous'}
            context = validated({**base, **(op.patch or {})})

        context['previous'] = self.previous(current, context)

        if len(json.dumps(context, default=str)) > MAX_CONTEXT_BYTES:
            raise InvalidValueError(f'The context exceeds {MAX_CONTEXT_BYTES} bytes', details={'field': 'context'})

        entry = WindowContext(op.window, op.version, context, datetime.now(timezone.utc), time.monotonic())

        self._windows[op.window] = entry
        self._windows.move_to_end(op.window)

        while len(self._windows) > self.max_windows:
            self._windows.popitem(last=False)

        if entry.vault_id is not None:
            self._dirty[entry.vault_id] = entry

        return 'ok', entry

    @staticmethod
    def previous(current: Optional[WindowContext], context: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        The navigation history: the old context once the page changes,
        else the history the window already had.
        """

        if current is None:
            return None

        if (current.context.get('module'), current.context.get('page')) != (context.get('module'), context.get('page')):
            return summary_of(current.context)

        return current.context.get('previous')

    def get(self, window: str) -> Optional[WindowContext]:
        """
        One window's context.
        """

        self.expire()

        return self._windows.get(window)

    def latest(self, vault_ids: Optional[Iterable[int]] = None) -> Optional[WindowContext]:
        """
        The most recently updated window, optionally among some vaults.
        """

        self.expire()

        allowed = None if vault_ids is None else set(vault_ids)

        for entry in reversed(self._windows.values()):
            if allowed is None or entry.vault_id in allowed:
                return entry

        return None

    def of_vault(self, vault_id: int) -> List[WindowContext]:
        """
        The windows showing a vault, most recently updated first.
        """

        self.expire()

        return [entry for entry in reversed(self._windows.values()) if entry.vault_id == vault_id]

    def take_dirty(self) -> List[WindowContext]:
        """
        The contexts of vaults changed since the last call.
        """

        dirty = list(self._dirty.values())
        self._dirty.clear()

        return dirty

    def forget(self, window: str) -> None:
        """
        Drop a window.
        """

        self._windows.pop(window, None)


def validated(context: Dict[str, Any]) -> Dict[str, Any]:
    """
    A merged context validated as a whole.

    Raises:
        ValidationError: A part is invalid.
    """

    return WorkspaceContext.model_validate(context).model_dump(mode='json', exclude_none=True)
