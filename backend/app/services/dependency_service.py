from dataclasses import asdict
from threading import BoundedSemaphore

from sqlalchemy import func, insert, select
from sqlalchemy.orm import Session, aliased

from app.analyzer.dependency.graph_builder import snapshot_graph, symbol_node
from app.analyzer.dependency.graph_query import impacted, statistics
from app.analyzer.dependency.types import VERSION
from app.analyzer.source_loader import python_path
from app.core.config import Settings
from app.core.exceptions import AppError
from app.git.reader import GitReader, GitReadError
from app.models.dependency import (
    DependencyAnalysisRecord,
    DependencyEdgeRecord,
    DependencyNodeRecord,
    ImpactResultRecord,
)
from app.models.git_history import ComparisonRecord
from app.models.project import Project, utc_now
from app.models.structure import (
    CodeSymbolRecord,
    StructureAnalysisRecord,
    SymbolChangeRecord,
)
from app.schemas.dependency import RELATIONS, DependencyCreate

TREE_BYTES = 8 * 1024 * 1024
SYMBOL_BYTES = 32 * 1024 * 1024


def inventory(reader: GitReader, sha: str, limit: int) -> tuple[dict[str, bytes], bool]:
    tree = reader.run("ls-tree", "-r", "-z", "--full-tree", sha, limit=TREE_BYTES)
    paths = {}
    records = tree.data.split(b"\0")[:-1]
    for record in records:
        header, _, path = record.partition(b"\t")
        mode, kind, sha_bytes = header.split()
        if kind != b"blob" or mode not in {b"100644", b"100755"}:
            continue
        try:
            file = path.decode("utf-8")
        except UnicodeError:
            continue
        if not python_path(file):
            continue
        if len(paths) >= limit:
            return paths, True
        paths[file] = sha_bytes
    return paths, tree.truncated


def save_graph(session: Session, analysis_id: int, side: str, graph, edges) -> None:
    nodes = []
    for _, node in graph.nodes(data="record"):
        row = asdict(node)
        metadata = row.pop("metadata")
        nodes.append(
            {
                "analysis_id": analysis_id,
                "side": side,
                **row,
                "metadata_json": metadata,
            }
        )
    if nodes:
        session.execute(insert(DependencyNodeRecord), nodes)
    keys = dict(
        session.execute(
            select(DependencyNodeRecord.node_key, DependencyNodeRecord.id).where(
                DependencyNodeRecord.analysis_id == analysis_id,
                DependencyNodeRecord.side == side,
            )
        ).all()
    )
    if edges:
        rows = []
        for edge in edges:
            row = asdict(edge)
            rows.append(
                {
                    "analysis_id": analysis_id,
                    "side": side,
                    "source_node_id": keys[edge.source_node_key],
                    "target_node_id": keys.get(edge.target_node_key),
                    "edge_type": edge.edge_type,
                    "resolution_status": edge.resolution_status,
                    "confidence_level": edge.confidence_level,
                    "source_file": edge.source_file,
                    "line_number": edge.line_number,
                    "evidence_json": row["evidence"],
                    "metadata_json": row["metadata"],
                }
            )
        session.execute(insert(DependencyEdgeRecord), rows)


