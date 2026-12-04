"""
Upstream proxy of the workstation's research traffic.

The settings are stored under the `proxy.upstream` setting, the password
encrypted with the configuration key. The decrypted proxy lives here in
memory, loaded when the runtime opens and replaced when the settings
change; the intercepting proxy reads it for every new upstream
connection, and replay, Repeater, Intruder and scans for every new
client through `current_upstream()`, which reads the runtime of this
process.
"""

import time

from typing import Any, Dict, Optional

from cryptography.fernet import InvalidToken
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.config import Settings
from app.core.events import EventBus
from app.core.exceptions import InvalidValueError
from app.core.upstream_proxy import UpstreamProxy, open_tunnel, use_upstream
from app.schemas.upstream_proxy import UpstreamProxySettings, UpstreamProxyTestResult, UpstreamProxyUpdate
from app.services.setting_service import SettingService
from app.core.config_key import config_fernet
from app.utils.logger import logger


UPSTREAM_SETTING = 'proxy.upstream'

TEST_TIMEOUT = 10.0


class UpstreamProxyRuntime:
    """
    The upstream proxy in effect.

    Attributes:
        current: The proxy research traffic goes through, or None.
    """

    def __init__(self, session_factory: async_sessionmaker[AsyncSession], bus: EventBus, settings: Settings):
        self._session_factory = session_factory
        self._bus = bus
        self._settings = settings
        self._stored: Dict[str, Any] = {}

        self.current: Optional[UpstreamProxy] = None

        use_upstream(lambda: self.current)

    async def load(self) -> None:
        """
        Apply the saved settings; without them, traffic goes directly.
        """

        try:
            async with self._session_factory() as session:
                stored = await SettingService(session, self._bus).get(UPSTREAM_SETTING)

        except SQLAlchemyError:
            logger.warning('Cannot read the upstream proxy settings; connecting directly', exc_info=True)

            return

        if isinstance(stored, dict):
            self._stored = stored

            try:
                self.current = self._build(stored)

            except (ValueError, InvalidToken):
                logger.warning('The saved upstream proxy is not usable; connecting directly')
                self.current = None

    def settings(self) -> UpstreamProxySettings:
        """
        The settings in effect, without the password.
        """

        stored = self._stored

        return UpstreamProxySettings(
            enabled      = bool(stored.get('enabled')),
            url          = str(stored.get('url') or ''),
            username     = stored.get('username') or None,
            has_password = bool(stored.get('password')),
            bypass       = list(stored.get('bypass') or []),
            socks        = str(stored.get('url') or '').lower().startswith('socks'),
        )

    async def configure(self, payload: UpstreamProxyUpdate) -> UpstreamProxySettings:
        """
        Validate, save and apply new settings; new connections use them.

        Raises:
            InvalidValueError: When the address or a pattern is not usable.
        """

        password = self._stored.get('password') if payload.password is None else (self._encrypt(payload.password) if payload.password else None)

        stored = {
            'enabled':  payload.enabled,
            'url':      payload.url,
            'username': payload.username or None,
            'password': password,
            'bypass':   [pattern.lower() for pattern in payload.bypass],
        }

        try:
            proxy = self._build(stored) if payload.url else None

        except ValueError as error:
            raise InvalidValueError(f'Upstream proxy: {error}', details={'field': 'url'}) from error

        if payload.enabled and proxy is None:
            raise InvalidValueError('Upstream proxy: give its address to turn it on', details={'field': 'url'})

        async with self._session_factory() as session:
            await SettingService(session, self._bus).set(UPSTREAM_SETTING, stored)

        self._stored = stored
        self.current = proxy if payload.enabled else None

        await self._bus.emit('proxy.upstream', self.settings().model_dump(mode='json'))

        return self.settings()

    async def test(self, host: str = 'example.com', port: int = 443) -> UpstreamProxyTestResult:
        """
        Open a tunnel through the saved proxy to a host, then close it.
        """

        proxy = self._build(self._stored) if self._stored.get('url') else None

        if proxy is None:
            return UpstreamProxyTestResult(ok=False, message='No upstream proxy is set', elapsed_ms=0)

        started = time.monotonic()

        try:
            _reader, writer = await open_tunnel(proxy, host, port, TEST_TIMEOUT)
            writer.close()

        except TimeoutError:
            return UpstreamProxyTestResult(ok=False, message=f'The proxy did not answer within {TEST_TIMEOUT:.0f} s', elapsed_ms=int((time.monotonic() - started) * 1000))

        except OSError as error:
            return UpstreamProxyTestResult(ok=False, message=str(error) or error.__class__.__name__, elapsed_ms=int((time.monotonic() - started) * 1000))

        elapsed = int((time.monotonic() - started) * 1000)

        return UpstreamProxyTestResult(ok=True, message=f'Reached {host}:{port} through {proxy.url(credentials=False)}', elapsed_ms=elapsed)

    def _build(self, stored: Dict[str, Any]) -> UpstreamProxy:
        proxy = UpstreamProxy.parse(str(stored.get('url') or ''), tuple(stored.get('bypass') or ()))
        password = stored.get('password')

        return UpstreamProxy(
            scheme   = proxy.scheme,
            host     = proxy.host,
            port     = proxy.port,
            username = stored.get('username') or proxy.username,
            password = self._cipher().decrypt(password.encode()).decode() if password else proxy.password,
            bypass   = proxy.bypass,
        )

    def _cipher(self):
        secret = self._settings.PHANTOM_CONFIG_KEY

        return config_fernet(secret.get_secret_value() if secret else None, self._settings.CONFIG_KEY_FILE)

    def _encrypt(self, value: str) -> str:
        return self._cipher().encrypt(value.encode()).decode()
