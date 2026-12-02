from dataclasses import asdict
from difflib import SequenceMatcher
from types import SimpleNamespace

import networkx as nx

from app.analyzer.comparator import compare_symbols
from app.analyzer.dependency.graph_builder import snapshot_graph
from app.analyzer.dependency.graph_query import cycle_groups, projection
from app.analyzer.dependency.types import identity
from app.analyzer.python_ast import PythonAnalyzer
from app.risk_engine.context import RiskContext, symbol_info


def adapt(symbol):
    return SimpleNamespace(
        id=symbol.symbol_key,
        qualified_name=symbol.qualified_name,
        payload=asdict(symbol),
    )


def analyze_snapshot(engine, row, base, current, label, execution=None):
    ctx = RiskContext(
        row.project_id,
        "",
        row.source["comparison_id"],
        row.commit_sha,
        row.id,
        "PARTIAL",
        {},
        ast_complete=True,
    )
    ctx.limitations.append("仅比较同时存在于原始基线与补丁范围内的 Python 文件。")
    ctx.comparison_ref = ctx.add(
        "GIT_DIFF", f"{row.id}:{label}:summary", "受限快照对比统计。"
    )
    analyzer = PythonAnalyzer()
    old_rows, new_rows = [], []
    added, removed = 0, 0
    for path, historical in base.items():
        source = current[path]
        before = analyzer.analyze(historical, path)
        after = analyzer.analyze(source, path)
        old_rows.extend(map(asdict, before))
        new_rows.extend(map(asdict, after))
        if historical == source:
            continue
        for tag, left, left_end, right, right_end in SequenceMatcher(
            None, historical.splitlines(), source.splitlines()
        ).get_opcodes():
            if tag != "equal":
                added += right_end - right
                removed += left_end - left
        reference = ctx.add(
            "GIT_DIFF", f"{row.id}:{label}:{path}", "受限快照中的差异文件。", path=path
        )
        ctx.files.append(
            {"path": path, "module": after[0].module_name, "ref": reference}
        )
        old = {item.symbol_key: item for item in before}
        new = {item.symbol_key: item for item in after}
        for change in compare_symbols(before, after):
            if change.change_type == "unknown":
                ctx.ast_complete = False
            if change.change_type in {"unchanged", "unknown"}:
                continue
            a, b = old.get(change.old_key), new.get(change.new_key)
            selected = b or a
            data = symbol_info(
                SimpleNamespace(
                    id=selected.symbol_key,
                    symbol_type=selected.symbol_type,
                    change_type=change.change_type,
                    details=change.details,
                ),
                adapt(selected),
                path,
                adapt(a) if a else None,
            )
            data["ref"] = ctx.add(
                "AST",
                f"{row.id}:{label}:{path}:{selected.symbol_key}",
                "基线与待验证快照的 AST 符号差异。",
                path=path,
                symbol=data["symbol"],
            )
            ctx.symbols.append(data)

    ctx.git.update(
        total_files=len(ctx.files),
        total_additions=added,
        total_deletions=removed,
        modules=len({item["module"] for item in ctx.files}),
    )
    args = sorted(base), row.commit_sha
    old_graph, _, old_warnings = snapshot_graph(
        args[0], old_rows, args[1], [], [], 1600, 5000
    )
    graph, edges, warnings = snapshot_graph(
        args[0], new_rows, args[1], [], [], 1600, 5000
    )
    changed = {identity("m", item["path"]) for item in ctx.files}
    confirmed = projection(graph, ["IMPORT"])
    extended = projection(graph, ["IMPORT"], candidate=True)
    targets = changed & set(confirmed.nodes)
    direct = {
        parent for key in targets for parent in confirmed.predecessors(key)
    } - changed
    transitive = (
        {parent for key in targets for parent in nx.ancestors(confirmed, key)}
        - changed
        - direct
    )
    candidate = (
        {parent for key in targets for parent in nx.ancestors(extended, key)}
        - changed
        - direct
        - transitive
    )
    ctx.dependency = {
        "direct": len(direct),
        "transitive": len(transitive),
        "candidate": len(candidate),
        "cycle_delta": sum(1 for _ in cycle_groups(graph))
        - sum(1 for _ in cycle_groups(old_graph)),
    }
    ctx.dep_complete = not (warnings or old_warnings)
    ctx.dependency_ref = ctx.add(
        "DEPENDENCY",
        f"{row.id}:{label}:dependency",
        "仅覆盖已纳入受限分析的 Python 文件之间的依赖关系。",
        metadata=ctx.dependency,
    )
    if execution and execution["results"]:
        test = ctx.add(
            "TEST",
            f"{row.id}:{label}:sandbox",
            "隔离验证配置与退出状态。",
            metadata=execution,
        )
        ctx.test = {"evidence_refs": [test], "status": execution["status"]}
    result = engine.evaluate(ctx)
    return {
        "score": result.scoring.model_dump(mode="json"),
        "confidence": result.confidence.model_dump(mode="json"),
        "findings": [finding.model_dump(mode="json") for finding in result.findings],
        "rules": [rule.model_dump(mode="json") for rule in result.rules],
        "evidence": [item.model_dump(mode="json") for item in result.evidence],
        "statistics": result.stats,
        "dependency": {
            "cycle_delta": ctx.dependency["cycle_delta"],
            "edges": len(edges),
            "unresolved": sum(edge.resolution_status == "unresolved" for edge in edges),
            "warnings": [*old_warnings, *warnings],
        },
    }


def reassess(engine, row, baseline, before, after, execution):
    if not baseline:
        return None
    old = analyze_snapshot(engine, row, baseline, before, "before")
    new = analyze_snapshot(engine, row, baseline, after, "after", execution)
    prior = {
        item["fingerprint"] for item in [*old["findings"], *row.source["findings"]]
    }
    newly_observed = [
        item["finding_id"]
        for item in new["findings"]
        if item["fingerprint"] not in prior
    ]
    known = set(newly_observed)
    critical = [
        item["finding_id"]
        for item in new["findings"]
        if item["finding_id"] in known and item["score"]["severity"] == "CRITICAL"
    ]
    return {
        "scope": "PATCH_FILES_WITH_HISTORICAL_BASELINE",
        "before": old,
        "after": new,
        "new_findings": newly_observed,
        "new_critical_findings": critical,
    }
