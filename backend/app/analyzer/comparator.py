from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Any

from app.analyzer.python_ast import family
from app.analyzer.types import CodeSymbol


@dataclass(slots=True)
class SymbolChange:
    old_key: str | None
    new_key: str | None
    change_type: str
    symbol_type: str
    matching_method: str
    matching_confidence: str
    details: dict[str, Any] = field(default_factory=dict)
    evidence: list[dict[str, Any]] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def reference_delta(old, new, fields):
    def key(value):
        return tuple(value.get(field) for field in fields)

    removed = Counter(map(key, old)) - Counter(map(key, new))
    added = Counter(map(key, new)) - Counter(map(key, old))

    def select(values, counts):
        result = []
        for value in values:
            identity = key(value)
            if counts[identity]:
                result.append(value)
                counts[identity] -= 1
        return result

    return select(new, added), select(old, removed)


def signature_delta(old: dict | None, new: dict | None) -> dict[str, Any]:
    old, new = old or {}, new or {}
    before = {param["name"]: param for param in old.get("parameters", [])}
    after = {param["name"]: param for param in new.get("parameters", [])}
    old_order = [name for name in before if name in after]
    new_order = [name for name in after if name in before]
    modified = []
    for name in old_order:
        fields = [
            key
            for key in ("kind", "default", "annotation", "type_comment")
            if before[name][key] != after[name][key]
        ]
        if old_order.index(name) != new_order.index(name):
            fields.append("order")
        if fields:
            modified.append(
                {
                    "name": name,
                    "fields": fields,
                    "old": before[name],
                    "new": after[name],
                }
            )
    return {
        "added_parameters": [
            value for name, value in after.items() if name not in before
        ],
        "removed_parameters": [
            value for name, value in before.items() if name not in after
        ],
        "modified_parameters": modified,
        "parameter_order_changed": old_order != new_order,
        "returns_changed": old.get("returns") != new.get("returns"),
        "async_changed": old.get("is_async") != new.get("is_async")
        and bool(old and new),
    }


def child_delta(old: list[dict], new: list[dict]) -> dict[str, Any]:
    before = {child["local_key"].rsplit("/", 1)[-1]: child for child in old}
    after = {child["local_key"].rsplit("/", 1)[-1]: child for child in new}
    return {
        "added_children": [child for key, child in after.items() if key not in before],
        "removed_children": [
            child for key, child in before.items() if key not in after
        ],
        "modified_children": [
            child
            for key, child in after.items()
            if key in before
            and child["structure_hash"] != before[key]["structure_hash"]
        ],
    }


def build_change(
    old: CodeSymbol | None,
    new: CodeSymbol | None,
    change_type: str,
    method: str = "logical_key",
    confidence: str = "exact",
) -> SymbolChange:
    symbol = new or old
    assert symbol is not None
    change = SymbolChange(
        old.symbol_key if old else None,
        new.symbol_key if new else None,
        change_type,
        symbol.symbol_type,
        method,
        confidence,
    )
    if change_type == "unknown":
        change.warnings.append("另一版本不可比较或同名定义匹配不明确。")
        return change
    old_imports, new_imports = old.imports if old else [], new.imports if new else []
    import_key = (
        "import_type",
        "module",
        "imported_name",
        "alias",
        "relative_level",
        "conditional",
    )
    added_imports, removed_imports = reference_delta(
        old_imports, new_imports, import_key
    )
    added_calls, removed_calls = reference_delta(
        old.calls if old else [],
        new.calls if new else [],
        ("expression_hash",),
    )
    details = {
        "signature_changed": bool(
            old and new and old.signature_hash != new.signature_hash
        ),
        "body_changed": bool(old and new and old.body_hash != new.body_hash),
        "decorators_changed": bool(
            old and new and old.decorators_hash != new.decorators_hash
        ),
        "inheritance_changed": bool(old and new and old.bases != new.bases),
        "docstring_changed": bool(old and new and old.docstring != new.docstring),
        "location_changed": bool(
            old
            and new
            and (old.file_path, old.start_line, old.start_column)
            != (new.file_path, new.start_line, new.start_column)
        ),
        "added_imports": added_imports,
        "removed_imports": removed_imports,
        "added_calls": added_calls,
        "removed_calls": removed_calls,
    }
    if old and new and details["signature_changed"]:
        details.update(signature_delta(old.signature, new.signature))
    if symbol.symbol_type == "class" and change_type != "unchanged":
        details.update(
            child_delta(old.children if old else [], new.children if new else [])
        )
    change.details = details
    if confidence == "candidate":
        change.warnings.append("结构匹配仅表明重命名候选。")
    return change


