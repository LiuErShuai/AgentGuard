from dataclasses import asdict
from pathlib import Path

import networkx as nx
import pytest
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from alembic import command
from app.analyzer.dependency.graph_builder import graph_from_rows, snapshot_graph
from app.analyzer.dependency.graph_query import (
    cycle_details,
    cycle_groups,
    impacted,
    shortest_paths,
    statistics,
)
from app.analyzer.dependency.module_resolver import ModuleIndex
from app.analyzer.registry import analyze_source
from app.core.config import Settings
from app.core.database import Database
from app.models.dependency import DependencyEdgeRecord, DependencyNodeRecord
from tests.dependency_fixture import SOURCES, build
from tests.structure_fixture import snapshot
from tests.test_projects import migrate

CALL = ["CALL"]


def make_graph(sources, **settings):
    symbols = [
        asdict(symbol)
        for path, source in sources.items()
        for symbol in analyze_source(source, path)
    ]
    return snapshot_graph(
        list(sources),
        symbols,
        "a" * 40,
        settings.get("roots", ["."]),
        settings.get("third_party", ["numpy"]),
        settings.get("max_nodes", 100),
        settings.get("max_edges", 200),
    )


def key(graph, name, kind=None):
    return next(
        key
        for key, node in graph.nodes(data="record")
        if node.qualified_name == name and (kind is None or node.node_type == kind)
    )


def test_module_index_roots_namespace_relative_and_ambiguity():
    index = ModuleIndex(
        [
            "src/pkg/__init__.py",
            "src/pkg/pipeline.py",
            "lib/pkg/pipeline.py",
            "src/pkg/ext/job.py",
            "src/wrong-name.py",
            "outside.py",
        ],
        ["src", "lib"],
        ["numpy"],
    )
    assert index.paths["src/pkg/__init__.py"] == "pkg"
    assert index.paths["src/wrong-name.py"] is index.paths["outside.py"] is None
    assert index.find("pkg.ext").category == "namespace"
    assert index.find("pkg.pipeline").status == "candidate"
    assert index.absolute("src/pkg/ext/job.py", "pipeline", 2) == "pkg.pipeline"
    assert index.absolute("src/pkg/__init__.py", None, 1) == "pkg"
    assert index.absolute("src/pkg/pipeline.py", "outside", 3) is None
    assert index.find("numpy.core").category == "third_party"
    assert index.find("os").category == "stdlib"
    assert index.find("pkg.missing").status == "unresolved"


def test_resolution_import_call_and_inheritance():
    graph, edges, warnings = make_graph(
        {
            "src/p/__init__.py": "from . import utility\n",
            "src/p/utility.py": (
                "class Base:\n    def save(self): return 1\ndef work(): return 1\n"
            ),
            "src/p/use.py": (
                "import os\nimport numpy as np\nimport missing\n"
                "from .utility import *\nfrom .utility import Base as Parent, work\n"
                "import p.utility as utility\n"
                "class Local: pass\nclass Item(Parent, Local, object, factory()):\n"
                "    def go(self):\n        self.verify()\n        super().save()\n"
                "        return utility.work()\n"
                "    def verify(self): return work()\n"
                "def nearby(): return nearby()\n"
                "def duplicate(): pass\ndef duplicate(): pass\n"
                "def test(obj):\n    duplicate()\n"
                "    factory().save()\n    obj.save()\n"
                "    nearby()\n    np.array([])\n"
            ),
        },
        roots=["src"],
    )
    assert not warnings
    assert isinstance(graph, nx.MultiDiGraph)
    by_expr = {}
    for edge in edges:
        evidence = edge.evidence
        expression = evidence.get("callee_expression") or evidence.get("expression")
        if expression:
            by_expr.setdefault(expression, []).append(edge)
    assert by_expr["Parent"][0].target_node_key == key(graph, "Base")
    assert by_expr["Local"][0].target_node_key == key(graph, "Local")
    assert by_expr["object"][0].resolution_status == "external"
    assert by_expr["factory()"][0].target_node_key is None
    assert by_expr["self.verify"][0].target_node_key == key(graph, "Item.verify")
    assert by_expr["super().save"][0].target_node_key == key(graph, "Base.save")
    assert by_expr["super().save"][0].resolution_status == "candidate"
    assert by_expr["utility.work"][0].target_node_key == key(graph, "work")
    assert by_expr["work"][0].target_node_key == key(graph, "work")
    assert len(by_expr["nearby"]) == 2
    assert all(edge.resolution_status == "candidate" for edge in by_expr["duplicate"])
    assert len(by_expr["duplicate"]) == 2
    assert by_expr["factory().save"][0].target_node_key is None
    assert by_expr["obj.save"][0].resolution_status == "unresolved"
    assert by_expr["np.array"][0].resolution_status == "external"
    imports = [edge for edge in edges if edge.edge_type == "IMPORT"]
    assert {edge.metadata["category"] for edge in imports} >= {
        "internal",
        "stdlib",
        "third_party",
        "unknown",
    }
    assert any(
        edge.metadata["wildcard"] and edge.resolution_status == "resolved"
        for edge in imports
    )
    assert all(edge.source_file and edge.line_number >= 1 for edge in edges)


