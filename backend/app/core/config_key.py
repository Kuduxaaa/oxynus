"""
Encryption key for configuration values stored encrypted at rest.

The key is a Fernet key taken, in this order, from:

1. the `PHANTOM_CONFIG_KEY` environment variable (a urlsafe base64 Fernet
   key, as printed by `Fernet.generate_key()`);
2. the key file (`CONFIG_KEY_FILE`, `~/.phantom/config.key` by default),
   created once with owner-only permissions when it does not exist.

A key that is present but invalid is an error: it is never replaced
silently, because values encrypted with the old key could no longer be
decrypted. Back up the key file (or keep the environment variable) with
the database.

Rotation: set the new key as the key and list the old ones, comma
separated, in `PHANTOM_CONFIG_KEY_PREVIOUS`. New values are encrypted
with the new key and old values still decrypt; `python -m
scripts.rotate_config_key` then re-encrypts every stored secret with the
new key, after which the old keys can be dropped.
"""

import logging
import os

from functools import lru_cache
from pathlib import Path
from typing import Optional

from cryptography.fernet import Fernet, MultiFernet

from app.core.secure_files import PRIVATE_FILE_MODE, tighten, write_private_file


logger = logging.getLogger('phantom.config_key')

ENV_VAR = 'PHANTOM_CONFIG_KEY'

PREVIOUS_VAR = 'PHANTOM_CONFIG_KEY_PREVIOUS'


class ConfigKeyError(RuntimeError):
    """
    The configured encryption key is missing or unusable.
    """


def _checked(key: bytes, source: str) -> bytes:
    """
    Validate a Fernet key.

    Args:
        key: Candidate key.
        source: Where it came from, for the error message.

    Returns:
        The key.

    Raises:
        ConfigKeyError: If it is not a valid Fernet key.
    """

    try:
        Fernet(key)

    except (ValueError, TypeError) as error:
        raise ConfigKeyError(f'{source} is not a valid Fernet key (32 url-safe base64-encoded bytes)') from error

    return key


def load_key(env_value: Optional[str], key_file: Path) -> bytes:
    """
    Resolve the configuration encryption key.

    Args:
        env_value: Value of PHANTOM_CONFIG_KEY, or None.
        key_file: Persisted key file used without the environment variable.

    Returns:
        Fernet key.

    Raises:
        ConfigKeyError: If the configured key is invalid or the key file
            cannot be read or created.
    """

    if env_value:
        return _checked(env_value.strip().encode('ascii', errors='replace'), ENV_VAR)

    path = Path(key_file)

    if path.exists():
        tighten(path, PRIVATE_FILE_MODE)

        try:
            return _checked(path.read_bytes().strip(), f'Key file {path}')

        except OSError as error:
            raise ConfigKeyError(f'Cannot read key file {path}: {error}') from error

    key = Fernet.generate_key()

    try:
        write_private_file(path, key + b'\n')

    except OSError as error:
        raise ConfigKeyError(f'Cannot create key file {path}: {error}; set {ENV_VAR} instead') from error

    logger.warning('Created configuration encryption key %s; back it up with the database', path)

    return key


def previous_keys() -> list:
    """
    The old keys listed in PHANTOM_CONFIG_KEY_PREVIOUS, for decrypting
    values not yet re-encrypted.

    Raises:
        ConfigKeyError: An old key is not a valid Fernet key.
    """

    raw = os.environ.get(PREVIOUS_VAR, '')

    return [_checked(item.strip().encode('ascii', errors='replace'), PREVIOUS_VAR) for item in raw.split(',') if item.strip()]


@lru_cache(maxsize=4)
def config_fernet(env_value: Optional[str], key_file: Path) -> MultiFernet:
    """
    Cipher for a key source, created once per process: it encrypts with
    the current key and decrypts with the current key or any previous one.

    Args:
        env_value: Value of PHANTOM_CONFIG_KEY, or None.
        key_file: Persisted key file.

    Returns:
        MultiFernet with the current key first.

    Raises:
        ConfigKeyError: If a key cannot be resolved.
    """

    return MultiFernet([Fernet(load_key(env_value, key_file)), *(Fernet(key) for key in previous_keys())])
