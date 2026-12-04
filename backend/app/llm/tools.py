import asyncio
import json
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace
from itertools import islice
from typing import Annotated

from langchain_core.tools import StructuredTool
from pydantic import Field, ValidationError
from sqlalchemy.orm import Session

from app.analyzer.dependency.graph_query import (
    cycle_details,
    cycle_groups,
    impacted,
    shortest_paths,
)
from app.analyzer.source_loader import load_source
from app.analyzer.types import AnalysisError
from app.core.exceptions import AppError
from app.git.commits import get_commit
from app.git.reader import GitReadError
from app.knowledge.loaders import PRIVATE_CONTENT, files_at, safe_path
from app.knowledge.retrieval import retrieve
from app.models.dependency import DependencyAnalysisRecord
from app.models.git_history import ChangeFileRecord, ComparisonRecord
from app.models.knowledge import KnowledgeBase
from app.models.project import Project
from app.models.structure import StructureAnalysisRecord
from app.repositories.dependency_repository import DependencyRepository
from app.repositories.structure_repository import StructureRepository
from app.schemas.dependency import RELATIONS, GraphQuery, NodeKey
from app.schemas.git_history import FileQuery
from app.schemas.knowledge import SearchFilters, SearchRequest
from app.schemas.llm import ChatRequest, Closed, Id, Scope, UnifiedAnalysisContext
from app.schemas.structure import ChangesQuery, DetailQuery
from app.services.git_history import GitHistoryService
from app.services.knowledge_service import KnowledgeService


def deny():
    return AppError("LLM_SCOPE_DENIED", "资源不属于已授权的项目、分析或提交。", 403)


def safe_content(value: str) -> str:
    if PRIVATE_CONTENT.search(value.replace(r"\"", '"')):
        raise AppError("LLM_SENSITIVE_CONTENT", "内容包含疑似敏感凭证。", 422)
    return value


def json_text(value) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), default=str)


def require_path(path):
    if not path or not safe_path(path):
        raise AppError("LLM_PATH_DENIED", "文件路径超出允许的证据范围。", 403)
    return path


def public_evidence(value):
    if isinstance(value, list):
        return [public_evidence(item) for item in value]
    if isinstance(value, dict):
        for key in (
            "file_path",
            "source_path",
            "source_file",
            "path",
            "old_path",
            "new_path",
        ):
            if isinstance(value.get(key), str):
                require_path(value[key])
        return {key: public_evidence(item) for key, item in value.items()}
    return value


def resolve_scope(session: Session, scope: Scope) -> Scope:
    if not session.get(Project, scope.project_id):
        raise deny()
    ids = scope.model_dump()
    comparison_id = ids["comparison_id"]
    structure_id = ids["structure_analysis_id"]
    if ids["dependency_analysis_id"]:
        dependency = session.get(
            DependencyAnalysisRecord, ids["dependency_analysis_id"]
        )
        if (
            not dependency
            or dependency.project_id != scope.project_id
            or (structure_id and structure_id != dependency.structure_analysis_id)
            or (comparison_id and comparison_id != dependency.comparison_id)
        ):
            raise deny()
        comparison_id = dependency.comparison_id
        structure_id = dependency.structure_analysis_id
    if structure_id:
        structure = session.get(StructureAnalysisRecord, structure_id)
        if not structure or (
            comparison_id and comparison_id != structure.comparison_id
        ):
            raise deny()
        comparison_id = structure.comparison_id
    sha = scope.commit_sha
    if comparison_id:
        comparison = session.get(ComparisonRecord, comparison_id)
        if (
            not comparison
            or comparison.project_id != scope.project_id
            or (
                sha
                and sha
                not in {comparison.base_commit_sha, comparison.target_commit_sha}
            )
        ):
            raise deny()
        sha = sha or comparison.target_commit_sha
    if ids["knowledge_base_id"]:
        kb = session.get(KnowledgeBase, ids["knowledge_base_id"])
        if not kb or kb.project_id != scope.project_id or kb.status == "deleting":
            raise deny()
        sha = sha or kb.default_commit
        if not sha:
            raise AppError("LLM_COMMIT_REQUIRED", "知识检索需要已索引的固定提交。", 422)
    return scope.model_copy(
        update={
            "comparison_id": comparison_id,
            "structure_analysis_id": structure_id,
            "commit_sha": sha,
        }
    )


