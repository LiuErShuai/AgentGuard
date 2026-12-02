from dataclasses import dataclass, field
from hashlib import sha256

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import aliased

from app.agents.schemas import AgentGuardAnalysisReport
from app.core.exceptions import AppError
from app.knowledge.loaders import PRIVATE_CONTENT, safe_path
from app.llm.tools import json_text, resolve_scope
from app.models.dependency import DependencyAnalysisRecord, ImpactResultRecord
from app.models.git_history import ChangeFileRecord, ComparisonRecord
from app.models.knowledge import KnowledgeDocument
from app.models.project import Project
from app.models.structure import (
    CodeSymbolRecord,
    StructureAnalysisRecord,
    SymbolChangeRecord,
)
from app.models.workflow import AgentFinding, WorkflowEvidence
from app.risk_engine.schemas import RiskEvidence
from app.schemas.llm import Scope


def digest(value):
    return sha256(json_text(value).encode()).hexdigest()


def public_path(value):
    if not isinstance(value, str):
        return None
    value = value.strip().replace("\\", "/").removeprefix("./")
    return value if len(value) <= 1024 and safe_path(value) else None


def safe_text(value, limit=400):
    if not isinstance(value, str) or PRIVATE_CONTENT.search(value):
        return ""
    return value.strip()[:limit]


@dataclass
class RiskContext:
    project_id: int
    project_name: str
    comparison_id: int
    commit_sha: str
    run_id: str
    run_status: str
    git: dict
    git_complete: bool = True
    ast_complete: bool = False
    dep_complete: bool = False
    files: list[dict] = field(default_factory=list)
    symbols: list[dict] = field(default_factory=list)
    impacts: list[dict] = field(default_factory=list)
    dependency: dict | None = None
    test: dict | None = None
    evidence: dict[str, RiskEvidence] = field(default_factory=dict)
    candidates: list[dict] = field(default_factory=list)
    limitations: list[str] = field(default_factory=list)
    comparison_ref: str = ""
    dependency_ref: str | None = None

    def add(self, source, source_id, summary, *, path=None, symbol=None, metadata=None):
        ident = (
            f"ev10_{digest([self.project_id, self.commit_sha, source, source_id])[:24]}"
        )
        self.evidence[ident] = RiskEvidence(
            evidence_id=ident,
            project_id=self.project_id,
            commit_sha=self.commit_sha,
            source_type=source,
            source_id=str(source_id),
            file_path=path,
            symbol_name=symbol,
            content_summary=summary,
            metadata=metadata or {},
        )
        return ident


def read_inputs(session, run):
    if run.status not in {"COMPLETED", "PARTIAL"} or not run.report:
        raise AppError("RISK_WORKFLOW_UNAVAILABLE", "请选择已有终态报告的工作流。", 409)
    try:
        report = AgentGuardAnalysisReport.model_validate(run.report)
        scope = resolve_scope(session, Scope.model_validate(run.scope))
    except (ValidationError, AppError) as error:
        raise AppError(
            "RISK_INVALID_WORKFLOW_SCOPE", "工作流输入已失效或范围不一致。", 409
        ) from error
    expected = (run.project_id, run.comparison_id, run.commit_sha)
    if (
        expected != (scope.project_id, scope.comparison_id, scope.commit_sha)
        or expected != (report.project_id, report.comparison_id, report.commit_sha)
        or str(report.workflow_run_id) != run.id
    ):
        raise AppError(
            "RISK_INVALID_WORKFLOW_SCOPE", "工作流与报告的项目、比较或提交不一致。", 409
        )
    comparison = session.get(ComparisonRecord, run.comparison_id)
    if comparison.target_commit_sha != run.commit_sha:
        raise AppError(
            "RISK_INVALID_WORKFLOW_SCOPE", "工作流没有绑定比较的目标提交。", 409
        )
    return report, scope, comparison


def add_git(session, ctx, record):
    stats = record.statistics or {}
    ctx.git = {
        key: value
        for key, value in stats.items()
        if isinstance(value, int) and not isinstance(value, bool)
    }
    ctx.git_complete = record.status == "completed" and "total_files" in ctx.git
    ctx.comparison_ref = ctx.add(
        "GIT_DIFF",
        f"comparison:{record.id}",
        "历史 Git 比较统计。",
        metadata={
            "base_sha": record.base_commit_sha,
            "status": record.status,
            **ctx.git,
        },
    )
    query = select(ChangeFileRecord).where(ChangeFileRecord.comparison_id == record.id)
    rows = list(session.scalars(query.order_by(ChangeFileRecord.id).limit(251)))
    if len(rows) > 250:
        ctx.limitations.append("变更文件明细限于前 250 条。")
        ctx.git_complete = False
    for row in rows[:250]:
        path = public_path(row.new_path or row.old_path)
        if not path:
            continue
        data = {
            "id": row.id,
            "path": path,
            "change": row.change_type,
            "additions": row.additions,
            "deletions": row.deletions,
            "module": path.removesuffix(".py").replace("/", ".")
            if path.endswith(".py")
            else None,
        }
        data["ref"] = ctx.add(
            "GIT_DIFF",
            f"file:{row.id}",
            "已保存的变更文件元数据。",
            path=path,
            metadata=data,
        )
        ctx.files.append(data)
    ctx.git["modules"] = len({row["module"] for row in ctx.files if row["module"]})


