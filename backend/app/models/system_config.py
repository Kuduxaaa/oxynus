"""
Key/value configuration with optional encryption at rest.

Encrypted values use a Fernet key from `PHANTOM_CONFIG_KEY` or the
persisted key file (`CONFIG_KEY_FILE`); see `app.core.config_key`. The key
is resolved on first use, never at import, and is never regenerated, so a
value encrypted in one process can be decrypted after a restart.
"""

from cryptography.fernet import MultiFernet
from sqlalchemy import (
    Column,
    String,
    Text,
    Boolean,
    DateTime,
    func
)

from app.config import settings
from app.core.config_key import config_fernet
from app.models.base import BaseModel


def fernet() -> MultiFernet:
    """
    Cipher for the configured key (and previous keys while rotating).

    Returns:
        Fernet bound to the configuration encryption key.

    Raises:
        ConfigKeyError: If the configured key is invalid or unavailable.
    """

    secret = settings.PHANTOM_CONFIG_KEY

    return config_fernet(secret.get_secret_value() if secret else None, settings.CONFIG_KEY_FILE)


class SystemConfig(BaseModel):
    """
    Dynamic configuration storage for API keys and system settings.
    Supports encryption and automatic timestamping.
    """

    __tablename__ = 'system_configs'

    key = Column(String(255), unique=True, index=True, nullable=False)
    value = Column(Text, nullable=False)
    description = Column(String(500), nullable=True)
    is_encrypted = Column(Boolean, default=False)
    group = Column(String(100), default='general')

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    def __repr__(self) -> str:
        """
        Text representation of SystemConfig.
        """

        return f'<SystemConfig {self.key}>'

    def set_value(
        self,
        raw_value: str,
        encrypt:   bool = False,
    ) -> None:
        """
        Set the value and optionally encrypt it.

        Args:
            raw_value: Plain value.
            encrypt: Store it encrypted with the configuration key.
        """

        if encrypt:
            self.value = fernet().encrypt(raw_value.encode()).decode()
            self.is_encrypted = True

        else:
            self.value = raw_value
            self.is_encrypted = False

    def get_value(self) -> str:
        """
        Return the value, decrypted when needed.

        Returns:
            Plain value.

        Raises:
            cryptography.fernet.InvalidToken: If it was encrypted with
                another key.
        """

        if self.is_encrypted:
            return fernet().decrypt(self.value.encode()).decode()

        return self.value