class ProjectArgs(Closed):
    project_id: Id


class ComparisonArgs(ProjectArgs):
    comparison_id: Id


class ChangeFileArgs(ComparisonArgs):
    file_id: Id


class SourceArgs(ChangeFileArgs):
    start_line: int = Field(default=1, ge=1, le=100000)
    lines: int = Field(default=25, ge=1, le=60)


class StructureArgs(ProjectArgs):
    structure_analysis_id: Id
    file_id: Id | None = None


class SymbolArgs(ProjectArgs):
    structure_analysis_id: Id
    symbol_id: Id


class DependencyArgs(ProjectArgs):
    dependency_analysis_id: Id
    include_change_impact: bool = False


class NodeArgs(DependencyArgs):
    node_key: NodeKey


class PathArgs(NodeArgs):
    target_node_key: NodeKey


class KnowledgeArgs(ProjectArgs):
    knowledge_base_id: Id


class SearchArgs(KnowledgeArgs):
    query: Annotated[str, Field(min_length=1, max_length=500)]
    top_k: int = Field(default=3, ge=1, le=5)


class DocumentArgs(KnowledgeArgs):
    document_id: Id


class ReadEvidence:
    def __init__(self, session, runtime, scope: Scope, request: ChatRequest):
        self.session, self.runtime, self.scope, self.request = (
            session,
            runtime,
            scope,
            request,
        )
        self.git = GitHistoryService(session, runtime.settings)
        self.structure = StructureRepository(session)
        self.dependency = DependencyRepository(session, 10)
        self.knowledge = KnowledgeService(session, runtime.knowledge)
        self.project = session.get(Project, scope.project_id)

    @property
    def side(self):
        if not self.scope.comparison_id:
            return "target"
        comparison = self.session.get(ComparisonRecord, self.scope.comparison_id)
        return (
            "base" if self.scope.commit_sha == comparison.base_commit_sha else "target"
        )

    def project_info(self, args):
        return {
            "project_id": self.project.id,
            "name": self.project.name,
            "language": self.project.language,
            "commit_sha": self.scope.commit_sha,
        }

    def commit(self, args):
        if not self.scope.commit_sha:
            raise AppError("LLM_COMMIT_REQUIRED", "读取提交需要固定 SHA。", 422)
        result = get_commit(self.git.reader(self.project), self.scope.commit_sha)
        return {
            "sha": result.sha,
            "summary": result.summary,
            "parents": result.parent_shas,
        }

    def files(self, args):
        page = self.git.files(args.comparison_id, FileQuery(page_size=10))
        return {
            "total": page.total,
            "items": [
                {
                    "id": row.id,
                    "path": row.new_path or row.old_path,
                    "type": row.change_type,
                }
                for row in page.items
                if safe_path(row.new_path or row.old_path or "")
            ],
        }

    def checked_file(self, args):
        row = self.session.get(ChangeFileRecord, args.file_id)
        if not row or row.comparison_id != args.comparison_id:
            raise deny()
        for value in (row.old_path, row.new_path):
            if value:
                require_path(value)
        return row

    def diff(self, args):
        row = self.checked_file(args)
        comparison = self.session.get(ComparisonRecord, args.comparison_id)
        detail = self.git.file(args.comparison_id, args.file_id)
        patch = safe_content(detail.patch_text or "")
        return {
            "file_id": row.id,
            "path": row.new_path or row.old_path,
            "old_path": row.old_path,
            "new_path": row.new_path,
            "comparison_id": args.comparison_id,
            "base_commit_sha": comparison.base_commit_sha,
            "commit_sha": self.scope.commit_sha,
            "patch": patch[:2500],
            "truncated": row.truncated or len(patch) > 2500,
        }

    def source(self, args):
        row = self.checked_file(args)
        path = require_path(row.old_path if self.side == "base" else row.new_path)
        blob = row.old_blob_sha if self.side == "base" else row.new_blob_sha
        if not blob:
            raise deny()
        try:
            contents = load_source(
                self.git.reader(self.project),
                self.scope.commit_sha,
                path,
                blob,
                min(131072, self.runtime.settings.agentguard_ast_max_file_bytes),
            )
        except AnalysisError as error:
            raise AppError(
                "LLM_SOURCE_UNAVAILABLE", "固定版本的 Python 文件无法读取。", 422
            ) from error
        lines = safe_content(contents).splitlines()
        selected = lines[args.start_line - 1 : args.start_line - 1 + args.lines]
        return {
            "path": path,
            "commit_sha": self.scope.commit_sha,
            "start_line": args.start_line,
            "lines": selected,
        }

    def file_metadata(self, args):
        row = self.checked_file(args)
        return {
            "file_id": row.id,
            "path": row.old_path if self.side == "base" else row.new_path,
            "binary": row.is_binary,
            "change_type": row.change_type,
            "commit_sha": self.scope.commit_sha,
        }

    def symbols(self, args):
        result = self.structure.symbols(
            args.structure_analysis_id,
            DetailQuery(
                page_size=12,
                file_id=args.file_id,
                side=self.side,
            ),
        )
        return [
            row
            for row in result.items
            if row["commit_sha"] == self.scope.commit_sha
            and safe_path(row["file_path"])
        ]

    def symbol(self, args, *, is_class):
        row = self.structure.symbol(args.structure_analysis_id, args.symbol_id)
        if row["commit_sha"] != self.scope.commit_sha:
            raise deny()
        if (
            row["symbol_type"] == "module"
            or (row["symbol_type"] == "class") != is_class
        ):
            raise AppError("LLM_SYMBOL_KIND_MISMATCH", "符号类型与工具不匹配。", 422)
        require_path(row["file_path"])
        return {
            key: row[key]
            for key in (
                "qualified_name",
                "symbol_type",
                "file_path",
                "start_line",
                "end_line",
                "signature",
                "bases",
                "commit_sha",
            )
        }

    def references(self, args, kind):
        result = self.structure.references(
            args.structure_analysis_id,
            DetailQuery(
                page_size=12,
                side=self.side,
                file_id=args.file_id,
            ),
            kind,
        )
        return [row for row in result.items if safe_path(row.get("source_file", ""))]

    def dependency_summary(self, args):
        row = self.dependency.find(args.dependency_analysis_id)
        summary = {
            "commit_sha": self.scope.commit_sha,
            "status": row.status,
            "statistics": row.graph_statistics.get("sides", {}).get(self.side, {}),
        }
        if not args.include_change_impact:
            return summary
        result = self.dependency.result(row.id)
        change_impact = result["sides"].get(self.side, {})
        return {
            **summary,
            "change_impact": {
                "id": result["id"],
                "counts": change_impact.get("counts", {}),
                "items": [
                    {
                        "file_path": item["node"]["file_path"],
                        "symbol_name": item["node"]["qualified_name"],
                        "resolution": item["impact_type"],
                        "depth": item["impact_depth"],
                        "path_names": item["path_names"][:8],
                    }
                    for item in change_impact.get("items", [])[:4]
                    if not item["node"]["file_path"]
                    or safe_path(item["node"]["file_path"])
                ],
                "truncated": result["truncated"]
                or len(change_impact.get("items", [])) > 4,
            },
        }

    def test_files(self, args):
        sources, truncated = files_at(
            self.git.reader(self.project), self.scope.commit_sha
        )
        tests = []
        for source in sources:
            path = source.path
            filename = path.rsplit("/", 1)[-1]
            if (
                safe_path(path)
                and filename.endswith(".py")
                and (filename.startswith("test_") or filename.endswith("_test.py"))
            ):
                tests.append({"path": path, "commit_sha": self.scope.commit_sha})
                if len(tests) == 12:
                    truncated = True
                    break
        return {"items": tests, "truncated": truncated, "candidate_only": True}

    def dependents(self, args):
        return self.dependency.neighborhood(
            args.dependency_analysis_id,
            args.node_key,
            True,
            GraphQuery(side=self.side, page_size=5),
        )

    def impact(self, args):
        graph = self.graph_for(args)
        return impacted(graph, {args.node_key}, list(RELATIONS), 5, 5)

    def paths(self, args):
        graph = self.graph_for(args)
        self.dependency.node(
            args.dependency_analysis_id, self.side, args.target_node_key
        )
        return shortest_paths(
            graph, args.node_key, args.target_node_key, list(RELATIONS), 6, 1
        )

    def graph_for(self, args):
        self.dependency.node(args.dependency_analysis_id, self.side, args.node_key)
        return self.dependency.graph(args.dependency_analysis_id, self.side)

    def cycles(self, args):
        graph = self.dependency.graph(args.dependency_analysis_id, self.side)
        return [
            cycle_details(graph, item, 4) for item in islice(cycle_groups(graph), 2)
        ]

    def search(self, args, *, code_only=False):
        kb = self.knowledge.get(args.knowledge_base_id)
        query = self.request.text if kb.embedding_provider == "openai" else args.query
        result = retrieve(
            self.session,
            self.runtime.knowledge.store,
            self.runtime.settings,
            kb,
            SearchRequest(
                query=query,
                commit_sha=self.scope.commit_sha,
                top_k=args.top_k,
                allow_external=self.request.allow_external_embedding,
                filters=SearchFilters(
                    document_type="source_code" if code_only else None
                ),
            ),
        )
        return {
            "commit_sha": result["commit_sha"],
            "evidence": result["context"]["items"],
            "warnings": result["warnings"],
            **(
                {"code_coverage": result["context"]["code_coverage"]}
                if "code_coverage" in result["context"]
                else {}
            ),
        }

    def document(self, args):
        row = self.knowledge.document(args.knowledge_base_id, args.document_id)
        if row.commit_sha != self.scope.commit_sha:
            raise deny()
        if row.document_type != "analysis":
            require_path(row.file_path)
        return {
            "file_path": row.file_path,
            "commit_sha": row.commit_sha,
            "chunk_count": row.chunk_count,
        }


