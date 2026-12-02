from dataclasses import fields

from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session, aliased

from app.analyzer.dependency.graph_builder import graph_from_rows
from app.analyzer.dependency.types import DependencyNode
from app.core.exceptions import AppError
from app.models.dependency import (
    DependencyAnalysisRecord as Analysis,
)
from app.models.dependency import (
    DependencyEdgeRecord as Edge,
)
from app.models.dependency import (
    DependencyNodeRecord as Node,
)
from app.models.dependency import (
    ImpactResultRecord as Impact,
)
from app.models.project import Project
from app.models.structure import StructureAnalysisRecord
from app.schemas.dependency import DependencySummary, GraphQuery
from app.schemas.git_history import PageQuery, as_utc

NODE_FIELDS = [
    field.name for field in fields(DependencyNode) if field.name != "metadata"
]


def pack_node(node: Node) -> dict:
    return {
        **{key: getattr(node, key) for key in NODE_FIELDS},
        "metadata": node.metadata_json,
    }


def pack_edge(edge: Edge, source: str, target: str | None) -> dict:
    return {
        "source_node_key": source,
        "target_node_key": target,
        "edge_type": edge.edge_type,
        "resolution_status": edge.resolution_status,
        "confidence_level": edge.confidence_level,
        "source_file": edge.source_file,
        "line_number": edge.line_number,
        "evidence": edge.evidence_json,
        "metadata": edge.metadata_json,
    }


def page(items, total: int, query: PageQuery, size: int) -> dict:
    return {"items": items, "total": total, "page": query.page, "page_size": size}


