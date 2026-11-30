import json
from collections.abc import Iterable

from sqlalchemy import func, or_, select
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import Session, aliased

from app.analyzer.types import ANALYZER_VERSION, PARSER_VERSION
from app.core.exceptions import AppError
from app.models.git_history import ComparisonRecord
from app.models.project import Project
from app.models.structure import (
    CodeSymbolRecord,
    StructureAnalysisRecord,
    SymbolChangeRecord,
)
from app.schemas.git_history import PageQuery
from app.schemas.structure import (
    AnalysisSummary,
    ChangesQuery,
    DetailQuery,
    FileQuery,
    Page,
)

Symbol = CodeSymbolRecord
Change = SymbolChangeRecord
Analysis = StructureAnalysisRecord
SUMMARY_FIELDS = (
    "name",
    "qualified_name",
    "symbol_key",
    "symbol_type",
    "parent_symbol_key",
    "start_line",
    "end_line",
    "file_path",
    "module_name",
    "is_async",
)


def page(items: Iterable, query: PageQuery, total: int) -> Page:
    return Page(
        items=list(items), total=total, page=query.page, page_size=query.page_size
    )


def offset(query: PageQuery) -> int:
    return (query.page - 1) * query.page_size


class StructureRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def find_comparison(self, comparison_id: int) -> ComparisonRecord:
        row = self.session.get(ComparisonRecord, comparison_id)
        if row is None:
            raise AppError("COMPARISON_NOT_FOUND", "找不到该 Git 比较。", 404)
        return row

    def analysis(self, analysis_id: int) -> Analysis:
        row = self.session.get(Analysis, analysis_id)
        if row is None:
            raise AppError(
                "STRUCTURE_ANALYSIS_NOT_FOUND", "找不到该结构分析记录。", 404
            )
        return row

    @staticmethod
    def summary(
        row: Analysis, comparison: ComparisonRecord, project_name: str
    ) -> AnalysisSummary:
        return AnalysisSummary(
            id=row.id,
            comparison_id=row.comparison_id,
            project_id=comparison.project_id,
            project_name=project_name,
            base_commit_sha=comparison.base_commit_sha,
            target_commit_sha=comparison.target_commit_sha,
            status=row.status,
            analyzer_version=row.analyzer_version,
            parser_version=row.parser_version,
            analysis_options=row.analysis_options,
            statistics=row.statistics,
            warnings=row.warnings,
            created_at=row.created_at,
            completed_at=row.completed_at,
        )

    def detail(self, analysis_id: int) -> AnalysisSummary:
        row = self.analysis(analysis_id)
        comparison = self.find_comparison(row.comparison_id)
        project = self.session.get(Project, comparison.project_id)
        assert project is not None
        return self.summary(row, comparison, project.name)

    def list_analyses(self, query: PageQuery, comparison_id: int | None = None) -> Page:
        stmt = (
            select(Analysis, ComparisonRecord, Project.name)
            .join(ComparisonRecord, Analysis.comparison_id == ComparisonRecord.id)
            .join(Project, ComparisonRecord.project_id == Project.id)
        )
        if comparison_id is not None:
            self.find_comparison(comparison_id)
            stmt = stmt.where(Analysis.comparison_id == comparison_id)
        total = (
            self.session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
        )
        rows = self.session.execute(
            stmt.order_by(Analysis.created_at.desc(), Analysis.id.desc())
            .offset(offset(query))
            .limit(query.page_size)
        )
        return page(
            (self.summary(row, comparison, name) for row, comparison, name in rows),
            query,
            total,
        )

    def files(self, analysis_id: int, query: FileQuery) -> Page:
        keyword = query.keyword.strip().casefold()
        results = [
            file
            for file in self.analysis(analysis_id).file_results
            if (not query.status or file["status"] == query.status)
            and (
                not keyword
                or any(
                    keyword in (file.get(side) or "").casefold()
                    for side in ("old_path", "new_path")
                )
            )
        ]
        return page(
            results[offset(query) : offset(query) + query.page_size],
            query,
            len(results),
        )

    def file(self, analysis_id: int, file_id: int) -> dict:
        for item in self.analysis(analysis_id).file_results:
            if item["file_id"] == file_id:
                return item
        raise AppError("CHANGED_FILE_NOT_FOUND", "该文件不属于此结构分析。", 404)

    def file_scope(self, analysis_id: int, query: DetailQuery) -> list:
        analysis = self.analysis(analysis_id)
        clauses = [Change.structure_analysis_id == analysis.id]
        if query.file_id is not None:
            if not any(
                item["file_id"] == query.file_id for item in analysis.file_results
            ):
                raise AppError(
                    "CHANGED_FILE_NOT_FOUND", "该文件不属于此结构分析。", 404
                )
            clauses.append(Change.change_file_id == query.file_id)
        if query.side:
            column = (
                Change.old_symbol_id if query.side == "base" else Change.new_symbol_id
            )
            clauses.append(column.is_not(None))
        return clauses

    def symbol_ids(self, analysis_id: int, query: DetailQuery):
        clauses = self.file_scope(analysis_id, query)
        old = select(Change.old_symbol_id).where(
            *clauses, Change.old_symbol_id.is_not(None)
        )
        new = select(Change.new_symbol_id).where(
            *clauses, Change.new_symbol_id.is_not(None)
        )
        return (
            old
            if query.side == "base"
            else new
            if query.side == "target"
            else old.union(new)
        )

    @staticmethod
    def pack_symbol(symbol: Symbol | None, *, full: bool = False) -> dict | None:
        if symbol is None:
            return None
        attrs = (
            symbol.payload
            if full
            else {key: symbol.payload[key] for key in SUMMARY_FIELDS}
        )
        return {"id": symbol.id, "commit_sha": symbol.commit_sha, **attrs}

    def symbols(self, analysis_id: int, query: DetailQuery) -> Page:
        stmt = select(Symbol).where(Symbol.id.in_(self.symbol_ids(analysis_id, query)))
        total = (
            self.session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
        )
        rows = self.session.scalars(
            stmt.order_by(Symbol.id).offset(offset(query)).limit(query.page_size)
        )
        return page((self.pack_symbol(record) for record in rows), query, total)

    def symbol(self, analysis_id: int, symbol_id: int) -> dict:
        stmt = select(Symbol).where(
            Symbol.id == symbol_id,
            Symbol.id.in_(self.symbol_ids(analysis_id, DetailQuery())),
        )
        symbol = self.session.scalar(stmt)
        if symbol is None:
            raise AppError("SYMBOL_NOT_FOUND", "该符号不属于此结构分析。", 404)
        return self.pack_symbol(symbol, full=True)

    @staticmethod
    def change_query():
        old, new = aliased(Symbol), aliased(Symbol)
        stmt = (
            select(Change, old, new)
            .outerjoin(old, Change.old_symbol_id == old.id)
            .outerjoin(new, Change.new_symbol_id == new.id)
        )
        return stmt, old, new

    def pack_change(
        self, row: Change, old: Symbol | None, new: Symbol | None, *, full: bool = False
    ) -> dict:
        item = {
            "id": row.id,
            "file_id": row.change_file_id,
            "change_type": row.change_type,
            "symbol_type": row.symbol_type,
            "old_symbol": self.pack_symbol(old, full=full),
            "new_symbol": self.pack_symbol(new, full=full),
            "matching_method": row.matching_method,
            "matching_confidence": row.matching_confidence,
        }
        if full:
            item.update(
                details=row.details, evidence=row.evidence, warnings=row.warnings
            )
        return item

    def changes(self, analysis_id: int, query: ChangesQuery) -> Page:
        stmt, old, new = self.change_query()
        stmt = stmt.where(*self.file_scope(analysis_id, query))
        if query.change_type:
            stmt = stmt.where(Change.change_type == query.change_type)
        if query.symbol_type:
            stmt = stmt.where(Change.symbol_type == query.symbol_type)
        if query.keyword.strip():
            keyword = query.keyword.strip()
            stmt = stmt.where(
                or_(
                    old.qualified_name.icontains(keyword, autoescape=True),
                    new.qualified_name.icontains(keyword, autoescape=True),
                )
            )
        total = (
            self.session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
        )
        rows = self.session.execute(
            stmt.order_by(Change.id).offset(offset(query)).limit(query.page_size)
        )
        return page((self.pack_change(*row) for row in rows), query, total)

    def change(self, analysis_id: int, change_id: int) -> dict:
        self.analysis(analysis_id)
        stmt, _, _ = self.change_query()
        row = self.session.execute(
            stmt.where(
                Change.id == change_id, Change.structure_analysis_id == analysis_id
            )
        ).one_or_none()
        if row is None:
            raise AppError(
                "SYMBOL_CHANGE_NOT_FOUND", "该符号变更不属于此结构分析。", 404
            )
        return self.pack_change(*row, full=True)

    def references(self, analysis_id: int, query: DetailQuery, kind: str) -> Page:
        ids = self.symbol_ids(analysis_id, query)
        ref = func.json_each(Symbol.payload, f"$.{kind}").table_valued(
            "key", "value", joins_implicitly=True
        )
        stmt = select(Symbol.id, Symbol.commit_sha, ref.c.value).where(
            Symbol.id.in_(ids)
        )
        total = (
            self.session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
        )
        rows = self.session.execute(
            stmt.order_by(Symbol.id, ref.c.key)
            .offset(offset(query))
            .limit(query.page_size)
        )
        return page(
            (
                {"symbol_id": symbol_id, "commit_sha": commit, **json.loads(value)}
                for symbol_id, commit, value in rows
            ),
            query,
            total,
        )

    def cache_symbols(
        self, project: int, commit: str | None, symbols: list[dict]
    ) -> dict[str, int]:
        if not commit or not symbols:
            return {}
        rows = [
            {
                "project_id": project,
                "commit_sha": commit,
                "file_path": symbol["file_path"],
                "symbol_key": symbol["symbol_key"],
                "qualified_name": symbol["qualified_name"],
                "symbol_type": symbol["symbol_type"],
                "payload": symbol,
                "analyzer_version": ANALYZER_VERSION,
                "parser_version": PARSER_VERSION,
            }
            for symbol in symbols
        ]
        stmt = insert(Symbol).on_conflict_do_nothing(
            index_elements=[
                "project_id",
                "commit_sha",
                "symbol_key",
                "analyzer_version",
                "parser_version",
            ],
        )
        self.session.execute(stmt, rows)
        pairs = self.session.execute(
            select(Symbol.symbol_key, Symbol.id).where(
                Symbol.project_id == project,
                Symbol.commit_sha == commit,
                Symbol.file_path == symbols[0]["file_path"],
                Symbol.analyzer_version == ANALYZER_VERSION,
                Symbol.parser_version == PARSER_VERSION,
            )
        )
        return {key: symbol_id for key, symbol_id in pairs}