def symbol_info(change, symbol, path, before=None):
    payloads = [symbol.payload]
    if before and before.id != symbol.id:
        payloads.append(before.payload)
    kinds = [
        safe_text(str(item.get("expression", "")), 120).split("(", 1)[0]
        for item in [
            *change.details.get("added_calls", []),
            *change.details.get("removed_calls", []),
        ][:40]
        if isinstance(item, dict)
    ]
    decorators = [
        safe_text(item, 100).split("(", 1)[0]
        for payload in payloads
        for item in payload.get("decorators", [])[:10]
    ]
    bases = [
        safe_text(item, 100)
        for payload in payloads
        for item in payload.get("bases", [])[:10]
        if isinstance(item, str)
    ]
    members_changed = any(
        bool(value)
        for key, value in change.details.items()
        if key.startswith(("added_", "removed_", "changed_"))
        and key.endswith(("attributes", "children"))
    )
    return {
        "id": change.id,
        "path": path,
        "symbol": safe_text(symbol.qualified_name, 180),
        "kind": change.symbol_type,
        "change": change.change_type,
        "calls": [item for item in kinds if item],
        "route": any(
            item.rsplit(".", 1)[-1]
            in {"get", "post", "put", "patch", "delete", "route", "api_route"}
            for item in decorators
        ),
        "data_model": any(
            "BaseModel" in item or item.endswith(("Base", "Model", "Schema"))
            for item in bases
        ),
        "members": members_changed,
        **{
            key: bool(change.details.get(key))
            for key in (
                "signature_changed",
                "decorators_changed",
                "inheritance_changed",
                "body_changed",
            )
        },
    }


def add_symbols(session, ctx, scope, comparison):
    if not scope.structure_analysis_id:
        ctx.limitations.append("缺少绑定目标比较的 AST 结构分析。")
        return
    analysis = session.get(StructureAnalysisRecord, scope.structure_analysis_id)
    ctx.ast_complete = analysis.status == "completed"
    old, new = aliased(CodeSymbolRecord), aliased(CodeSymbolRecord)
    stmt = (
        select(SymbolChangeRecord, old, new)
        .outerjoin(old, SymbolChangeRecord.old_symbol_id == old.id)
        .outerjoin(new, SymbolChangeRecord.new_symbol_id == new.id)
        .where(
            SymbolChangeRecord.structure_analysis_id == analysis.id,
            SymbolChangeRecord.change_type != "unchanged",
        )
        .order_by(SymbolChangeRecord.id)
        .limit(251)
    )
    rows = list(session.execute(stmt))
    if len(rows) > 250:
        ctx.ast_complete = False
        ctx.limitations.append("结构变化明细限于前 250 条。")
    for change, before, after in rows[:250]:
        if (
            after
            and (after.project_id, after.commit_sha) != (ctx.project_id, ctx.commit_sha)
        ) or (
            before
            and (before.project_id, before.commit_sha)
            != (ctx.project_id, comparison.base_commit_sha)
        ):
            ctx.ast_complete = False
            continue
        symbol = after or before
        path = public_path(symbol.file_path) if symbol else None
        if not path or change.change_type == "unknown":
            continue
        data = symbol_info(change, symbol, path, before)
        data["ref"] = ctx.add(
            "AST",
            f"symbol_change:{change.id}",
            "结构分析记录的符号变更。",
            path=path,
            symbol=data["symbol"],
            metadata=data,
        )
        ctx.symbols.append(data)


