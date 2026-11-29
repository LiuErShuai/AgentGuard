from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import OperationalError

from app.api.router import api_router, root_router
from app.core.config import Settings, get_settings
from app.core.database import Database
from app.core.exceptions import register_exception_handlers
from app.core.logging import application_logging


def create_app(settings: Settings | None = None) -> FastAPI:
    config = settings if settings is not None else get_settings()

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        with application_logging(config) as logger:
            database = Database(config)
            application.state.logger = logger
            application.state.database = database
            try:
                try:
                    database.init_database()
                except (OperationalError, OSError):
                    logger.exception("Database initialization failed")
                logger.info("Backend started")
                yield
            finally:
                database.close_database()
                logger.info("Backend stopped; database engine disposed")

    application = FastAPI(
        title=config.app_name,
        version=config.app_version,
        description="AgentGuard 本地后端服务",
        lifespan=lifespan,
    )
    application.state.settings = config
    application.add_middleware(
        CORSMiddleware,
        allow_origins=config.cors_origins,
        allow_methods=["GET"],
        allow_headers=["Accept", "Content-Type"],
    )
    register_exception_handlers(application)
    application.include_router(root_router)
    application.include_router(api_router, prefix=config.api_prefix)
    return application