class DependencyService:
    def __init__(self, session: Session, settings: Settings):
        self.session = session
        self.settings = settings

    def create(
        self, structure_id: int, options: DependencyCreate, slots: BoundedSemaphore
    ) -> DependencyAnalysisRecord:
        if not slots.acquire(blocking=False):
            raise AppError("DEPENDENCY_ANALYSIS_BUSY", "依赖分析并发已达到上限。", 429)
        try:
            return self._create(structure_id, options)
        finally:
            slots.release()

    def snapshot_symbols(
        self, project_id: int, sha: str, structure: StructureAnalysisRecord
    ) -> tuple[list[dict], bool]:
        symbol = CodeSymbolRecord
        max_records = self.settings.agentguard_graph_max_nodes * 2
        rows = self.session.execute(
            select(symbol.payload, func.length(symbol.payload))
            .where(
                symbol.project_id == project_id,
                symbol.commit_sha == sha,
                symbol.analyzer_version == structure.analyzer_version,
                symbol.parser_version == structure.parser_version,
            )
            .order_by(symbol.symbol_type != "module", symbol.id)
            .limit(max_records + 1)
            .execution_options(yield_per=16)
        )
        budget = SYMBOL_BYTES
        records = []
        try:
            for payload, size in rows:
                if len(records) >= max_records or size > budget:
                    return records, True
                budget -= size
                records.append(payload)
            return records, False
        finally:
            rows.close()

    def change_targets(
        self, structure_id: int
    ) -> list[tuple[SymbolChangeRecord, dict | None, dict | None]]:
        symbol = CodeSymbolRecord
        change = SymbolChangeRecord
        old, new = aliased(symbol), aliased(symbol)
        return list(
            self.session.execute(
                select(change, old.payload, new.payload)
                .outerjoin(old, change.old_symbol_id == old.id)
                .outerjoin(new, change.new_symbol_id == new.id)
                .where(
                    change.structure_analysis_id == structure_id,
                    change.change_type.in_(
                        ("added", "deleted", "modified", "renamed", "unknown")
                    ),
                )
                .order_by(change.id)
                .limit(self.settings.agentguard_graph_max_nodes + 1)
            ).all()
        )

    def change_result(self, structure_id: int, graphs: dict) -> dict:
        seeds = {side: set() for side in graphs}
        changed = []
        unknown = 0
        rows = self.change_targets(structure_id)
        max_nodes = self.settings.agentguard_graph_max_nodes
        truncated = len(rows) > max_nodes
        limit = min(self.settings.agentguard_graph_max_response_nodes, 200)
        for change, old, new in rows[:max_nodes]:
            if change.symbol_type not in {
                "module",
                "class",
                "function",
                "async_function",
                "nested_function",
                "method",
                "async_method",
            }:
                continue
            if change.change_type == "unknown":
                unknown += 1
            for side, symbol in (("base", old), ("target", new)):
                if not symbol or side not in graphs:
                    continue
                key = symbol_node(symbol)
                if key not in graphs[side]:
                    unknown += int(change.change_type != "unknown")
                    continue
                if change.change_type != "unknown":
                    seeds[side].add(key)
                if len(changed) < limit:
                    changed.append(
                        {
                            "node": asdict(graphs[side].nodes[key]["record"]),
                            "side": side,
                            "change_type": change.change_type,
                            "evidence": [
                                {"file_id": change.change_file_id, **item}
                                for item in change.evidence
                                if item["side"] == side
                            ][:4],
                        }
                    )
        results = {}
        totals = {}
        for side, graph in graphs.items():
            result = impacted(
                graph,
                seeds[side],
                list(RELATIONS),
                self.settings.agentguard_graph_max_depth,
                limit,
            )
            results[side] = result
            totals[side] = len(seeds[side])
        return {
            "changed": changed,
            "changed_totals": totals,
            "unknown_changes": unknown,
            "sides": results,
            "truncated": truncated or sum(totals.values()) > limit,
        }

    def _create(
        self, structure_id: int, options: DependencyCreate
    ) -> DependencyAnalysisRecord:
        start = utc_now()
        source = self.session.get(StructureAnalysisRecord, structure_id)
        if source is None:
            raise AppError(
                "STRUCTURE_ANALYSIS_NOT_FOUND", "找不到该结构分析记录。", 404
            )
        if source.status not in {"completed", "partial"}:
            raise AppError(
                "STRUCTURE_ANALYSIS_NOT_READY", "结构分析需要有可用结果。", 409
            )
        comparison = self.session.get(ComparisonRecord, source.comparison_id)
        project = self.session.get(Project, comparison.project_id)
        commits = {"target": comparison.target_commit_sha}
        if comparison.base_commit_sha:
            commits["base"] = comparison.base_commit_sha
        if options.commit_sha and options.commit_sha not in commits.values():
            raise AppError(
                "COMMIT_OUTSIDE_COMPARISON", "提交必须属于该结构分析的版本对。", 422
            )
        warnings = ["上游结构分析仅部分完成。"] if source.status == "partial" else []
        fresh = {}
        inventories = {}
        max_nodes = self.settings.agentguard_graph_max_nodes
        try:
            reader = GitReader(
                project.repository_path, self.settings.agentguard_git_timeout_seconds
            )
        except GitReadError:
            reader = None
        for side, sha in commits.items():
            fresh[side], symbols_truncated = self.snapshot_symbols(
                project.id, sha, source
            )
            if symbols_truncated:
                warnings.append(f"{side} 的历史符号达到读取上限。")
            try:
                paths, truncated = (
                    inventory(reader, sha, max_nodes) if reader else ({}, True)
                )
            except GitReadError:
                paths, truncated = {}, True
            if truncated:
                warnings.append(f"{side} 的历史文件清单不完整，保留已知快照数据。")
            inventories[side] = paths

        graphs, edge_rows, graph_counts = {}, {}, {}
        for side, sha in commits.items():
            other = "base" if side == "target" else "target"
            tracked = inventories[side]
            symbols = fresh[side]
            seen = {
                item["file_path"] for item in symbols if item["symbol_type"] == "module"
            }
            unchanged = {
                path
                for path, blob in tracked.items()
                if path not in seen and inventories.get(other, {}).get(path) == blob
            }
            symbols = [
                *symbols,
                *(
                    item
                    for item in fresh.get(other, [])
                    if item["file_path"] in unchanged
                ),
            ]
            files = sorted(tracked.keys() | seen)
            covered = {
                item["file_path"] for item in symbols if item["symbol_type"] == "module"
            }
            if len(files) > len(covered):
                warnings.append(
                    f"{side} 有 {len(files) - len(covered)} 个文件缺少 Phase 05 符号，"
                    "仅列出模块。"
                )
            graph, edges, missing = snapshot_graph(
                files,
                symbols,
                sha,
                options.source_roots,
                options.third_party,
                max_nodes,
                self.settings.agentguard_graph_max_edges,
            )
            graphs[side], edge_rows[side] = graph, edges
            warnings.extend(f"{side}：{warning}" for warning in missing)
            graph_counts[side] = {
                **statistics(graph, edges),
                "covered_files": len(covered),
                "known_files": len(files),
            }
        selected = (
            "base"
            if options.commit_sha == commits.get("base") and "base" in commits
            else "target"
        )
        result = self.change_result(structure_id, graphs)
        counts = graph_counts[selected].copy()
        counts.update(
            {
                "changed_nodes": result["changed_totals"][selected],
                "unknown_changes": result["unknown_changes"],
                "direct_impacted_nodes": result["sides"][selected]["counts"].get(
                    "direct", 0
                ),
                "transitive_impacted_nodes": result["sides"][selected]["counts"].get(
                    "transitive", 0
                ),
            }
        )
        record = DependencyAnalysisRecord(
            structure_analysis_id=structure_id,
            comparison_id=comparison.id,
            project_id=project.id,
            commit_sha=commits[selected],
            base_commit_sha=comparison.base_commit_sha,
            status="partial" if warnings else "completed",
            warnings=warnings,
            graph_statistics={**counts, "sides": graph_counts},
            analysis_options={
                **options.model_dump(),
                "default_side": selected,
                "target_sha": comparison.target_commit_sha,
            },
            analyzer_version=VERSION,
            created_at=start,
            completed_at=start,
        )
        self.session.add(record)
        self.session.flush()
        for side in graphs:
            save_graph(self.session, record.id, side, graphs[side], edge_rows[side])
        self.session.add(
            ImpactResultRecord(
                analysis_id=record.id,
                impact_type="change",
                impact_depth=self.settings.agentguard_graph_max_depth,
                result_json=result,
            )
        )
        record.completed_at = utc_now()
        self.session.commit()
        return record
