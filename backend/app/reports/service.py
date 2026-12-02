import hashlib
import html
import json
import os
from contextlib import suppress
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import UUID, uuid4

from sqlalchemy import func, inspect, select, text
from sqlalchemy.orm import defer

from app.approvals.policy import CREATE
from app.core.exceptions import AppError
from app.models.project import utc_now
from app.models.report import ReportArtifact, ReportCatalog
from app.reports.adapters import KINDS, ReportAdapters, absent
from app.tasks.repository import utc

FORMATS = {
    "json": ("json", "application/json"),
    "markdown": ("md", "text/markdown"),
    "html": ("html", "text/html"),
}
SCHEMA_VERSION = "1.0"
RENDERER_VERSION = "1.1"
SECTION_NAMES = {
    "git": "代码变更",
    "ast": "代码结构",
    "dependency": "依赖影响",
    "workflow": "Agent 工作流",
    "risk": "风险与证据",
    "knowledge": "知识来源",
    "test_plan": "测试计划",
    "test_execution": "测试状态",
    "approval": "人工审批",
    "remediation": "修复验证",
}
MARKDOWN_ENTITIES = str.maketrans(
    {symbol: f"&#{ord(symbol)};" for symbol in "\\|`[]()!*_~"}
)


def checksum(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return json.dumps(
        value,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def integrity_error():
    return AppError("REPORT_INTEGRITY", "报告内容或导出产物的摘要校验失败。", 409)


def meta(row):
    return {
        "id": row.id,
        "group_id": row.group_id,
        "report_type": row.report_type,
        "project_id": row.project_id,
        "comparison_id": row.comparison_id,
        "base_commit": row.base_commit,
        "target_commit": row.target_commit,
        "source_id": row.source_id,
        "title": row.title,
        "version": row.version,
        "schema_version": row.schema_version,
        "report_status": "COMPLETED",
        "completeness": row.completeness,
        "content_hash": row.content_hash,
        "limitations": row.limitations,
        "generated_at": utc(row.generated_at),
        "generated_by": row.generated_by,
    }


def artifact_data(row):
    return {
        "format": row.format,
        "hash": row.digest,
        "size": row.size,
        "renderer_version": row.renderer_version,
        "created_at": utc(row.created_at),
    }


def table_data(section):
    data = section.get("data", {})
    if section["kind"] == "risk":
        return ["发现", "等级", "证据"], [
            [item["title"], item["score"]["severity"], "、".join(item["evidence_refs"])]
            for item in data.get("findings", [])
        ]
    if section["kind"] in {"test_plan", "test_execution"}:
        return ["优先级", "测试目标", "来源", "状态"], [
            [item["priority"], item["objective"], item["kind"], item["status"]]
            for item in data.get("items", [])
        ]
    return [], []


def table(section, format):
    headers, rows = table_data(section)
    if not rows:
        return ""
    if format == "markdown":

        def line(values):
            cells = [
                html.escape(str(value))
                .translate(MARKDOWN_ENTITIES)
                .replace("\n", " ")
                .replace("\r", " ")
                for value in values
            ]
            return "| " + " | ".join(cells) + " |"

        return "\n".join(
            [line(headers), line(["---"] * len(headers)), *(line(row) for row in rows)]
        )
    head = "".join(f"<th>{html.escape(value)}</th>" for value in headers)
    body = "".join(
        "<tr>"
        + "".join(f"<td>{html.escape(str(value))}</td>" for value in row)
        + "</tr>"
        for row in rows
    )
    return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"


def render(raw, format):
    if format == "json":
        return raw
    snapshot = json.loads(raw)
    title = snapshot["title"]
    scope = json.dumps(
        {
            "report_id": snapshot.get("report_id"),
            "report_version": snapshot.get("report_version"),
            **snapshot["scope"],
        },
        ensure_ascii=False,
        indent=2,
    )
    blocks = [
        (
            SECTION_NAMES.get(section["kind"], section["kind"]),
            json.dumps(section, ensure_ascii=False, indent=2),
            table(section, format),
        )
        for section in snapshot["sections"]
    ]
    limits = json.dumps(snapshot["limitations"], ensure_ascii=False)
    if format == "markdown":
        chunks = ["# AgentGuard 报告"]
        for heading, block, rows in [
            ("摘要", title, ""),
            ("范围", scope, ""),
            *blocks,
            ("限制", limits, ""),
        ]:
            chunks.append(
                "## "
                + heading
                + "\n\n"
                + (rows + "\n\n" if rows else "")
                + "\n".join("    " + line for line in block.splitlines())
            )
        return ("\n\n".join(chunks) + "\n").encode("utf-8")
    parts = [
        '<!doctype html><html lang="zh-CN"><meta charset="utf-8">',
        '<meta http-equiv="Content-Security-Policy" content="default-src '
        '&#39;none&#39;; style-src &#39;unsafe-inline&#39;">',
        "<title>AgentGuard 报告</title><style>",
        "body{max-width:960px;margin:auto;padding:24px;color:#203149;",
        "font:16px system-ui}pre{white-space:pre-wrap;overflow-wrap:anywhere;",
        "background:#edf3f8;padding:12px}h2{border-bottom:1px solid #879caf}",
        "section{margin:24px 0}",
        "table{border-collapse:collapse;width:100%}th,td{border:1px solid #bdccd5;",
        "text-align:left;padding:6px;overflow-wrap:anywhere}",
        "@media print{pre{background:white}body{padding:0}}</style><main>",
        f"<h1>{html.escape(title)}</h1>",
    ]
    for heading, block, rows in [("范围", scope, ""), *blocks, ("限制", limits, "")]:
        parts.append(
            f"<section><h2>{html.escape(heading)}</h2>{rows}"
            f"<pre>{html.escape(block)}</pre></section>"
        )
    return ("".join(parts) + "</main></html>").encode("utf-8")


class UnifiedReportService:
    def __init__(self, state):
        self.state = state
        self.db, self.settings = state.database, state.settings
        self.directory = state.approvals.directory
        self.adapters = ReportAdapters(state)

    @staticmethod
    def ready(db):
        if not inspect(db.connection()).has_table("report_catalog"):
            raise AppError("REPORT_UNAVAILABLE", "请先运行数据库迁移。", 503)

    def visibility(self, actor, owner):
        return (
            ReportCatalog.project_id.in_(self.directory.projects(actor))
            & (ReportCatalog.generated_by == actor)
            & (ReportCatalog.owner_hash == owner)
        )

    def owned(self, db, ident, actor, owner, *, include_snapshot=True):
        self.ready(db)
        stmt = select(ReportCatalog).where(
            ReportCatalog.id == str(ident), self.visibility(actor, owner)
        )
        if not include_snapshot:
            stmt = stmt.options(defer(ReportCatalog.snapshot, raiseload=True))
        row = db.scalar(stmt)
        if not row:
            raise absent()
        return row

    def validate_build(self, project, params, actor, owner):
        self.directory.require(actor, project, CREATE)
        with self.db.session() as db:
            self.ready(db)
            self.adapters.scope(db, project, params, actor, owner)

    def validate_export(self, project, params, actor, owner):
        with self.db.session() as db:
            if (
                self.owned(
                    db, params.report_id, actor, owner, include_snapshot=False
                ).project_id
                != project
            ):
                raise absent()

    def sanitize(self, value):
        if isinstance(value, str):
            try:
                self.state.llm.guard_text(value)
            except AppError:
                return "[敏感内容已隐藏]"
            return value
        if isinstance(value, list):
            return [self.sanitize(item) for item in value]
        if isinstance(value, dict):
            return {
                self.sanitize(key): self.sanitize(item) for key, item in value.items()
            }
        return value

    def check_limit(self, data):
        if len(data) > self.settings.agentguard_report_max_size_mb * 1024**2:
            raise AppError("REPORT_SIZE_LIMIT", "报告超过导出大小限制。", 422)
        return data

    def generate(self, ctx, params):
        ctx.checkpoint("REPORT_SOURCES", 0, 2)
        with self.db.session() as db:
            prior = db.scalar(
                select(ReportCatalog).where(ReportCatalog.task_id == ctx.task_id)
            )
            if prior:
                return self.reference(prior)
            scoped, sections = self.adapters.build(
                db, ctx.project_id, params, ctx.actor, ctx.owner_hash
            )
            comp = scoped.comparison
            invariant = {
                "project_id": scoped.project.id,
                "project_name": scoped.project.name,
                "comparison_id": comp.id,
                "base_commit": comp.base_commit_sha,
                "target_commit": comp.target_commit_sha,
            }
            comparison_id, base, target = (
                comp.id,
                comp.base_commit_sha,
                comp.target_commit_sha,
            )
        unavailable = [
            item["kind"] for item in sections if item["status"] == "UNAVAILABLE"
        ]
        incomplete = [
            item["kind"]
            for item in sections
            if item["status"]
            in {
                "NOT_RUN",
                "PARTIAL",
                "BLOCKED",
                "FAILED",
                "PARTIALLY_VERIFIED",
                "PENDING",
                "IN_REVIEW",
                "EXPIRED",
                "CANCELLED",
                "TIMEOUT",
            }
        ]
        limitations = [
            ["章节缺少所选来源", unavailable],
            ["章节包含部分证据或未执行事项", incomplete],
        ]
        limitations = [
            f"{label} · {'、'.join(values)}" for label, values in limitations if values
        ]
        title = KINDS[params.report_type][0]
        content = self.sanitize(
            {
                "schema_version": SCHEMA_VERSION,
                "report_type": params.report_type,
                "title": title,
                "scope": invariant,
                "sections": sections,
                "limitations": limitations,
            }
        )
        group = checksum(
            canonical(
                [
                    ctx.actor,
                    ctx.owner_hash,
                    ctx.project_id,
                    params.report_type,
                    params.source_id,
                ]
            )
        )
        ctx.checkpoint("REPORT_PERSIST", 1, 2)
        with self.db.session() as db:
            db.execute(text("BEGIN IMMEDIATE"))
            prior = db.scalar(
                select(ReportCatalog).where(ReportCatalog.task_id == ctx.task_id)
            )
            if prior:
                return self.reference(prior)
            version = (
                db.scalar(
                    select(func.max(ReportCatalog.version)).where(
                        ReportCatalog.group_id == group
                    )
                )
                or 0
            ) + 1
            ident = str(uuid4())
            generated_at = utc_now()
            raw = self.check_limit(
                canonical(
                    {
                        **content,
                        "report_id": ident,
                        "report_version": version,
                        "generated_at": utc(generated_at).isoformat(),
                    }
                )
            )
            row = ReportCatalog(
                id=ident,
                generated_at=generated_at,
                group_id=group,
                task_id=ctx.task_id,
                project_id=ctx.project_id,
                comparison_id=comparison_id,
                base_commit=base,
                target_commit=target,
                report_type=params.report_type,
                source_id=params.source_id,
                title=title,
                version=version,
                schema_version=SCHEMA_VERSION,
                completeness="PARTIAL" if limitations else "COMPLETE",
                generated_by=ctx.actor,
                owner_hash=ctx.owner_hash,
                snapshot=raw.decode("utf-8"),
                content_hash=checksum(raw),
                limitations=limitations,
            )
            db.add(row)
            db.commit()
            return self.reference(row)

    @staticmethod
    def reference(row):
        return {
            "kind": "unified_report",
            "id": row.id,
            "path": f"/reports?report={row.id}",
            "comparison_id": row.comparison_id,
            "commit_sha": row.target_commit,
            "business_status": row.completeness,
        }

    def verified(self, row):
        raw = self.check_limit(row.snapshot.encode("utf-8"))
        if checksum(raw) != row.content_hash:
            raise integrity_error()
        return raw

    def destination(self, row, format, create=False):
        root = self.settings.agentguard_report_output_dir.absolute()
        if root.resolve() != root:
            raise integrity_error()
        if create:
            root.mkdir(parents=True, exist_ok=True)
        path = root
        for part in (str(int(row.project_id)), str(UUID(row.id))):
            path /= part
            if path.resolve() != path:
                raise integrity_error()
            if create:
                path.mkdir(exist_ok=True)
        result = path / ("report." + FORMATS[format][0])
        if result.resolve() != result:
            raise integrity_error()
        return result

    def export(self, ctx, params):
        ctx.checkpoint("REPORT_EXPORT", 0, 1)
        with self.db.session() as db:
            db.execute(text("BEGIN IMMEDIATE"))
            row = self.owned(db, params.report_id, ctx.actor, ctx.owner_hash)
            raw = self.verified(row)
            output = self.check_limit(render(raw, params.format))
            path = self.destination(row, params.format, create=True)
            previous = self.artifact(db, row.id, params.format)
            if previous:
                self.read_artifact(row, previous)
                return self.reference(row)
            temporary = None
            try:
                with NamedTemporaryFile(
                    mode="wb", dir=path.parent, prefix=".report-", delete=False
                ) as stream:
                    temporary = Path(stream.name)
                    stream.write(output)
                    stream.flush()
                    os.fsync(stream.fileno())
                os.replace(temporary, path)
                db.add(
                    ReportArtifact(
                        report_id=row.id,
                        format=params.format,
                        digest=checksum(output),
                        size=len(output),
                        renderer_version=RENDERER_VERSION,
                    )
                )
                db.commit()
            finally:
                if temporary is not None:
                    with suppress(FileNotFoundError):
                        temporary.unlink()
            return self.reference(row)

    @staticmethod
    def artifact(db, ident, format):
        return db.scalar(
            select(ReportArtifact).where(
                ReportArtifact.report_id == ident, ReportArtifact.format == format
            )
        )

    def read_artifact(self, row, artifact):
        path = self.destination(row, artifact.format)
        try:
            with path.open("rb") as stream:
                data = stream.read(
                    self.settings.agentguard_report_max_size_mb * 1024**2 + 1
                )
        except OSError as error:
            raise integrity_error() from error
        if len(data) != artifact.size or checksum(data) != artifact.digest:
            raise integrity_error()
        return data
