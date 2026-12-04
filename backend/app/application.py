from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from threading import BoundedSemaphore

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import OperationalError

from app.agents.service import WorkflowService
from app.api.router import api_router, root_router
from app.approvals.runtime import ApprovalRuntime
from app.approvals.service import ApprovalEngine
from app.core.config import Settings, get_settings
from app.core.database import MIGRATION_COMMAND, Database, project_schema_available
from app.core.exceptions import register_exception_handlers
from app.core.logging import application_logging
from app.core.request_limits import RequestBodyLimit
from app.llm.service import LLMService
from app.remediation.service import RemediationService
from app.reports.service import UnifiedReportService
from app.reports.statistics import UnifiedStatistics
from app.risk_engine.service import RiskService
from app.services.knowledge_indexer import KnowledgeRuntime
from app.tasks.handlers import BusinessHandlers
from app.tasks.repository import TaskRepository
from app.tasks.scheduler import TaskScheduler


def create_app(
    settings: Settings | None = None, *, root_identity: bool = True
) -> FastAPI:
    config = settings if settings is not None else get_settings()

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        with application_logging(config) as logger:
            database = Database(config)
            knowledge = KnowledgeRuntime(database, config)
            llm = LLMService(database, config, knowledge)
            workflows = WorkflowService(database, config, llm)
            application.state.logger = logger
            application.state.database = database
            application.state.knowledge = knowledge
            application.state.llm = llm
            application.state.workflows = workflows
            application.state.risk = RiskService(database, config, llm, workflows)
            approvals = ApprovalEngine(database, config, application.state.risk)
            approval_runtime = ApprovalRuntime(approvals, workflows)
            application.state.approvals = approvals
            application.state.remediation = RemediationService(approvals, llm)
            application.state.approval_runtime = approval_runtime
            application.state.reports = UnifiedReportService(application.state)
            application.state.statistics = UnifiedStatistics(application.state)
            handlers = BusinessHandlers(application.state).registry()
            task_repo = TaskRepository(database, approvals.directory, config)
            application.state.tasks = TaskScheduler(
                task_repo,
                handlers,
                {
                    "GIT": 2,
                    "AST": config.agentguard_ast_max_concurrent,
                    "GRAPH": config.agentguard_graph_max_concurrent,
                    "REPORT": config.agentguard_report_max_concurrent,
                    "GENERAL": config.agentguard_task_max_concurrent,
                    "AGENT": config.agentguard_langgraph_max_active_workflows,
                    "LLM": config.agentguard_llm_max_concurrent,
                    "EMBEDDING": config.agentguard_kb_max_concurrent,
                },
            )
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
                except (OperationalError, OSError) as error:
                    logger.error(
                        "Database initialization failed (%s)", type(error).__name__
                    )
                model_health = await llm.manager.health(probe=False)
                if model_health["status"] != "ready":
                    logger.warning(
                        "Model configuration unavailable (%s): %s",
                        model_health["code"],
                        model_health["message"],
                    )
                logger.info("Backend started")
                async with workflows.startup():
                    async with approval_runtime.startup():
                        async with application.state.tasks.startup():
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
        RequestBodyLimit, max_bytes=config.agentguard_max_request_bytes
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=config.cors_origins,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=[
            "Accept",
            "Authorization",
            "Content-Type",
            "Last-Event-ID",
            "X-AgentGuard-Workflow-Owner",
        ],
    )
    register_exception_handlers(application)
    if root_identity:
        application.include_router(root_router)
    application.include_router(api_router, prefix=config.api_prefix)
    return application
