import json
from collections.abc import Iterator
from itertools import islice

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.analyzer.dependency.graph_query import cycle_details, cycle_groups
from app.knowledge.loaders import PRIVATE_CONTENT, safe_path
from app.models.dependency import (
    DependencyAnalysisRecord,
    DependencyEdgeRecord,
    ImpactResultRecord,
)
from app.models.git_history import ComparisonRecord
from app.models.structure import (
    CodeSymbolRecord,
    StructureAnalysisRecord,
    SymbolChangeRecord,
)
from app.repositories.dependency_repository import DependencyRepository


def screened_rows(values, limit: int):
    for value in values:
        raw = json.dumps(value, ensure_ascii=False)
        # Check embedded evidence quotes before truncating the serialized row.
        if not PRIVATE_CONTENT.search(raw.replace(r"\"", '"')):
            yield raw[:limit]


def analysis_sources(
    session: Session, project: int, sha: str
) -> Iterator[tuple[str, dict, str]]:
    structure, comparison = StructureAnalysisRecord, ComparisonRecord
    structures = session.scalars(
        select(structure)
        .join(
            comparison,
            structure.comparison_id == comparison.id,
        )
        .where(
            comparison.project_id == project,
            or_(comparison.target_commit_sha == sha, comparison.base_commit_sha == sha),
            structure.status.in_(["completed", "partial"]),
        )
        .order_by(structure.id.desc())
        .limit(20)
    ).all()
    for result in structures:
        parent = session.get(comparison, result.comparison_id)
        column = (
            SymbolChangeRecord.new_symbol_id
            if parent.target_commit_sha == sha
            else SymbolChangeRecord.old_symbol_id
        )
        records = session.scalars(
            select(CodeSymbolRecord.payload)
            .where(
                CodeSymbolRecord.id.in_(
                    select(column).where(
                        SymbolChangeRecord.structure_analysis_id == result.id
                    )
                ),
                CodeSymbolRecord.project_id == project,
                CodeSymbolRecord.commit_sha == sha,
            )
            .order_by(CodeSymbolRecord.id)
            .limit(100)
        ).all()
        metadata = {
            "comparison_id": parent.id,
            "structure_analysis_id": result.id,
            "incomplete": result.status == "partial" or len(records) == 100,
            "_source_paths": list({item["file_path"] for item in records}),
        }
        fields = (
            "qualified_name",
            "file_path",
            "start_line",
            "end_line",
            "signature",
            "bases",
            "children",
            "imports",
            "calls",
        )
        report = "\n".join(
            [
                f"AST 结构分析 #{result.id} · {result.status}",
                json.dumps(result.statistics, ensure_ascii=False),
                *screened_rows(
                    (
                        {key: row[key] for key in fields if key in row}
                        for row in records
                        if safe_path(row["file_path"])
                    ),
                    4000,
                ),
            ]
        )
        yield f"analysis/structure/{result.id}.txt", metadata, report
    dependency = DependencyAnalysisRecord
    for result in session.scalars(
        select(dependency)
        .where(
            dependency.project_id == project,
            dependency.status.in_(["completed", "partial"]),
            or_(
                dependency.commit_sha == sha,
                dependency.base_commit_sha == sha,
                dependency.analysis_options["target_sha"].as_string() == sha,
            ),
        )
        .order_by(dependency.id.desc())
        .limit(20)
    ):
        side = "base" if result.base_commit_sha == sha else "target"
        edge = DependencyEdgeRecord
        edges = session.execute(
            select(edge.edge_type, edge.resolution_status, edge.evidence_json)
            .where(edge.analysis_id == result.id, edge.side == side)
            .order_by(edge.id)
            .limit(100)
        ).all()
        impact = session.scalar(
            select(ImpactResultRecord).where(
                ImpactResultRecord.analysis_id == result.id,
                ImpactResultRecord.impact_type == "change",
            )
        )
        impact_side = (
            impact.result_json.get("sides", {}).get(side, {}) if impact else {}
        )
        metadata = {
            "comparison_id": result.comparison_id,
            "structure_analysis_id": result.structure_analysis_id,
            "dependency_analysis_id": result.id,
            "incomplete": result.status == "partial" or len(edges) == 100,
            "_source_paths": list(
                {row[2]["source_file"] for row in edges if row[2].get("source_file")}
            ),
        }
        counts = result.graph_statistics.get("sides", {}).get(side, {})
        circles = []
        if counts.get("circular_dependency_groups"):
            graph = DependencyRepository(session, 20).graph(result.id, side)
            for group in islice(
                (item for item in cycle_groups(graph) if item[0] == "IMPORT"), 3
            ):
                circles.append(
                    "循环导入 "
                    + " → ".join(cycle_details(graph, group, 12)["path_names"])
                )
        report = "\n".join(
            [
                f"依赖分析 #{result.id} · {result.status} · {side}",
                json.dumps(
                    result.graph_statistics.get("sides", {}).get(side, {}),
                    ensure_ascii=False,
                ),
                "静态变更影响 "
                + json.dumps(impact_side.get("counts", {}), ensure_ascii=False),
                *(
                    " → ".join(row["path_names"])
                    for row in impact_side.get("items", [])[:30]
                ),
                *circles,
                *screened_rows((list(row) for row in edges), 2000),
            ]
        )
        yield f"analysis/dependency/{result.id}.txt", metadata, report
