from sqlalchemy.orm import Session

from app.analyzer.dependency.graph_query import (
    cycle_details,
    cycle_groups,
    impacted,
    shortest_paths,
)
from app.core.config import Settings
from app.models.dependency import ImpactResultRecord
from app.repositories.dependency_repository import DependencyRepository, page
from app.schemas.dependency import GraphQuery, ImpactQuery, PathQuery


class ImpactService:
    def __init__(
        self, session: Session, settings: Settings, repo: DependencyRepository
    ):
        self.session = session
        self.settings = settings
        self.repo = repo

    def analyze(self, analysis_id: int, query: ImpactQuery, *, direct: bool) -> dict:
        record = self.repo.find(analysis_id)
        self.repo.node(analysis_id, query.side, query.node_key)
        graph = self.repo.graph(analysis_id, query.side)
        depth = (
            1
            if direct
            else min(
                query.max_depth or self.settings.agentguard_graph_max_depth,
                self.settings.agentguard_graph_max_depth,
            )
        )
        result = impacted(
            graph,
            {query.node_key},
            query.relations,
            depth,
            min(self.repo.limit, 200),
            query.node_type,
        )
        result["warnings"] = record.warnings
        result["max_depth"] = depth
        result["relations"] = query.relations
        result["unresolved_edges"] = record.graph_statistics["sides"][query.side][
            "unresolved_edges"
        ]
        kind = "direct" if direct else "transitive"
        saved = ImpactResultRecord(
            analysis_id=analysis_id,
            target_node_key=query.node_key,
            impact_type=kind,
            side=query.side,
            impact_depth=depth,
            result_json=result,
        )
        self.session.add(saved)
        self.session.commit()
        return {
            "id": saved.id,
            "impact_type": kind,
            "side": query.side,
            "target_node_key": query.node_key,
            **result,
        }

    def paths(self, analysis_id: int, query: PathQuery) -> dict:
        record = self.repo.find(analysis_id)
        for key in (query.source_node_key, query.target_node_key):
            self.repo.node(analysis_id, query.side, key)
        graph = self.repo.graph(analysis_id, query.side)
        depth = min(
            query.max_depth or self.settings.agentguard_graph_max_depth,
            self.settings.agentguard_graph_max_depth,
            max(0, self.repo.limit - 1),
        )
        count = min(
            query.max_paths,
            self.settings.agentguard_graph_max_paths,
            max(1, self.repo.limit // (depth + 1)),
        )
        return {
            **shortest_paths(
                graph,
                query.source_node_key,
                query.target_node_key,
                query.relations,
                depth,
                count,
                query.include_candidate,
            ),
            "max_depth": depth,
            "max_paths": count,
            "warnings": record.warnings,
        }

    def cycles(self, analysis_id: int, query: GraphQuery) -> dict:
        record = self.repo.find(analysis_id)
        graph = self.repo.graph(analysis_id, query.side)
        groups = [
            item
            for item in cycle_groups(graph)
            if (not query.edge_type or item[0] == query.edge_type)
            and (not query.resolution_status or item[1] == query.resolution_status)
        ]
        size = min(query.page_size, self.repo.limit)
        start = (query.page - 1) * size
        items = [
            cycle_details(graph, item, max(1, min(40, self.repo.limit // size)))
            for item in groups[start : start + size]
        ]
        return {**page(items, len(groups), query, size), "warnings": record.warnings}
