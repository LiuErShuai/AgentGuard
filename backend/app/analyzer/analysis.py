from dataclasses import asdict

from app.analyzer.change_mapper import map_diff_to_symbols
from app.analyzer.comparator import compare_symbols
from app.analyzer.registry import analyze_source
from app.analyzer.types import DEFAULT_LIMITS, AnalysisError, Limits


def analyze_file_versions(
    base: dict,
    target: dict,
    *,
    patch: str = "",
    truncated: bool = False,
    renamed_file: bool = False,
    limits: Limits = DEFAULT_LIMITS,
) -> dict:
    sides, diagnostics, states = [], [], []
    for name, spec in (("base", base), ("target", target)):
        symbols = []
        state = "absent"
        problem = spec.get("error")
        if problem:
            state = problem["status"]
        elif spec.get("source") is not None:
            try:
                symbols = analyze_source(spec["source"], spec["path"], limits)
                state = "completed"
            except AnalysisError as error:
                problem = error.diagnostic()
                state = error.status
        if problem:
            diagnostics.append({"side": name, **problem})
        sides.append(symbols)
        states.append(state)
    old, new = sides
    comparable = all(state in {"completed", "absent"} for state in states)
    if comparable:
        state = "completed"
    elif "completed" in states:
        state = "partial"
    else:
        state = next(
            value for value in ("failed", "skipped", "unsupported") if value in states
        )
    changes = compare_symbols(
        old, new, comparable=comparable, renamed_file=renamed_file
    )
    evidence, omitted = map_diff_to_symbols(patch, old, new)
    for item in changes:
        item.evidence = [
            *evidence.get(("base", item.old_key), []),
            *evidence.get(("target", item.new_key), []),
        ]
    warnings = []
    if truncated or omitted:
        warnings.append("Git 行级证据可能不完整，AST 比较仍使用历史 Blob。")
    if any(change.change_type == "unknown" for change in changes):
        warnings.append("部分符号缺少可靠的版本对应关系。")
        if state == "completed":
            state = "partial"
    structural = {"modified", "added", "deleted", "renamed"}
    return {
        "status": state,
        "base_status": states[0],
        "target_status": states[1],
        "diagnostics": diagnostics,
        "warnings": warnings,
        "evidence_truncated": truncated or omitted,
        "text_only": bool(
            patch
            and comparable
            and not any(item.change_type in structural for item in changes)
        ),
        "base_symbols": [asdict(symbol) for symbol in old],
        "target_symbols": [asdict(symbol) for symbol in new],
        "changes": [asdict(item) for item in changes],
    }
