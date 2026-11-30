from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from threading import BoundedSemaphore

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import OperationalError

from app.api.router import api_router, root_router
from app.core.config import Settings, get_settings
from app.core.database import MIGRATION_COMMAND, Database, project_schema_available
from app.core.exceptions import register_exception_handlers
from app.core.logging import application_logging
from app.llm.service import LLMService
from app.services.knowledge_indexer import KnowledgeRuntime


def create_app(settings: Settings | None = None) -> FastAPI:
    config = settings if settings is not None else get_settings()

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        with application_logging(config) as logger:
            database = Database(config)
            knowledge = KnowledgeRuntime(database, config)
            llm = LLMService(database, config, knowledge)
            application.state.logger = logger
            application.state.database = database
            application.state.knowledge = knowledge
            application.state.llm = llm
            try:
                try:
                    database.init_database()
                    knowledge.recover()
                    llm.recover()
                    with database.engine.connect() as connection:
                        if not project_schema_available(connection):
                            logger.warning(
                                "Project schema missing; run %s in backend",
                                MIGRATION_COMMAND,
                            )
                except (OperationalError, OSError):
                    logger.exception("Database initialization failed")
                logger.info("Backend started")
                yield
            finally:
                await llm.close()
                knowledge.stop()
                database.close_database()
                logger.info("Backend stopped; database engine disposed")

    application = FastAPI(
        title=config.app_name,
        version=config.app_version,
        description="AgentGuard 本地后端服务",
        lifespan=lifespan,
    )
    application.state.settings = config
    application.state.graph_slots = BoundedSemaphore(
        config.agentguard_graph_max_concurrent
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=config.cors_origins,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["Accept", "Content-Type"],
    )
    register_exception_handlers(application)
    application.include_router(root_router)
    application.include_router(api_router, prefix=config.api_prefix)
    return application
