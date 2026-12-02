from collections import Counter
from dataclasses import asdict
from threading import Lock
from time import monotonic

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.analyzer.isolation import OUTPUT_BYTES, run_isolated
from app.analyzer.python_ast import family
from app.analyzer.source_loader import load_source, python_path
from app.analyzer.types import (
    ANALYZER_VERSION,
    PARSER_VERSION,
    AnalysisError,
    Limits,
    limit_exceeded,
)
from app.core.config import Settings
from app.core.exceptions import AppError
from app.git.reader import GitReader, GitReadError
from app.models.git_history import ChangeFileRecord, ComparisonRecord
from app.models.project import Project, utc_now
from app.models.structure import StructureAnalysisRecord, SymbolChangeRecord
from app.repositories.structure_repository import StructureRepository
from app.schemas.structure import AnalysisSummary

ACTIVE: set[tuple[str, int]] = set()
ACTIVE_LOCK = Lock()
TOTAL_OUTPUT_BYTES = 16_777_216


def unsupported() -> AnalysisError:
    return AnalysisError(
        "UNSUPPORTED_LANGUAGE", "文件不是受支持的 Python 文本源文件。", "unsupported"
    )


def deadline_error() -> AnalysisError:
    return AnalysisError(
        "AST_ANALYSIS_TIMEOUT", "分析达到整体时限，后续文件已跳过。", "skipped"
    )


def collect_stats(
    comparison: ComparisonRecord,
    files: list[dict],
    results: list[tuple[int, dict]],
) -> dict:
    states = Counter(file["status"] for file in files)
    diff_stats = comparison.statistics or {}
    stats = {
        "total_changed_files": diff_stats.get("total_changed_files", len(files)),
        "considered_files": len(files),
        "supported_files": sum(file["supported"] for file in files),
        "analyzed_files": states["completed"] + states["partial"],
        "partial_files": states["partial"],
        "unsupported_files": states["unsupported"],
        "skipped_files": states["skipped"],
        "failed_files": states["failed"],
        "signature_changed_symbols": 0,
        "changed_symbols": 0,
        "unknown_symbols": 0,
        "added_imports": 0,
        "removed_imports": 0,
        "added_calls": 0,
        "removed_calls": 0,
    }
    for suffix in ("functions", "classes", "methods"):
        for kind in ("added", "deleted", "modified"):
            stats[f"{kind}_{suffix}"] = 0
    for _, result in results:
        for change in result["changes"]:
            details = change["details"]
            kind = change["change_type"]
            symbol = family(change["symbol_type"])
            group = {
                "function": "functions",
                "nested_function": "functions",
                "method": "methods",
                "class": "classes",
            }.get(symbol)
            if (
                kind in {"added", "deleted", "modified", "renamed"}
                and symbol != "module"
            ):
                stats["changed_symbols"] += 1
            if kind == "unknown":
                stats["unknown_symbols"] += 1
            if group and kind in {"added", "deleted", "modified"}:
                stats[f"{kind}_{group}"] += 1
            stats["signature_changed_symbols"] += int(
                details.get("signature_changed", False)
            )
            for field in (
                "added_imports",
                "removed_imports",
                "added_calls",
                "removed_calls",
            ):
                stats[field] += len(details.get(field, ()))
    return stats


