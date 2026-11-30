from collections import Counter, deque
from collections.abc import Iterable
from dataclasses import asdict
from itertools import islice, pairwise

import networkx as nx

from app.analyzer.dependency.graph_builder import node_data
from app.analyzer.dependency.types import DependencyEdge


def projection(
    graph: nx.MultiDiGraph, relations: Iterable[str], *, candidate: bool = False
) -> nx.DiGraph:
    kinds = set(relations)
    statuses = {"resolved", "candidate"} if candidate else {"resolved"}
    view = nx.DiGraph()
    view.add_nodes_from(graph)
    for source, target, edge in graph.edges(data="record"):
        if edge.edge_type not in kinds or edge.resolution_status not in statuses:
            continue
        previous = view.get_edge_data(source, target)
        if (
            previous is None
            or previous["candidate"]
            and edge.resolution_status == "resolved"
        ):
            view.add_edge(
                source, target, candidate=edge.resolution_status == "candidate"
            )
    return view


def path_evidence(
    graph: nx.MultiDiGraph,
    path: list[str],
    relations: Iterable[str],
    include_candidate: bool = False,
) -> list[dict]:
    kinds = set(relations)
    statuses = {"resolved", "candidate"} if include_candidate else {"resolved"}
    records = []
    for source, target in pairwise(path):
        edges = [
            entry["record"]
            for entry in graph[source][target].values()
            if (
                entry["record"].edge_type in kinds
                and entry["record"].resolution_status in statuses
            )
        ]
        # One example per relation and certainty, in source order.
        seen = set()
        for edge in edges:
            key = edge.edge_type, edge.resolution_status
            if key not in seen:
                records.append(asdict(edge))
                seen.add(key)
    return records


def shortest_paths(
    graph: nx.MultiDiGraph,
    source: str,
    target: str,
    relations: list[str],
    depth: int,
    limit: int,
    include_candidate: bool = False,
) -> dict:
    view = projection(graph, relations, candidate=include_candidate)
    predecessors = nx.predecessor(view, source, cutoff=depth)
    if target not in predecessors:
        return {"found": False, "paths": [], "truncated": False}

    def paths(end: str):
        if end == source:
            yield [source]
        else:
            for previous in predecessors[end]:
                for path in paths(previous):
                    yield [*path, end]

    choices = list(islice(paths(target), limit + 1))
    return {
        "found": True,
        "truncated": len(choices) > limit,
        "paths": [
            {
                "nodes": [node_data(graph, key) for key in path],
                "depth": len(path) - 1,
                "evidence": path_evidence(graph, path, relations, include_candidate),
                "resolution_status": "candidate"
                if any(view[u][v]["candidate"] for u, v in pairwise(path))
                else "resolved",
            }
            for path in choices[:limit]
        ],
    }


def impacted(
    graph: nx.MultiDiGraph,
    targets: set[str],
    relations: list[str],
    depth: int,
    limit: int,
    node_type: str | None = None,
) -> dict:
    view = projection(graph, relations, candidate=True)
    queue = deque((key, False, 0) for key in sorted(targets))
    previous: dict[tuple[str, bool], tuple[str, bool] | None] = {
        (key, False): None for key in targets
    }
    records = {}
    totals: Counter = Counter()
    for_level = False
    while queue:
        key, candidate, distance = queue.popleft()
        if key not in targets and (
            not node_type or graph.nodes[key]["record"].node_type == node_type
        ):
            record = records.get(key)
            if record is None or record[0] and not candidate:
                records[key] = (candidate, distance)
        for source in view.predecessors(key):
            state = source, candidate or view[source][key]["candidate"]
            if state in previous:
                continue
            if distance >= depth:
                for_level = True
                continue
            previous[state] = (key, candidate)
            queue.append((*state, distance + 1))
    results = []
    ordered = sorted(records.items(), key=lambda item: (*item[1], item[0]))
    for index, (key, (candidate, distance)) in enumerate(ordered):
        kind = "candidate" if candidate else "direct" if distance == 1 else "transitive"
        totals[kind] += 1
        totals[graph.nodes[key]["record"].node_type] += 1
        if index >= limit:
            continue
        path, state = [], (key, candidate)
        while state is not None:
            path.append(state[0])
            state = previous[state]
        evidence = path_evidence(graph, path, relations, candidate)
        results.append(
            {
                "node": node_data(graph, key),
                "impact_type": kind,
                "impact_depth": distance,
                "path": path,
                "path_names": [
                    graph.nodes[item]["record"].qualified_name for item in path
                ],
                "relation_types": sorted({item["edge_type"] for item in evidence}),
                "evidence": evidence,
                "resolution_status": "candidate" if candidate else "resolved",
            }
        )
    return {
        "items": results,
        "total": len(records),
        "counts": dict(totals),
        "truncated": len(records) > limit,
        "depth_limited": for_level,
    }


def cycle_groups(graph: nx.MultiDiGraph):
    for relation in ("IMPORT", "CALL"):
        confirmed = projection(graph, [relation])
        expanded = projection(graph, [relation], candidate=True)
        for kind, view in (("resolved", confirmed), ("candidate", expanded)):
            for members in nx.strongly_connected_components(view):
                if len(members) == 1 and not view.has_edge(
                    next(iter(members)), next(iter(members))
                ):
                    continue
                if kind == "candidate" and not any(
                    value["candidate"]
                    for _, target, value in view.out_edges(members, data=True)
                    if target in members
                ):
                    continue
                yield (
                    relation,
                    ("candidate" if relation == "CALL" else kind),
                    members,
                    view,
                )


def cycle_details(graph: nx.MultiDiGraph, cycle, max_members: int) -> dict:
    relation, status, members, view = cycle
    subgraph = view.subgraph(members)
    uncertain = next(
        (
            (source, target)
            for source, target, data in subgraph.edges(data=True)
            if data["candidate"]
        ),
        None,
    )
    if uncertain:
        source, target = uncertain
        path = [source, *nx.shortest_path(subgraph, target, source)]
    else:
        loop = nx.find_cycle(subgraph)
        path = [loop[0][0], *(target for _, target in loop)]
    short = path[: max_members + 1]
    return {
        "edge_type": relation,
        "resolution_status": status,
        "member_count": len(members),
        "members": [node_data(graph, key) for key in sorted(members)[:max_members]],
        "path": short,
        "path_names": [graph.nodes[key]["record"].qualified_name for key in short],
        "evidence": path_evidence(graph, short, [relation], status == "candidate"),
        "truncated": len(members) > max_members or short != path,
    }


def statistics(graph: nx.MultiDiGraph, edges: Iterable[DependencyEdge]) -> dict:
    nodes = Counter(item.node_type for _, item in graph.nodes(data="record"))
    edges = list(edges)
    types = Counter(item.edge_type for item in edges)
    statuses = Counter(item.resolution_status for item in edges)
    return {
        "total_nodes": len(graph),
        "total_edges": len(edges),
        **{
            f"{kind}_nodes": nodes[kind]
            for kind in ("module", "class", "function", "method")
        },
        "import_edges": types["IMPORT"],
        "call_edges": types["CALL"],
        "inheritance_edges": types["INHERIT"],
        **{
            f"{kind}_edges": statuses[kind]
            for kind in ("resolved", "candidate", "unresolved", "external")
        },
        "circular_dependency_groups": sum(
            1
            for group in cycle_groups(graph)
            if group[0] == "IMPORT" and group[1] == "resolved"
        ),
    }