@dataclass(frozen=True)
class ToolRule:
    name: str
    description: str
    schema: type[Closed]
    handler: Callable
    permission: str = "READ"
    enabled: bool = True
    max_chars: int = 4800

    def public(self):
        return {
            "name": self.name,
            "description": self.description,
            "permission": self.permission,
            "enabled": self.enabled,
            "schema": self.schema.model_json_schema(),
            "max_result_chars": self.max_chars,
        }

    def definition(self):
        return StructuredTool.from_function(
            func=self.handler,
            name=self.name,
            description=self.description,
            args_schema=self.schema,
        )


RULES = (
    ToolRule(
        "get_candidate_test_files",
        "只枚举固定提交中命名符合 Python 测试约定的候选路径。",
        ComparisonArgs,
        ReadEvidence.test_files,
    ),
    ToolRule(
        "get_project_info",
        "读取授权项目的公开元信息。",
        ProjectArgs,
        ReadEvidence.project_info,
    ),
    ToolRule(
        "get_commit_info", "读取授权历史提交摘要。", ProjectArgs, ReadEvidence.commit
    ),
    ToolRule(
        "get_changed_files",
        "列出已选比较中的变更文件。",
        ComparisonArgs,
        ReadEvidence.files,
    ),
    ToolRule(
        "get_git_diff", "查看已选比较中的历史差异。", ChangeFileArgs, ReadEvidence.diff
    ),
    ToolRule(
        "get_source_snippet",
        "查看授权历史 Python 文件的有限行范围。",
        SourceArgs,
        ReadEvidence.source,
    ),
    ToolRule(
        "get_file_metadata",
        "获取历史变更文件的元数据。",
        ChangeFileArgs,
        ReadEvidence.file_metadata,
    ),
    ToolRule(
        "get_file_symbols",
        "列出固定版本的已保存 AST 符号。",
        StructureArgs,
        ReadEvidence.symbols,
    ),
    ToolRule(
        "get_function_definition",
        "读取函数的已保存签名和位置。",
        SymbolArgs,
        lambda reader, args: reader.symbol(args, is_class=False),
    ),
    ToolRule(
        "get_class_definition",
        "读取类的已保存结构和位置。",
        SymbolArgs,
        lambda reader, args: reader.symbol(args, is_class=True),
    ),
    ToolRule(
        "get_import_references",
        "读取固定版本的导入引用。",
        StructureArgs,
        lambda r, a: r.references(a, "imports"),
    ),
    ToolRule(
        "get_call_references",
        "读取固定版本的调用点。",
        StructureArgs,
        lambda r, a: r.references(a, "calls"),
    ),
    ToolRule(
        "get_dependency_summary",
        "读取固定版本依赖分析摘要。",
        DependencyArgs,
        ReadEvidence.dependency_summary,
    ),
    ToolRule(
        "get_direct_dependents",
        "读取节点的直接使用方。",
        NodeArgs,
        ReadEvidence.dependents,
    ),
    ToolRule(
        "get_transitive_impact",
        "有界计算节点的静态影响。",
        NodeArgs,
        ReadEvidence.impact,
        "ANALYZE",
    ),
    ToolRule(
        "find_dependency_path",
        "查找节点间静态依赖路径。",
        PathArgs,
        ReadEvidence.paths,
        "ANALYZE",
    ),
    ToolRule(
        "get_circular_dependencies",
        "查询包含证据的循环组。",
        DependencyArgs,
        ReadEvidence.cycles,
        "ANALYZE",
    ),
    ToolRule(
        "search_project_knowledge",
        "从固定提交检索带出处的知识分块。",
        SearchArgs,
        ReadEvidence.search,
        "ANALYZE",
    ),
    ToolRule(
        "get_related_code_chunks",
        "按查询检索相关的历史代码分块。",
        SearchArgs,
        lambda reader, args: reader.search(args, code_only=True),
        "ANALYZE",
    ),
    ToolRule(
        "get_knowledge_document",
        "读取固定提交内已索引文档的元信息。",
        DocumentArgs,
        ReadEvidence.document,
    ),
)