def add_dependency(session, ctx, scope):
    if not scope.dependency_analysis_id:
        ctx.limitations.append("缺少绑定目标比较的依赖分析。")
        return
    record = session.get(DependencyAnalysisRecord, scope.dependency_analysis_id)
    result = session.scalar(
        select(ImpactResultRecord).where(
            ImpactResultRecord.analysis_id == record.id,
            ImpactResultRecord.impact_type == "change",
        )
    )
    affected = (
        (result.result_json.get("sides", {}).get("target") or {}) if result else {}
    )
    if not affected:
        ctx.limitations.append("依赖分析没有可使用的目标侧影响统计。")
        return
    counts = affected.get("counts", {})
    stats = record.graph_statistics.get("sides", {})
    ctx.dependency = {
        key: max(0, int(counts.get(key, 0)))
        for key in ("direct", "transitive", "candidate")
    }
    ctx.dependency["cycle_delta"] = int(
        stats.get("target", {}).get("circular_dependency_groups", 0)
    ) - int(stats.get("base", {}).get("circular_dependency_groups", 0))
    ctx.dep_complete = record.status == "completed" and not affected.get("truncated")
    ctx.dependency_ref = ctx.add(
        "DEPENDENCY",
        f"impact:{result.id}",
        "目标提交依赖传播统计。",
        metadata=ctx.dependency,
    )
    for index, item in enumerate(affected.get("items", [])[:80]):
        node = item.get("node") or {}
        path = public_path(node.get("file_path"))
        if node.get("file_path") and not path:
            continue
        symbol = safe_text(node.get("qualified_name"), 180)
        module = safe_text(node.get("module_name"), 180) or symbol
        if not module:
            continue
        path_names = [
            label
            for val in item.get("path_names", [])[:10]
            if (label := safe_text(val, 180))
        ]
        data = {
            "path": path,
            "symbol": symbol,
            "module": module,
            "path_names": path_names,
            "impact_type": item.get("impact_type"),
            "depth": item.get("impact_depth"),
        }
        data["ref"] = ctx.add(
            "DEPENDENCY",
            f"impact:{result.id}:{index}",
            "静态依赖传播路径。",
            path=path,
            symbol=symbol,
            metadata=data,
        )
        ctx.impacts.append(data)


def verified_workflow_evidence(session, run, report, ctx, scope):
    manifest = {
        item.evidence_id: item.model_dump(mode="json")
        for item in report.evidence_registry
    }
    rows = session.scalars(
        select(WorkflowEvidence).where(WorkflowEvidence.run_id == run.id).limit(251)
    )
    for row in rows:
        raw = row.evidence
        if raw != manifest.get(row.evidence_id):
            continue
        item = RiskEvidence.model_validate(raw)
        if (item.project_id, item.commit_sha) != (ctx.project_id, ctx.commit_sha):
            continue
        if item.file_path and not public_path(item.file_path):
            continue
        if item.source_type == "KNOWLEDGE":
            doc_id = item.metadata.get("document_id")
            if not isinstance(doc_id, int):
                continue
            doc = session.get(KnowledgeDocument, doc_id)
            if not doc or (
                doc.project_id,
                doc.commit_sha,
                doc.knowledge_base_id,
                doc.file_path,
                doc.index_status,
            ) != (
                ctx.project_id,
                ctx.commit_sha,
                scope.knowledge_base_id,
                item.file_path,
                "completed",
            ):
                continue
            if item.metadata.get("chunk_id") not in doc.chunk_ids:
                continue
        ctx.evidence[item.evidence_id] = item.model_copy(
            update={
                "content_summary": safe_text(item.content_summary)
                or "已发布的工作流证据。",
            }
        )


def load_context(session, run, protect):
    report, scope, git = read_inputs(session, run)
    project = session.get(Project, run.project_id)
    ctx = RiskContext(
        run.project_id,
        safe_text(project.name, 100),
        git.id,
        run.commit_sha,
        run.id,
        run.status,
        {},
    )
    add_git(session, ctx, git)
    add_symbols(session, ctx, scope, git)
    add_dependency(session, ctx, scope)
    verified_workflow_evidence(session, run, report, ctx, scope)
    published = {
        item.finding_id: item.model_dump(mode="json") for item in report.risk_findings
    }
    for row in session.scalars(
        select(AgentFinding).where(AgentFinding.run_id == run.id).limit(100)
    ):
        if row.finding == published.get(row.finding_id):
            try:
                protect(json_text(row.finding))
            except AppError:
                continue
            ctx.candidates.append(row.finding)
    test = report.specialist_results.get("test_impact")
    if test:
        refs = [ref for ref in test.get("evidence_refs", []) if ref in ctx.evidence]
        proven_files = {
            item.file_path
            for item in ctx.evidence.values()
            if item.source_type == "TEST"
        }
        ctx.test = {
            "candidate_files": [
                path
                for val in test.get("related_test_files", [])
                if (path := public_path(val)) in proven_files
            ],
            "confirmed_files": [],
            "status": "UNMAPPED",
            "evidence_refs": refs,
            "limitations": [
                "Phase 09 提供静态测试候选，缺少已确认的测试映射或覆盖数据。"
            ],
        }
    ctx.limitations.extend(safe_text(item, 250) for item in report.limitations[:16])
    if run.status == "PARTIAL":
        ctx.limitations.append("上游多 Agent 分析为部分完成。")
    return ctx