class DependencyRepository:
    def __init__(self, session: Session, limit: int):
        self.session = session
        self.limit = limit

    def find(self, analysis_id: int) -> Analysis:
        analysis = self.session.get(Analysis, analysis_id)
        if not analysis:
            raise AppError(
                "DEPENDENCY_ANALYSIS_NOT_FOUND", "找不到该依赖分析记录。", 404
            )
        return analysis

    def node(self, analysis_id: int, side: str, key: str) -> Node:
        row = self.session.scalar(
            select(Node).where(
                Node.analysis_id == analysis_id,
                Node.side == side,
                Node.node_key == key,
            )
        )
        if not row:
            raise AppError("DEPENDENCY_NODE_NOT_FOUND", "该快照中不存在此节点。", 404)
        return row

    def summary(self, row: Analysis, name: str | None = None) -> DependencySummary:
        return DependencySummary.model_validate(
            {
                **{
                    key: getattr(row, key)
                    for key in DependencySummary.model_fields
                    if key != "project_name"
                },
                "project_name": name
                if name is not None
                else self.session.get(Project, row.project_id).name,
            }
        )

    def window(self, stmt, query: PageQuery):
        size = min(query.page_size, self.limit)
        total = self.session.scalar(
            select(func.count()).select_from(stmt.order_by(None).subquery())
        )
        rows = self.session.execute(
            stmt.offset((query.page - 1) * size).limit(size)
        ).all()
        return rows, total, size

    def history(
        self,
        query: PageQuery,
        *,
        structure_id=None,
        comparison_id=None,
        project_id=None,
    ) -> dict:
        stmt = select(Analysis, Project.name).join(
            Project, Project.id == Analysis.project_id
        )
        if structure_id is not None:
            if not self.session.get(StructureAnalysisRecord, structure_id):
                raise AppError(
                    "STRUCTURE_ANALYSIS_NOT_FOUND", "找不到该结构分析记录。", 404
                )
            stmt = stmt.where(Analysis.structure_analysis_id == structure_id)
        if comparison_id is not None:
            stmt = stmt.where(Analysis.comparison_id == comparison_id)
        if project_id is not None:
            stmt = stmt.where(Analysis.project_id == project_id)
        rows, total, size = self.window(stmt.order_by(Analysis.id.desc()), query)
        return page([self.summary(row, name) for row, name in rows], total, query, size)

    def node_stmt(self, analysis_id: int, query: GraphQuery):
        stmt = select(Node).where(
            Node.analysis_id == analysis_id, Node.side == query.side
        )
        if query.node_type:
            stmt = stmt.where(Node.node_type == query.node_type)
        if query.file_path:
            stmt = stmt.where(Node.file_path.contains(query.file_path, autoescape=True))
        if query.keyword:
            stmt = stmt.where(
                Node.qualified_name.contains(query.keyword, autoescape=True)
            )
        if query.edge_type or query.resolution_status:
            edges = self.edge_stmt(analysis_id, query, filtered_nodes=False).subquery()
            stmt = stmt.where(
                or_(
                    Node.node_key.in_(select(edges.c.source_key)),
                    Node.node_key.in_(select(edges.c.target_key)),
                )
            )
        return stmt.order_by(Node.file_path, Node.id)

    def edge_stmt(self, analysis_id: int, query: GraphQuery, *, filtered_nodes=True):
        source, target = aliased(Node), aliased(Node)
        stmt = (
            select(
                Edge,
                source.node_key.label("source_key"),
                target.node_key.label("target_key"),
                source.id.label("source_id"),
                target.id.label("target_id"),
            )
            .join(source, Edge.source_node_id == source.id)
            .outerjoin(target, Edge.target_node_id == target.id)
            .where(Edge.analysis_id == analysis_id, Edge.side == query.side)
            .order_by(Edge.id)
        )
        if query.edge_type:
            stmt = stmt.where(Edge.edge_type == query.edge_type)
        if query.resolution_status:
            stmt = stmt.where(Edge.resolution_status == query.resolution_status)
        if query.node_key:
            stmt = stmt.where(
                or_(
                    source.node_key == query.node_key, target.node_key == query.node_key
                )
            )
        if filtered_nodes and query.node_type:
            stmt = stmt.where(
                or_(
                    source.node_type == query.node_type,
                    target.node_type == query.node_type,
                )
            )
        if filtered_nodes and query.file_path:
            stmt = stmt.where(
                or_(
                    source.file_path.contains(query.file_path, autoescape=True),
                    target.file_path.contains(query.file_path, autoescape=True),
                )
            )
        return stmt

    def list_nodes(self, analysis_id: int, query: GraphQuery) -> dict:
        stmt = self.node_stmt(analysis_id, query)
        if query.node_key:
            stmt = stmt.where(Node.node_key == query.node_key)
        rows, total, size = self.window(stmt, query)
        return page([pack_node(row) for (row,) in rows], total, query, size)

    def list_edges(self, analysis_id: int, query: GraphQuery) -> dict:
        rows, total, size = self.window(self.edge_stmt(analysis_id, query), query)
        return page(
            [
                {"id": edge.id, **pack_edge(edge, source, target)}
                for edge, source, target, _, _ in rows
            ],
            total,
            query,
            size,
        )

    def neighborhood(
        self, analysis_id: int, key: str, incoming: bool, query: GraphQuery
    ) -> dict:
        node = self.node(analysis_id, query.side, key)
        stmt = self.edge_stmt(analysis_id, query)
        direction = Edge.target_node_id if incoming else Edge.source_node_id
        stmt = stmt.where(direction == node.id)
        if not query.resolution_status:
            stmt = stmt.where(Edge.resolution_status == "resolved")
        rows, total, size = self.window(stmt, query)
        other_ids = {
            source_id if incoming else target_id for *_, source_id, target_id in rows
        }
        others = {
            item.id: pack_node(item)
            for item in self.session.scalars(
                select(Node).where(Node.id.in_(other_ids - {None}))
            )
        }
        items = [
            {
                "id": edge.id,
                **pack_edge(edge, source, target),
                "node": others.get(source_id if incoming else target_id),
            }
            for edge, source, target, source_id, target_id in rows
        ]
        return {**page(items, total, query, size), "node": pack_node(node)}

    def subgraph(self, analysis_id: int, query: GraphQuery) -> dict:
        stmt = self.node_stmt(analysis_id, query)
        edges = self.edge_stmt(analysis_id, query)
        if query.node_key:
            node = self.node(analysis_id, query.side, query.node_key)
            incident = edges.subquery()
            filters = stmt.whereclause
            stmt = (
                select(Node)
                .where(
                    or_(
                        Node.id == node.id,
                        filters
                        & or_(
                            Node.id.in_(select(incident.c.source_id)),
                            Node.id.in_(select(incident.c.target_id)),
                        ),
                    )
                )
                .order_by(
                    case((Node.id == node.id, 0), else_=1), Node.file_path, Node.id
                )
            )
        rows, total, size = self.window(stmt, query)
        nodes = [row for (row,) in rows]
        ids = [row.id for row in nodes]
        edges = edges.where(
            Edge.source_node_id.in_(ids),
            or_(Edge.target_node_id.in_(ids), Edge.target_node_id.is_(None)),
        )
        limit_edges = min(self.limit * 5, 1000)
        entries = self.session.execute(edges.limit(limit_edges + 1)).all()
        return {
            "nodes": [pack_node(item) for item in nodes],
            "edges": [
                {"id": edge.id, **pack_edge(edge, source, target)}
                for edge, source, target, _, _ in entries[:limit_edges]
            ],
            "total_nodes": total,
            "page": query.page,
            "page_size": size,
            "truncated": total > len(nodes) or len(entries) > limit_edges,
        }

    def graph(self, analysis_id: int, side: str):
        nodes = self.session.scalars(
            select(Node)
            .where(
                Node.analysis_id == analysis_id,
                Node.side == side,
            )
            .order_by(Node.id)
        )
        edge_rows = self.session.execute(
            self.edge_stmt(analysis_id, GraphQuery(side=side))
        )
        return graph_from_rows(
            (pack_node(node) for node in nodes),
            (
                (edge.id, pack_edge(edge, source, target))
                for edge, source, target, _, _ in edge_rows
            ),
        )

    def impact_history(
        self, query: PageQuery, analysis_id: int | None = None, *, project_id=None
    ) -> dict:
        stmt = (
            select(Impact, Project.name)
            .join(Analysis, Analysis.id == Impact.analysis_id)
            .join(
                Project,
                Project.id == Analysis.project_id,
            )
        )
        if analysis_id is not None:
            stmt = stmt.where(Impact.analysis_id == analysis_id)
        if project_id is not None:
            stmt = stmt.where(Analysis.project_id == project_id)
        rows, total, size = self.window(stmt.order_by(Impact.id.desc()), query)
        return page(
            [
                {
                    "id": item.id,
                    "analysis_id": item.analysis_id,
                    "project_name": name,
                    "target_node_key": item.target_node_key,
                    "impact_type": item.impact_type,
                    "side": item.side,
                    "impact_depth": item.impact_depth,
                    "created_at": as_utc(item.created_at),
                }
                for item, name in rows
            ],
            total,
            query,
            size,
        )

    def result(self, analysis_id: int, impact_id: int | None = None) -> dict:
        stmt = select(Impact).where(Impact.analysis_id == analysis_id)
        item = self.session.scalar(
            stmt.where(
                Impact.id == impact_id if impact_id else Impact.impact_type == "change",
            )
        )
        if not item:
            raise AppError("IMPACT_NOT_FOUND", "找不到此分析的影响记录。", 404)
        return {
            "id": item.id,
            "side": item.side,
            "impact_type": item.impact_type,
            "target_node_key": item.target_node_key,
            **item.result_json,
        }
