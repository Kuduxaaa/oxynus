"""
Provider credentials (`docs/agents/model-providers.md`, "Secrets").

`SecretStore` is the interface; `FernetSecretStore`, the default,
encrypts each credential with the configuration key (`PHANTOM_CONFIG_KEY`
or the key file, `app.core.config_key`) and keeps it in `system_configs`.
A keychain-backed store can replace it behind the same interface.

Only the provider services and the provider runtime use a store; no MCP
tool, resource or capability imports it (`tests/test_provider_secrets.py`
checks). Values are never logged and never returned by the API: callers
get `hint` (the last four characters) at most.
"""

from abc import ABC, abstractmethod
from typing import Optional

from cryptography.fernet import InvalidToken, MultiFernet
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.core.config_key import config_fernet
from app.models import SystemConfig
from app.repositories import SystemConfigRepository


GROUP = 'ai_provider_credential'


def secret_key(provider_id: int) -> str:
    """
    The configuration key of a provider's credential.
    """

    return f'ai_provider.{provider_id}.credential'


def hint(value: str) -> str:
    """
    The last four characters of a credential, for display.
    """

    return value[-4:] if len(value) >= 8 else ''


class SecretStore(ABC):
    """
    Where provider credentials live.
    """

    @abstractmethod
    async def get(self, provider_id: int) -> Optional[str]:
        """
        The credential, or None.
        """

    @abstractmethod
    async def set(self, provider_id: int, value: str) -> None:
        """
        Store or replace the credential (in the caller's transaction).
        """

    @abstractmethod
    async def delete(self, provider_id: int) -> None:
        """
        Forget the credential (in the caller's transaction).
        """

    @abstractmethod
    async def has(self, provider_id: int) -> bool:
        """
        Whether a credential is stored, without reading it.
        """


class FernetSecretStore(SecretStore):
    """
    Credentials encrypted with the configuration key, in `system_configs`.

    Attributes:
        session: Database session of the unit of work.
        settings: Settings naming the key source.
    """

    def __init__(self, session: AsyncSession, settings: Settings):
        self.session = session
        self.settings = settings

    @property
    def rows(self) -> SystemConfigRepository:
        """
        Configuration repository.
        """

        return SystemConfigRepository(self.session)

    def fernet(self) -> MultiFernet:
        """
        The cipher of the configured key.

        Raises:
            ConfigKeyError: The key is invalid or unavailable.
        """

        secret = self.settings.PHANTOM_CONFIG_KEY

        return config_fernet(secret.get_secret_value() if secret else None, self.settings.CONFIG_KEY_FILE)

    async def get(self, provider_id: int) -> Optional[str]:
        """
        The decrypted credential; None when absent or encrypted with
        another key.
        """

        row = await self.rows.by_key(secret_key(provider_id))

        if row is None or not row.is_encrypted:
            return None

        try:
            return self.fernet().decrypt(row.value.encode()).decode()

        except InvalidToken:
            return None

    async def set(self, provider_id: int, value: str) -> None:
        """
        Encrypt and store.
        """

        encrypted = self.fernet().encrypt(value.encode()).decode()
        row = await self.rows.by_key(secret_key(provider_id))

        if row is None:
            await self.rows.add(SystemConfig(
                key          = secret_key(provider_id),
                value        = encrypted,
                description  = 'Model provider credential',
                is_encrypted = True,
                group        = GROUP,
            ))

            return

        await self.rows.update(row, {'value': encrypted, 'is_encrypted': True})

    async def delete(self, provider_id: int) -> None:
        """
        Remove the stored credential.
        """

        row = await self.rows.by_key(secret_key(provider_id))

        if row is not None:
            await self.rows.delete(row)

    async def has(self, provider_id: int) -> bool:
        """
        Whether a credential is stored.
        """

        return secret_key(provider_id) in await self.rows.keys_in(GROUP)