def test_reverse_traversal_cycles_paths_graph_rebuild_and_limits():
    graph, edges, _ = make_graph(SOURCES)
    total, caller = key(graph, "calculate_total"), key(graph, "handle_request")
    result = impacted(graph, {total}, CALL, 5, 100)
    levels = {
        row["node"]["name"]: (row["impact_depth"], row["impact_type"])
        for row in result["items"]
    }
    assert levels == {
        "save_order": (1, "direct"),
        "create_order": (2, "transitive"),
        "handle_request": (3, "transitive"),
        "experimental": (1, "candidate"),
    }
    assert impacted(graph, {total}, ["IMPORT"], 2, 100)["total"] == 0
    assert impacted(graph, {total}, CALL, 2, 1)["depth_limited"]
    assert impacted(graph, {total}, CALL, 4, 1)["truncated"]
    assert not shortest_paths(graph, caller, total, CALL, 1, 3)["found"]
    assert not shortest_paths(graph, total, caller, CALL, 5, 3)["found"]
    route = shortest_paths(graph, caller, total, CALL, 5, 3)["paths"][0]
    assert [node["name"] for node in route["nodes"]] == [
        "handle_request",
        "create_order",
        "save_order",
        "calculate_total",
    ]
    assert route["depth"] == 3 and len(route["evidence"]) == 3
    cycles = [cycle_details(graph, cycle, 5) for cycle in cycle_groups(graph)]
    assert any(
        cycle["edge_type"] == "IMPORT"
        and cycle["resolution_status"] == "resolved"
        and {node["name"] for node in cycle["members"]} == {"module_a", "module_b"}
        for cycle in cycles
    )
    assert any(
        cycle["edge_type"] == "CALL" and cycle["resolution_status"] == "candidate"
        for cycle in cycles
    )
    rebuilt = graph_from_rows(
        (asdict(node) for _, node in graph.nodes(data="record")),
        ((i, asdict(edge)) for i, edge in enumerate(edges)),
    )
    assert statistics(rebuilt, edges) == statistics(graph, edges)
    limited, kept, warnings = make_graph(SOURCES, max_nodes=3, max_edges=1)
    assert len(limited) == 3 and len(kept) <= 1 and warnings


def test_parallel_edges_self_loop_and_bounded_equal_shortest_paths():
    graph, edges, _ = make_graph(
        {
            "x.py": (
                "import x\nimport x\ndef start():\n    a()\n    b()\n"
                "def a(): end()\ndef b(): end()\ndef end(): end()\n"
            ),
        }
    )
    module, start, end = key(graph, "x"), key(graph, "start"), key(graph, "end")
    assert graph.number_of_edges(module, module) == 2
    assert graph.has_edge(end, end)
    assert statistics(graph, edges)["circular_dependency_groups"] == 1
    result = shortest_paths(graph, start, end, CALL, 2, 1)
    assert result["truncated"] and len(result["paths"]) == 1
    assert len(shortest_paths(graph, start, end, CALL, 2, 2)["paths"]) == 2
    assert not shortest_paths(graph, start, end, ["IMPORT"], 5, 2)["found"]


@pytest.fixture(scope="module")
def repository(tmp_path_factory):
    return build(tmp_path_factory.mktemp("dependency") / "graph-tmp")


