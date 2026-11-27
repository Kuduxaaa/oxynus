"""
Persisted workstation settings.
"""

from typing import Any, Optional

from app.repositories import AppSettingRepository
from app.services.base import BaseService


class SettingService(BaseService):
    """
    Read and write key/value settings.
    """

    @property
    def settings(self) -> AppSettingRepository:
        """
        Setting repository bound to this unit of work.
        """

        return AppSettingRepository(self.session)

    async def get(self, key: str, default: Optional[Any] = None) -> Any:
        """
        Value of a setting.

        Args:
            key: Setting key.
            default: Value returned when the setting was never saved.

        Returns:
            Stored JSON value or the default.
        """

        setting = await self.settings.get_by_key(key)

        return default if setting is None else setting.value

    async def set(self, key: str, value: Any) -> None:
        """
        Save a setting.

        Args:
            key: Setting key.
            value: JSON-serialisable value.
        """

        await self.settings.put(key, value)
        await self.commit()

        await self.announce('settings.updated', {'key': key, 'value': value})