class ToolRegistry:
    def __init__(self, disabled=()):
        self.rules = {
            rule.name: replace(rule, enabled=False) if rule.name in disabled else rule
            for rule in RULES
        }

    def register(self, rule: ToolRule) -> None:
        if rule.name in self.rules or rule.permission not in {"READ", "ANALYZE"}:
            raise AppError("LLM_TOOL_FORBIDDEN", "工具重名或超出只读权限。", 403)
        self.rules[rule.name] = rule

    def unregister(self, name: str) -> None:
        self.get(name)
        del self.rules[name]

    def get(self, name):
        rule = self.rules.get(name)
        if not rule:
            raise AppError("LLM_TOOL_UNKNOWN", "工具未注册。", 404)
        return rule

    def validate(self, name, arguments, scope=None):
        rule = self.get(name)
        if not rule.enabled or rule.permission not in {"READ", "ANALYZE"}:
            raise AppError("LLM_TOOL_FORBIDDEN", "工具未开放。", 403)
        try:
            values = rule.schema.model_validate(arguments, strict=True)
        except ValidationError as error:
            raise AppError("LLM_TOOL_ARGUMENTS", "工具参数验证失败。", 422) from error
        if scope:
            for name, value in values.model_dump().items():
                if name in Scope.model_fields and value != getattr(scope, name):
                    raise deny()
        return rule, values