def test_api_persistence_change_mapping_and_readonly(
    client: TestClient, settings: Settings, repository
):
    database = Database(settings)
    api = "/api/v1"
    try:
        with database.engine.begin() as connection:
            cfg = Config(Path(__file__).resolve().parents[1] / "alembic.ini")
            cfg.attributes["connection"] = connection
            command.upgrade(cfg, "0003_structure_analysis")
        project = client.post(
            api + "/projects",
            json={
                "name": "Graph sample",
                "repository_path": repository["root"],
            },
        ).json()
        endpoint = f"{api}/projects/{project['id']}/comparisons"

        def prepare(sha):
            comp = client.post(
                endpoint, json={"compare_mode": "parent", "target_commit": sha}
            )
            assert comp.status_code == 201, comp.text
            source = client.post(
                f"{api}/comparisons/{comp.json()['comparison_id']}/structure-analyses"
            )
            assert source.status_code == 201, source.text
            return source.json()

        source = prepare(repository["target"])
        create = f"{api}/structure-analyses/{source['id']}/dependency-analyses"
        assert client.get(create).status_code == 503
        migrate(database, compare=True)
        partial = client.post(create)
        assert partial.status_code == 201, partial.text
        snapshot_only = partial.json()
        assert snapshot_only["status"] == "partial"
        assert (
            snapshot_only["graph_statistics"]["sides"]["target"]["covered_files"] == 1
        )
        assert (
            client.delete(
                f"{api}/dependency-analyses/{snapshot_only['id']}"
            ).status_code
            == 204
        )
        prepare(repository["base"])
        response = client.post(
            create, json={"source_roots": ["."], "commit_sha": repository["target"]}
        )
        assert response.status_code == 201, response.text
        analysis = response.json()
        assert analysis["status"] == "completed"
        assert analysis["graph_statistics"]["circular_dependency_groups"] == 1
        assert analysis["graph_statistics"]["sides"]["target"]["covered_files"] == 7
        resource = f"{api}/dependency-analyses/{analysis['id']}"
        nodes = client.get(
            resource + "/nodes", params={"node_type": "function", "page_size": 100}
        ).json()["items"]
        names = {item["name"]: item["node_key"] for item in nodes}
        total, create_order = names["calculate_total"], names["create_order"]
        assert client.get(resource + "/nodes/" + total).status_code == 200
        neighbors = client.get(
            resource + f"/nodes/{create_order}/dependents", params={"edge_type": "CALL"}
        ).json()
        assert neighbors["items"][0]["node"]["name"] == "handle_request"
        assert (
            client.get(resource + f"/nodes/{create_order}/dependencies").json()[
                "items"
            ][0]["node"]["name"]
            == "save_order"
        )
        assert client.get(resource + "/graph", params={"page_size": 2}).json()[
            "truncated"
        ]
        assert (
            len(
                client.get(resource + "/graph", params={"node_key": total}).json()[
                    "nodes"
                ]
            )
            >= 3
        )
        assert (
            client.get(
                resource + "/edges", params={"resolution_status": "unresolved"}
            ).json()["total"]
            > 0
        )
        direct = client.post(
            resource + "/impact/direct", json={"node_key": total, "relations": CALL}
        )
        assert direct.status_code == 200, direct.text
        assert direct.json()["counts"]["direct"] == 1
        deep = client.post(
            resource + "/impact/transitive", json={"node_key": total, "relations": CALL}
        ).json()
        assert deep["counts"]["transitive"] == 2
        path = client.post(
            resource + "/paths",
            json={
                "source_node_key": names["handle_request"],
                "target_node_key": total,
            },
        ).json()
        assert path["paths"][0]["depth"] == 3
        changed = client.get(resource + "/change-impact").json()
        assert any(row["node"]["node_key"] == total for row in changed["changed"])
        assert changed["sides"]["target"]["counts"]["transitive"] == 4
        assert client.get(resource + "/cycles").json()["total"] == 2
        assert client.get(resource + "/impacts").json()["total"] == 3
        assert (
            client.get(resource + f"/impacts/{deep['id']}").json()["counts"]
            == deep["counts"]
        )
        assert client.get(resource + "/nodes/m-" + "a" * 64).status_code == 404
        assert client.post(create, json={"commit_sha": "2" * 40}).status_code == 422
        assert (
            client.post(create, json={"source_roots": ["../outside"]}).status_code
            == 422
        )
        second = client.post(create, json={"commit_sha": repository["base"]}).json()
        assert second["id"] != analysis["id"]
        assert second["analysis_options"]["default_side"] == "base"
        assert client.get(create).json()["total"] == 2
        assert (
            client.get(resource + "/statistics").json() == analysis["graph_statistics"]
        )
        assert client.delete(resource).status_code == 204
        assert client.get(resource).status_code == 404
        assert (
            client.delete(f"{api}/structure-analyses/{source['id']}").status_code == 204
        )
        with database.session() as session:
            for model in (DependencyNodeRecord, DependencyEdgeRecord):
                assert session.scalar(select(func.count()).select_from(model)) == 0
        root = Path(repository["root"])
        assert snapshot(root) == repository["snapshot"]
        assert not (root / "EXECUTED").exists() and not (root / "__pycache__").exists()
    finally:
        database.close_database()