class StructureService:
    def __init__(self, session: Session, settings: Settings) -> None:
        self.session = session
        self.settings = settings
        self.repo = StructureRepository(session)

    def create(
        self, comparison_id: int, *, progress=None, check_cancel=None
    ) -> AnalysisSummary:
        key = (self.settings.database_url, comparison_id)
        with ACTIVE_LOCK:
            if (
                key in ACTIVE
                or len(ACTIVE) >= self.settings.agentguard_ast_max_concurrent
            ):
                raise AppError(
                    "ANALYSIS_BUSY", "结构分析正在进行，或已达到并发上限。", 429
                )
            ACTIVE.add(key)
        try:
            return self._create(
                comparison_id, progress=progress, check_cancel=check_cancel
            )
        finally:
            with ACTIVE_LOCK:
                ACTIVE.remove(key)

    @staticmethod
    def supported(file: ChangeFileRecord) -> bool:
        return not file.is_binary and any(
            path and python_path(path) and mode in {"100644", "100755"}
            for path, mode in (
                (file.old_path, file.old_mode),
                (file.new_path, file.new_mode),
            )
        )

    def availability(self, comparison_id: int) -> dict[str, int | bool]:
        comparison = self.repo.find_comparison(comparison_id)
        files = list(
            self.session.scalars(
                select(ChangeFileRecord).where(
                    ChangeFileRecord.comparison_id == comparison_id
                )
            )
        )
        return {
            "supported_files": sum(self.supported(file) for file in files),
            "compared_files": len(files),
            "ready": comparison.status in {"completed", "partial"},
        }

    @staticmethod
    def side(
        reader: GitReader,
        commit: str | None,
        path: str | None,
        blob: str | None,
        limits: Limits,
    ) -> dict:
        if commit is None or path is None:
            return {}
        try:
            if blob is None:
                raise AnalysisError(
                    "SOURCE_BLOB_NOT_FOUND", "比较记录缺少历史 Blob 标识。"
                )
            return {
                "path": path,
                "source": load_source(
                    reader, commit, path, blob, limits.max_file_bytes
                ),
            }
        except AnalysisError as problem:
            return {"path": path, "error": problem.diagnostic()}

    def _create(
        self, comparison_id: int, *, progress=None, check_cancel=None
    ) -> AnalysisSummary:
        started = utc_now()
        deadline = monotonic() + self.settings.agentguard_ast_timeout_seconds
        comparison = self.repo.find_comparison(comparison_id)
        if comparison.status not in {"completed", "partial"}:
            raise AppError(
                "COMPARISON_NOT_READY", "只有已保存的比较结果可以分析。", 409
            )
        project = self.session.get(Project, comparison.project_id)
        assert project is not None
        limits = Limits(
            self.settings.agentguard_ast_max_file_bytes,
            self.settings.agentguard_ast_max_nodes,
            self.settings.agentguard_ast_max_depth,
        )
        files = list(
            self.session.scalars(
                select(ChangeFileRecord)
                .where(ChangeFileRecord.comparison_id == comparison_id)
                .order_by(ChangeFileRecord.id)
            )
        )
        file_results = []
        results = []
        remaining_budget = TOTAL_OUTPUT_BYTES
        eligible = 0
        reader = None
        reader_error = None
        for file in files:
            if progress:
                progress("AST_FILES", len(file_results), len(files))
            supported = self.supported(file)
            info = {
                "file_id": file.id,
                "old_path": file.old_path,
                "new_path": file.new_path,
                "git_change_type": file.change_type,
                "supported": supported,
                "changed_symbols": 0,
                "text_only": False,
                "evidence_truncated": file.truncated,
            }
            try:
                if not supported:
                    raise unsupported()
                eligible += 1
                if (
                    eligible > self.settings.agentguard_ast_max_files
                    or remaining_budget <= 0
                ):
                    raise limit_exceeded()
                if monotonic() >= deadline:
                    raise deadline_error()
                if reader_error:
                    raise reader_error
                if reader is None:
                    try:
                        reader = GitReader(
                            project.repository_path, deadline - monotonic()
                        )
                    except GitReadError as problem:
                        reader_error = (
                            deadline_error()
                            if problem.code == "GIT_OPERATION_TIMEOUT"
                            else AnalysisError(
                                "SOURCE_BLOB_NOT_FOUND", "本机历史仓库或对象不可读。"
                            )
                        )
                        raise reader_error from problem
                request = {
                    "base": self.side(
                        reader,
                        comparison.base_commit_sha,
                        file.old_path,
                        file.old_blob_sha,
                        limits,
                    ),
                    "target": self.side(
                        reader,
                        comparison.target_commit_sha,
                        file.new_path,
                        file.new_blob_sha,
                        limits,
                    ),
                    "patch": file.patch_text or "",
                    "truncated": file.truncated,
                    "renamed_file": file.change_type == "renamed",
                    "limits": asdict(limits),
                }
                data, size = run_isolated(
                    request, deadline - monotonic(), check_cancel=check_cancel
                )
                if size > remaining_budget:
                    remaining_budget = 0
                    raise limit_exceeded()
                remaining_budget -= size
                results.append((file.id, data))
                info.update(
                    {
                        field: data[field]
                        for field in (
                            "status",
                            "base_status",
                            "target_status",
                            "diagnostics",
                            "warnings",
                            "text_only",
                            "evidence_truncated",
                        )
                    }
                )
                info["changed_symbols"] = sum(
                    item["change_type"] in {"added", "deleted", "modified", "renamed"}
                    and item["symbol_type"] != "module"
                    for item in data["changes"]
                )
            except AnalysisError as problem:
                info.update(
                    status=problem.status,
                    diagnostics=[problem.diagnostic()],
                    warnings=[],
                )
            file_results.append(info)
        if progress:
            progress("AST_PERSIST", len(file_results), len(files))
        stats = collect_stats(comparison, file_results, results)
        total = stats["total_changed_files"]
        incomplete_git = total is None or total > len(files)
        warnings = (
            ["Git 比较未保存全部变更文件，结构分析仅覆盖已保存文件。"]
            if incomplete_git
            else []
        )
        if files and not stats["supported_files"]:
            warnings.append("此比较没有可分析的 Python 文本文件。")
        partial = incomplete_git or any(
            file["status"] != "completed" for file in file_results
        )
        status = (
            "failed"
            if not stats["analyzed_files"] and stats["failed_files"]
            else "partial"
            if partial
            else "completed"
        )
        if stats["skipped_files"]:
            warnings.append("部分文件因资源限制或时限跳过。")
        record = StructureAnalysisRecord(
            comparison_id=comparison_id,
            status=status,
            analyzer_version=ANALYZER_VERSION,
            parser_version=PARSER_VERSION,
            analysis_options={
                **asdict(limits),
                "max_files": self.settings.agentguard_ast_max_files,
                "timeout_seconds": self.settings.agentguard_ast_timeout_seconds,
                "output_bytes_per_file": OUTPUT_BYTES,
                "output_bytes_total": TOTAL_OUTPUT_BYTES,
            },
            statistics=stats,
            file_results=file_results,
            warnings=warnings,
            created_at=started,
            completed_at=utc_now(),
        )
        self.session.add(record)
        self.session.flush()
        for file_id, result in results:
            before = self.repo.cache_symbols(
                project.id, comparison.base_commit_sha, result["base_symbols"]
            )
            after = self.repo.cache_symbols(
                project.id, comparison.target_commit_sha, result["target_symbols"]
            )
            for change in result["changes"]:
                self.session.add(
                    SymbolChangeRecord(
                        structure_analysis_id=record.id,
                        change_file_id=file_id,
                        old_symbol_id=before[change["old_key"]]
                        if change["old_key"]
                        else None,
                        new_symbol_id=after[change["new_key"]]
                        if change["new_key"]
                        else None,
                        **{
                            key: value
                            for key, value in change.items()
                            if key not in {"old_key", "new_key"}
                        },
                    )
                )
        self.session.commit()
        return self.repo.summary(record, comparison, project.name)

    def delete(self, analysis_id: int) -> None:
        self.session.delete(self.repo.analysis(analysis_id))
        self.session.commit()
