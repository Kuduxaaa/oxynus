"""
HTTP versions the proxy offers inside CONNECT tunnels
(`docs/guides/proxy/protocols.md`, "HTTP/2").

HTTP/2 is on by default: a tunnel whose server chooses `h2` by ALPN is
offered `h2` towards the client too. The choice is kept in the
`proxy.protocols` setting and applied to the settings object the
running proxy reads for every new tunnel, so turning it off takes effect
for the next connection without restarting the listener.
"""

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.proxy.config import ProxySettings
from app.repositories import AppSettingRepository
from app.schemas.proxy_protocols import ProxyProtocols
from app.utils.logger import logger


KEY = 'proxy.protocols'


class ProxyProtocolsRuntime:
    """
    The protocol choice of the running proxy.
    """

    def __init__(self, session_factory: async_sessionmaker[AsyncSession], settings: ProxySettings):
        self._session_factory = session_factory
        self._settings = settings

    async def load(self) -> None:
        """
        Apply the saved choice; the default stays when it cannot be read.
        """

        try:
            async with self._session_factory() as session:
                setting = await AppSettingRepository(session).get_by_key(KEY)

        except SQLAlchemyError:
            logger.warning('Cannot read the saved proxy protocols; HTTP/2 stays %s', 'on' if self._settings.http2 else 'off', exc_info=True)

            return

        if setting is not None and isinstance(setting.value, dict):
            self._settings.http2 = bool(setting.value.get('http2', True))

    def current(self) -> ProxyProtocols:
        return ProxyProtocols(http2=self._settings.http2)

    async def configure(self, payload: ProxyProtocols) -> ProxyProtocols:
        """
        Save and apply a new choice; tunnels already open keep theirs.
        """

        async with self._session_factory() as session:
            await AppSettingRepository(session).put(KEY, payload.model_dump())
            await session.commit()

        self._settings.http2 = payload.http2

        return self.current()