class ToolExecutor:
    def __init__(self, runtime):
        self.runtime = runtime
        self.workers = ThreadPoolExecutor(
            max_workers=runtime.settings.agentguard_llm_max_concurrent,
            thread_name_prefix="llm-read",
        )
        self.slots = asyncio.Semaphore(runtime.settings.agentguard_llm_max_concurrent)

    async def execute(self, scope, request, rule, arguments):
        runtime = self.runtime
        async with asyncio.timeout(runtime.settings.agentguard_llm_tool_timeout):
            await self.slots.acquire()
            try:
                future = asyncio.get_running_loop().run_in_executor(
                    self.workers,
                    self.run,
                    scope,
                    request,
                    rule,
                    arguments,
                )
            except BaseException:
                self.slots.release()
                raise

            def release(done):
                self.slots.release()
                if not done.cancelled():
                    done.exception()

            future.add_done_callback(release)
            return await asyncio.shield(future)

    def run(self, scope, request, rule, arguments):
        with self.runtime.database.session() as session:
            try:
                result = rule.handler(
                    ReadEvidence(
                        session, self.runtime, resolve_scope(session, scope), request
                    ),
                    arguments,
                )
                encoded = safe_content(json_text(public_evidence(result)))
            except GitReadError as error:
                raise AppError(
                    "LLM_SOURCE_UNAVAILABLE", "历史 Git 证据不可读。", 422
                ) from error
            if len(encoded) > rule.max_chars:
                # Keep a valid JSON envelope around clipped evidence.
                return json_text(
                    {"partial": True, "excerpt": encoded[: rule.max_chars // 2]}
                )
            return encoded


def build_context(session, runtime, scope, request) -> UnifiedAnalysisContext:
    reader = ReadEvidence(session, runtime, scope, request)
    result = UnifiedAnalysisContext(**scope.model_dump())
    if scope.comparison_id:
        arguments = ComparisonArgs(
            project_id=scope.project_id, comparison_id=scope.comparison_id
        )
        result.changed_files = reader.files(arguments)["items"]
        row = session.get(ComparisonRecord, scope.comparison_id)
        result.git_diff_summary = {
            "base": row.base_commit_sha,
            "target": row.target_commit_sha,
            "statistics": row.statistics,
            "status": row.status,
        }
        result.evidence_references.append(f"comparison:{row.id}")
    if scope.structure_analysis_id:
        row = session.get(StructureAnalysisRecord, scope.structure_analysis_id)
        result.ast_summary = {"statistics": row.statistics, "status": row.status}
        query = ChangesQuery(page_size=12, side=reader.side)
        for change in reader.structure.changes(row.id, query).items:
            symbol = change.get("old_symbol" if reader.side == "base" else "new_symbol")
            if symbol and safe_path(symbol["file_path"]):
                result.changed_symbols.append(
                    {
                        "symbol": symbol["qualified_name"],
                        "file": symbol["file_path"],
                        "change": change["change_type"],
                    }
                )
        result.evidence_references.append(f"structure:{row.id}")
    if scope.dependency_analysis_id:
        arguments = DependencyArgs(
            project_id=scope.project_id,
            dependency_analysis_id=scope.dependency_analysis_id,
        )
        result.dependency_summary = reader.dependency_summary(arguments)
        result.evidence_references.append(f"dependency:{scope.dependency_analysis_id}")
    if scope.knowledge_base_id:
        arguments = SearchArgs(
            project_id=scope.project_id,
            knowledge_base_id=scope.knowledge_base_id,
            query=request.text[:500],
            top_k=3,
        )
        retrieved = reader.search(arguments)
        result.retrieved_knowledge = retrieved["evidence"]
        result.code_coverage = retrieved.get("code_coverage")
        result.limitations.extend(retrieved["warnings"])
        result.evidence_references.extend(
            row["evidence_id"] for row in result.retrieved_knowledge
        )
    if not result.evidence_references:
        result.limitations.append("此请求未提供已保存的分析证据。")
    else:
        missing = [
            name
            for name, ident in (
                ("Git", scope.comparison_id),
                ("AST", scope.structure_analysis_id),
                ("依赖", scope.dependency_analysis_id),
                ("RAG", scope.knowledge_base_id),
            )
            if ident is None
        ]
        if missing:
            result.limitations.append("未提供以下证据来源：" + "、".join(missing))
    if any(
        section and section.get("status") != "completed"
        for section in (
            result.git_diff_summary,
            result.ast_summary,
            result.dependency_summary,
        )
    ):
        result.limitations.append("历史分析覆盖不完整；静态候选关系仍需核验。")
    return result
