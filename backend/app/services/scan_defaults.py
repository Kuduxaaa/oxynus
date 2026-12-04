"""
Scan defaults (`docs/guides/scans.md`, "Defaults"): the configuration a
new scan starts from. The new-scan form opens with it, and a scan
started through the API or by an agent without a `config` uses it as is.
A scan that sends a `config` uses exactly what it sends. A session
account is never part of the defaults: it is chosen per scan. Changing
the defaults is the user's decision.
"""

from typing import Any

from pydantic import ValidationError

from app.core.agents.context import in_agent_call
from app.core.exceptions import PermissionDeniedError
from app.repositories import AppSettingRepository
from app.schemas.scan import ScanConfig
from app.services.setting_service import SettingService
from app.utils.logger import logger


KEY = 'scans.defaults'


async def defaults(session: Any) -> ScanConfig:
    """
    The saved defaults, or the built-in ones.
    """

    setting = await AppSettingRepository(session).get_by_key(KEY)

    try:
        return ScanConfig.model_validate(setting.value if setting is not None else {})

    except ValidationError:
        logger.warning('Saved scan defaults are not valid any more; using the built-in ones')

        return ScanConfig()


async def set_defaults(session: Any, bus: Any, payload: ScanConfig) -> ScanConfig:
    """
    Save new defaults.

    Raises:
        PermissionDeniedError: An agent asked.
    """

    if in_agent_call():
        raise PermissionDeniedError('Scan defaults are a decision for the user', details={'action': 'scan_defaults'})

    value = payload.model_dump(mode='json')
    value['http']['session_profile_id'] = None

    await SettingService(session, bus).set(KEY, value)

    return ScanConfig.model_validate(value)