def compare_symbols(
    old: list[CodeSymbol],
    new: list[CodeSymbol],
    *,
    comparable: bool = True,
    renamed_file: bool = False,
) -> list[SymbolChange]:
    if not comparable:
        return [
            build_change(symbol, None, "unknown", "unavailable_side", "unknown")
            for symbol in old
        ] + [
            build_change(None, symbol, "unknown", "unavailable_side", "unknown")
            for symbol in new
        ]
    before = {symbol.local_key: symbol for symbol in old}
    after = {symbol.local_key: symbol for symbol in new}
    changes = []
    folders = "git_renamed_path" if renamed_file else "logical_key"
    hash_before = Counter(
        (symbol.qualified_name, symbol.structure_hash) for symbol in old
    )
    hash_after = Counter(
        (symbol.qualified_name, symbol.structure_hash) for symbol in new
    )
    uncertain = set()
    for key in before.keys() & after.keys():
        a, b = before[key], after[key]
        if a.duplicate or b.duplicate:
            pair = (a.qualified_name, a.structure_hash)
            if (
                a.structure_hash != b.structure_hash
                or hash_before[pair] != 1
                or hash_after[pair] != 1
            ):
                uncertain.add(key)
                continue
        method = "duplicate_unique_structure" if a.duplicate or b.duplicate else folders
        if a.structure_hash != b.structure_hash:
            kind = "modified"
        elif a.file_path != b.file_path or a.start_line != b.start_line:
            kind = "moved"
        else:
            kind = "unchanged"
        changes.append(build_change(before.pop(key), after.pop(key), kind, method))

    def candidates(values):
        groups = defaultdict(list)
        for key, symbol in values.items():
            if not symbol.duplicate and symbol.signature_hash and symbol.body_hash:
                groups[
                    (
                        key.rsplit("/", 1)[0],
                        family(symbol.symbol_type),
                        symbol.signature_hash,
                        symbol.body_hash,
                        symbol.decorators_hash,
                    )
                ].append(key)
        return groups

    left, right = candidates(before), candidates(after)
    for match in left.keys() & right.keys():
        if len(left[match]) == len(right[match]) == 1:
            old_key, new_key = left[match][0], right[match][0]
            if before[old_key].name != after[new_key].name:
                changes.append(
                    build_change(
                        before.pop(old_key),
                        after.pop(new_key),
                        "renamed",
                        "unique_body_and_signature",
                        "candidate",
                    )
                )
    for values, kind in ((before, "deleted"), (after, "added")):
        for key, symbol in values.items():
            uncertain_key = key in uncertain
            changes.append(
                build_change(
                    symbol if kind == "deleted" else None,
                    symbol if kind == "added" else None,
                    "unknown" if uncertain_key else kind,
                    "duplicate_ambiguous" if uncertain_key else "not_matched",
                    "unknown" if uncertain_key else "exact",
                )
            )
    old_position = {symbol.symbol_key: symbol.start_line for symbol in old}
    new_position = {symbol.symbol_key: symbol.start_line for symbol in new}
    return sorted(
        changes,
        key=lambda item: (
            new_position[item.new_key] if item.new_key else old_position[item.old_key],
            item.new_key or item.old_key,
        ),
    )
