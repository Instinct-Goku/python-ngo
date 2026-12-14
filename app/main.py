"""FastAPI application. The database pool starts and stops with the process."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.api.v1.router import router as v1_router
from app.core.config import get_settings
from app.database.pool import close_pool, init_pool
from app.core.exceptions import add_exception_handlers
from app.database.pool import get_pool
from app.services.auth_service import bootstrap_admin
from app.utils.logging import configure_logging

logger = logging.getLogger("app")


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    init_pool(settings)
    with get_pool().connection() as conn:
        bootstrap_admin(conn)
    try:
        yield
    finally:
        close_pool()


def create_app() -> FastAPI:
    """Build the API app. Business routes are included in later phases."""
    settings = get_settings()
    configure_logging()
    app = FastAPI(title=settings.app_name, version=__version__, lifespan=lifespan)
    if settings.cors_origin_list:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origin_list,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
    app.include_router(v1_router, prefix="/api/v1")
    add_exception_handlers(app)
    logger.info("application configured")
    return app


app = create_app()
