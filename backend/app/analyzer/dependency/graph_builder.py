import re
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import asdict, replace

import networkx as nx

from app.analyzer.dependency.module_resolver import ModuleIndex
from app.analyzer.dependency.types import (
    DependencyEdge,
    DependencyNode,
    Match,
    Relation,
    identity,
)

TYPES = {
    "module": "module",
    "class": "class",
    "function": "function",
    "async_function": "function",
    "nested_function": "function",
    "method": "method",
    "async_method": "method",
}
QUALIFIED = re.compile(r"(?:[^\W\d]\w*)(?:\.[^\W\d]\w*)*\Z")


def symbol_node(symbol: dict) -> str:
    if symbol["symbol_type"] == "module":
        return identity("m", symbol["file_path"])
    return identity("s", symbol["symbol_key"])


class Resolver:
    def __init__(self, modules: ModuleIndex, symbols: list[dict]):
        self.modules = modules
        self.symbols = {item["symbol_key"]: item for item in symbols}
        self.members: dict[tuple[str, str], list[dict]] = defaultdict(list)
        for item in symbols:
            parent = item.get("parent_symbol_key")
            if parent:
                self.members[parent, item["name"]].append(item)
        self.roots = {
            identity("m", item["file_path"]): item["symbol_key"]
            for item in symbols
            if item["symbol_type"] == "module"
        }
        self.class_keys = {
            symbol_node(item): item["symbol_key"]
            for item in symbols
            if item["symbol_type"] == "class"
        }
        self.bases: dict[str, list[Match]] = {}

    def imported_module(self, item: dict) -> tuple[str | None, Match]:
        level = item["relative_level"]
        module = self.modules.absolute(item["source_file"], item["module"], level)
        imported = item["imported_name"]
        if module and imported and imported != "*":
            child = f"{module}.{imported}"
            found = self.modules.find(child, relative=True)
            if found.keys and not self.module_members(module, [imported]):
                return child, replace(found, conditional=item["conditional"])
        found = self.modules.find(module, relative=bool(level))
        return module, replace(found, conditional=item["conditional"])

    def module_members(self, module: str, parts: list[str]) -> list[dict]:
        keys = self.modules.find(module).keys
        return self.from_scopes(
            (self.roots[key] for key in keys if key in self.roots), parts
        )

    def from_scopes(self, scopes: Iterable[str], parts: list[str]) -> list[dict]:
        matches = []
        for name in parts:
            matches = [child for scope in scopes for child in self.members[scope, name]]
            scopes = [match["symbol_key"] for match in matches]
        return matches

    def scopes(self, caller: dict, *, include_caller: bool = True):
        # Python function bodies skip class namespaces during bare-name lookup.
        start = (
            caller
            if include_caller
            else self.symbols.get(caller.get("parent_symbol_key"))
        )
        while start:
            if start["symbol_type"] != "class" or not include_caller:
                yield start
            include_caller = True
            start = self.symbols.get(start.get("parent_symbol_key"))

    @staticmethod
    def targets(
        items: list[dict], allowed: set[str], conditional: bool = False
    ) -> Match:
        keys = tuple(
            dict.fromkeys(
                symbol_node(item)
                for item in items
                if TYPES.get(item["symbol_type"]) in allowed
            )
        )
        return Match(
            keys, "internal" if keys else "unknown", conditional or len(items) > 1
        )

    def imported_symbol(self, item: dict, parts: list[str], allowed: set[str]) -> Match:
        absolute = self.modules.absolute(
            item["source_file"], item["module"], item["relative_level"]
        )
        binding, module_match = self.imported_module(item)
        if not absolute or not binding:
            return Match()
        if module_match.status == "external":
            return module_match
        if not module_match.keys:
            return Match()
        ambiguous = item["conditional"] or len(module_match.keys) > 1
        if item["import_type"] == "import" and not item["alias"]:
            prefix = absolute.split(".")
            if parts[: len(prefix)] != prefix:
                return Match()
            tail = parts[len(prefix) :]
        else:
            tail = parts[1:]
        if item["import_type"] == "from" and binding == absolute:
            tail = [item["imported_name"], *tail]
        # A bound package can expose a tracked submodule explicitly named in the call.
        for count in range(len(tail) - 1, -1, -1):
            module = ".".join([binding, *tail[:count]])
            found = self.modules.find(module, relative=True)
            if found.keys:
                targets = self.targets(
                    self.module_members(module, tail[count:]),
                    allowed,
                    ambiguous or len(found.keys) > 1 or count > 0,
                )
                if targets.keys or count == 0:
                    return targets
        return Match()

    def lookup(
        self,
        caller: dict,
        expression: str,
        line: int,
        allowed: set[str],
        *,
        include_caller: bool = True,
    ) -> Match:
        if not QUALIFIED.fullmatch(expression):
            return Match()
        parts = expression.split(".")
        name = parts[0]
        for scope in self.scopes(caller, include_caller=include_caller):
            parameters = (scope.get("signature") or {}).get("parameters", [])
            if any(item["name"] == name for item in parameters):
                return Match()
            definitions = self.members[scope["symbol_key"], name]
            bindings = [
                item
                for item in scope.get("imports", [])
                if not item["is_wildcard"]
                and name
                == (
                    item["alias"]
                    or item["imported_name"]
                    or item["module"].split(".")[0]
                )
                and (scope is not caller or item["line_number"] <= line)
            ]
            if not definitions and not bindings:
                continue
            local = self.targets(
                self.from_scopes([scope["symbol_key"]], parts), allowed
            )
            matches = [self.imported_symbol(item, parts, allowed) for item in bindings]
            keys = tuple(
                dict.fromkeys(key for match in [local, *matches] for key in match.keys)
            )
            if keys:
                uncertain = (
                    len(definitions) + len(bindings) > 1
                    or local.conditional
                    or any(match.conditional for match in matches)
                )
                return Match(keys, "internal", uncertain)
            if len(matches) == 1 and not definitions:
                return matches[0]
            return Match()
        return Match()

    def inheritance(self, item: dict, expression: str) -> Match:
        found = self.lookup(
            item, expression, item["start_line"], {"class"}, include_caller=False
        )
        if found.category == "unknown" and expression == "object":
            return Match(category="stdlib")
        return found

    def call(self, item: dict, expression: str, line: int) -> Match:
        parent = self.symbols.get(item.get("parent_symbol_key"))
        if parent and parent["symbol_type"] == "class":
            prefix, _, member = expression.partition(".")
            if member.isidentifier():
                params = (item.get("signature") or {}).get("parameters", [])
                if prefix == "self" and params and params[0]["name"] == "self":
                    methods = self.members[parent["symbol_key"], member]
                    return self.targets(methods, {"method"})
                if prefix == "super()" and item.get("method_kind") != "staticmethod":
                    bases = self.bases.get(parent["symbol_key"], [])
                    names = {key for base in bases for key in base.keys}
                    methods = self.from_scopes(
                        (self.class_keys[key] for key in sorted(names)),
                        [member],
                    )
                    return self.targets(
                        methods,
                        {"method"},
                        len(bases) != 1
                        or any(base.status != "resolved" for base in bases),
                    )
        return self.lookup(item, expression, line, {"function", "method", "class"})


