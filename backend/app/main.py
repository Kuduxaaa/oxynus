"""
Phantom API application.

`create_app` builds a fully wired FastAPI application. The runtime container
(event bus, scan runner, proxy) lives on `app.state` and is started and
stopped by the lifespan handler, so every application instance, including
test instances, is isolated.
"""

from contextlib import asynccontextmanager
from typing import AsyncIterator, Optional

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.api.errors import register_error_handlers
from app.api.security import OriginGuardMiddleware
from app.api.v1 import api_router
from app.config import Settings, settings as default_settings
from app.database import SessionFactory
from app.runtime.container import Container
from app.utils.logger import logger


def create_app(
    settings:        Optional[Settings] = None,
    session_factory: Optional[async_sessionmaker[AsyncSession]] = None,
) -> FastAPI:
    """
    Build the API application.

    Args:
        settings: Settings to use (defaults to environment settings).
        session_factory: Session factory to use (defaults to the app engine).

    Returns:
        Configured FastAPI application.
    """

    settings = settings or default_settings
    container = Container.build(settings, session_factory or SessionFactory)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        """
        Start and stop the runtime container.
        """

        logger.info('Starting %s %s', settings.PROJECT_NAME, settings.VERSION)
        await container.start()

        try:
            yield

        finally:
            await container.stop()
            logger.info('Stopped %s', settings.PROJECT_NAME)

    app = FastAPI(
        title    = settings.PROJECT_NAME,
        version  = settings.VERSION,
        debug    = settings.DEBUG,
        lifespan = lifespan,
    )

    app.state.container = container

    app.add_middleware(OriginGuardMiddleware, allowed_origins=settings.CORS_ORIGINS)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.ALLOWED_HOSTS)

    app.add_middleware(
        CORSMiddleware,
        allow_origins     = settings.CORS_ORIGINS,
        allow_credentials = False,
        allow_methods     = ['GET', 'POST', 'PUT', 'PATCH', 'DELETE'],
        allow_headers     = ['Content-Type'],
    )

    register_error_handlers(app)
    app.include_router(api_router, prefix=settings.API_V1_PREFIX)

    return app


app = create_app()
