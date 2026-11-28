"""
Persisted capture settings (`proxy.capture`).

The settings decide what the proxy records in history and how much body
data it keeps (`docs/guides/proxy/capture.md`). The running proxy holds a compiled
copy (`app.runtime.capture`); replay and HAR import read the per-body
limit from here, so every way into history keeps the same number of
bytes.
"""

from typing import Tuple

from app.config import settings as app_settings
from app.core.capture import CaptureFilter
from app.core.capture.limits import CAPTURE_SETTING, DEFAULT_WS_MAX_BYTES, DEFAULT_WS_MAX_FRAMES
from app.core.har import WsImportLimits
from app.schemas.capture import CaptureRuleSpec, CaptureSettingsUpdate
from app.services.base import BaseService
from app.services.capture.filter_builder import build_filter, load_settings, rule_read
from app.services.setting_service import SettingService


class CaptureService(BaseService):
    """
    Read and replace the capture settings.
    """

    @property
    def settings(self) -> SettingService:
        """
        Setting service bound to this unit of work.
        """

        return SettingService(self.session, self.bus)

    async def saved(self) -> CaptureSettingsUpdate:
        """
        The saved settings.

        Returns:
            Settings from `proxy.capture`, or the defaults (record
            everything, PROXY_BODY_LIMIT per body).
        """

        return load_settings(await self.settings.get(CAPTURE_SETTING))

    async def replace(self, payload: CaptureSettingsUpdate) -> Tuple[CaptureSettingsUpdate, CaptureFilter]:
        """
        Validate and save new settings.

        Rules without an id get one, and the ids are saved, so they stay
        stable across reads.

        Args:
            payload: Full replacement.

        Returns:
            (saved settings, compiled filter).

        Raises:
            InvalidValueError: Naming the first bad rule.
        """

        capture_filter = build_filter(payload)
        rules = [CaptureRuleSpec.model_validate(rule_read(rule).model_dump()) for rule in capture_filter.rules]
        stored = payload.model_copy(update={'rules': rules})

        await self.settings.set(CAPTURE_SETTING, stored.model_dump(mode='json'))

        return stored, capture_filter

    async def body_limit(self) -> int:
        """
        Bytes kept per request or response body.

        Returns:
            `max_body_bytes`, or PROXY_BODY_LIMIT when it is not set.
        """

        saved = await self.saved()

        return saved.max_body_bytes if saved.max_body_bytes is not None else app_settings.PROXY_BODY_LIMIT

    async def ws_import_limits(self) -> WsImportLimits:
        """
        Bounds of imported WebSocket messages: the same body limit and
        session caps as captured ones.

        Returns:
            WsImportLimits.
        """

        saved = await self.saved()

        return WsImportLimits(
            payload_bytes = await self.body_limit(),
            max_frames    = saved.ws_max_frames if saved.ws_max_frames is not None else DEFAULT_WS_MAX_FRAMES,
            max_bytes     = saved.ws_max_bytes if saved.ws_max_bytes is not None else DEFAULT_WS_MAX_BYTES,
        )