def edge_records(source: str, kind: Relation, match: Match, evidence: dict, **metadata):
    status = match.status
    for target in match.keys or (None,):
        yield DependencyEdge(
            source,
            target,
            kind,
            status,
            {"resolved": "high", "candidate": "low"}.get(status, "none"),
            evidence["source_file"],
            evidence["line_number"],
            evidence,
            {"category": match.category, **metadata},
        )


def snapshot_graph(
    paths: list[str],
    symbols: list[dict],
    commit: str,
    roots: list[str],
    third_party: list[str],
    max_nodes: int,
    max_edges: int,
) -> tuple[nx.MultiDiGraph, list[DependencyEdge], list[str]]:
    index = ModuleIndex(paths, roots, third_party)
    graph = nx.MultiDiGraph()
    warnings: list[str] = []
    path_modules = {
        item["file_path"]: item for item in symbols if item["symbol_type"] == "module"
    }
    for path, name in index.paths.items():
        key = identity("m", path)
        graph.add_node(
            key,
            record=DependencyNode(
                key,
                "module",
                name.rsplit(".", 1)[-1] if name else path.rsplit("/", 1)[-1],
                name or path,
                path,
                name,
                path_modules.get(path, {}).get("symbol_key"),
                commit,
                {
                    "covered": path in path_modules,
                    "package": path in index.packages,
                    "ambiguous": bool(name and len(index.by_name[name]) > 1),
                },
            ),
        )
        if len(graph) == max_nodes:
            break
    for name, key in index.namespaces.items():
        if len(graph) >= max_nodes:
            break
        graph.add_node(
            key,
            record=DependencyNode(
                key,
                "module",
                name.rsplit(".", 1)[-1],
                name,
                None,
                name,
                None,
                commit,
                {"namespace": True},
            ),
        )
    expected = len(paths) + len(index.namespaces)
    for item in symbols:
        kind = TYPES.get(item["symbol_type"])
        if not kind or kind == "module":
            continue
        expected += 1
        key = symbol_node(item)
        path = item["file_path"]
        if len(graph) >= max_nodes or identity("m", path) not in graph:
            continue
        module = index.paths.get(path)
        graph.add_node(
            key,
            record=DependencyNode(
                key,
                kind,
                item["name"],
                item["qualified_name"],
                path,
                module,
                item["symbol_key"],
                commit,
                {
                    "start_line": item["start_line"],
                    "end_line": item["end_line"],
                    "scope": item.get("parent_symbol_key"),
                },
            ),
        )
    if expected > len(graph):
        warnings.append("节点达到上限，依赖图仅覆盖已保存节点。")
    resolver = Resolver(index, symbols)
    for item in symbols:
        if item["symbol_type"] == "class":
            resolver.bases[item["symbol_key"]] = [
                resolver.inheritance(item, base) for base in item.get("bases", [])
            ]

    def records():
        for item in symbols:
            key = symbol_node(item)
            if item["file_path"] not in index.paths:
                continue
            for reference in item.get("imports", []):
                module, match = resolver.imported_module(reference)
                import_source = identity("m", item["file_path"])
                yield from edge_records(
                    import_source,
                    "IMPORT",
                    match,
                    reference,
                    module=module,
                    wildcard=reference["is_wildcard"],
                )
            if key not in graph:
                continue
            for reference in item.get("calls", []):
                match = resolver.call(
                    item, reference["callee_expression"], reference["line_number"]
                )
                yield from edge_records(key, "CALL", match, reference)
            for expression, match in zip(
                item.get("bases", []),
                resolver.bases.get(item["symbol_key"], []),
                strict=True,
            ):
                yield from edge_records(
                    key,
                    "INHERIT",
                    match,
                    {
                        "source_file": item["file_path"],
                        "line_number": item["start_line"],
                        "expression": expression,
                        "line_precision": "class_start",
                        "source_symbol_key": item["symbol_key"],
                    },
                )

    edges = []
    missing = False
    for record in records():
        if record.source_node_key not in graph:
            continue
        if record.target_node_key and record.target_node_key not in graph:
            missing = True
            record = replace(
                record,
                target_node_key=None,
                resolution_status="unresolved",
                confidence_level="none",
                metadata={**record.metadata, "omitted_target": True},
            )
        if len(edges) >= max_edges:
            warnings.append("关系达到上限，依赖图仅覆盖已保存关系。")
            break
        index_edge = len(edges)
        edges.append(record)
        if record.target_node_key:
            graph.add_edge(
                record.source_node_key,
                record.target_node_key,
                key=index_edge,
                index=index_edge,
                record=record,
            )
    if missing:
        warnings.append("部分关系目标因图规模限制省略。")
    return graph, edges, warnings


def graph_from_rows(
    nodes: Iterable[dict], edges: Iterable[tuple[int, dict]]
) -> nx.MultiDiGraph:
    graph = nx.MultiDiGraph()
    for data in nodes:
        node = DependencyNode(**data)
        graph.add_node(node.node_key, record=node)
    for index, data in edges:
        edge = DependencyEdge(**data)
        if edge.target_node_key:
            graph.add_edge(
                edge.source_node_key,
                edge.target_node_key,
                key=index,
                index=index,
                record=edge,
            )
    return graph


def node_data(graph: nx.MultiDiGraph, key: str) -> dict:
    return asdict(graph.nodes[key]["record"])
