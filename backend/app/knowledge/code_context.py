import ast
import re
from collections import defaultdict
from textwrap import dedent

from app.analyzer.dependency.module_resolver import ModuleIndex
from app.knowledge.splitters import SYMBOL_KINDS

FUNCTION_KINDS = SYMBOL_KINDS - {"class"}
IDENTIFIER = re.compile(r"\b[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*\b")
CALL = re.compile(r"\b([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*)\s*\(")
NAMED_FUNCTION = re.compile(
    r"(?:\bfunction\s+|函数\s*)([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*)"
)
MAX_CODE_ITEMS = 16


def query_names(query):
    return list(dict.fromkeys(IDENTIFIER.findall(query)))[:48]


def query_targets(query):
    if IDENTIFIER.fullmatch(query.strip()):
        return [query.strip()]
    return list(dict.fromkeys(CALL.findall(query) + NAMED_FUNCTION.findall(query)))[:6]


def symbol_match(metadata, names):
    if metadata.get("symbol_type") not in FUNCTION_KINDS:
        return 0
    symbol = metadata.get("symbol_name", "")
    module = metadata.get("module_name", "")
    short = symbol.rsplit(".", 1)[-1]
    qualified = f"{module}.{symbol}"
    if qualified in names or ("." in symbol and symbol in names):
        return 2
    if short in names and not any(name.endswith("." + short) for name in names):
        return 1
    return 0


def parsed_python(content):
    try:
        return ast.parse(dedent(content))
    except (SyntaxError, ValueError, RecursionError):
        return None


def module_bindings(tree, path):
    index = ModuleIndex([path], ["."], [])
    for item in tree.body:
        if isinstance(item, ast.ImportFrom):
            module = index.absolute(path, item.module, item.level)
            if not module:
                continue
            for alias in item.names:
                if alias.name != "*":
                    yield alias.asname or alias.name, (module, alias.name)
        elif isinstance(item, ast.Import):
            for alias in item.names:
                yield alias.asname or alias.name, (alias.name, "")


def calls_in_definition(content):
    tree = parsed_python(content)
    if tree is None:
        return set()
    calls = set()
    local = set()
    pending = list(tree.body)
    if len(pending) == 1 and isinstance(
        pending[0], (ast.FunctionDef, ast.AsyncFunctionDef)
    ):
        function = pending[0]
        local.update(
            argument.arg
            for argument in ast.walk(function.args)
            if isinstance(argument, ast.arg)
        )
        pending = list(function.body)
    while pending:
        node = pending.pop()
        if isinstance(
            node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)
        ):
            if not isinstance(node, ast.Lambda):
                local.add(node.name)
            continue
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            local.add(node.id)
        if isinstance(node, ast.alias):
            local.add(node.asname or node.name.partition(".")[0])
        if isinstance(node, ast.Call):
            if isinstance(node.func, (ast.Name, ast.Attribute)):
                calls.add(ast.unparse(node.func))
        pending.extend(ast.iter_child_nodes(node))
    return {call for call in calls if call.partition(".")[0] not in local}


def function_rows(group, fetch):
    first = group[0]
    metadata = first["metadata"]
    if not any(row["metadata"].get("partial_symbol") for row in group):
        return group[:1], True
    rows = (
        fetch(
            file_path=first["file_path"],
            symbol_key=metadata.get("symbol_key"),
        )
        if metadata.get("symbol_key")
        else group
    )
    rows = sorted(rows or group, key=lambda row: row["metadata"].get("chunk_index", 0))
    cursor = metadata.get("symbol_start_line")
    if cursor is None:
        return rows, False
    for row in rows:
        if row["start_line"] != cursor:
            return rows, False
        cursor = row["end_line"] + 1
    return rows, cursor == (metadata.get("symbol_end_line") or 0) + 1


def build_code_context(query, results, ranked, fetch, *, explicit_path=None):
    names = set(query_names(query))
    groups = defaultdict(list)
    for row in ranked:
        if symbol_match(row["metadata"], names):
            key = (
                row["file_path"],
                row["metadata"].get("symbol_key") or row["symbol_name"],
            )
            groups[key].append(row)
    by_name = defaultdict(list)
    for group in groups.values():
        by_name[group[0]["symbol_name"].rsplit(".", 1)[-1]].append(group)
    anchors, ambiguous = [], []
    for short, matching in by_name.items():
        if len(matching) == 1:
            anchors.append(matching[0])
        else:
            explicit = [
                group
                for group in matching
                if symbol_match(group[0]["metadata"], names) == 2
                or (explicit_path and group[0]["file_path"] == explicit_path)
                or group[0]["file_path"] in query
            ]
            if len(explicit) == 1:
                anchors.append(explicit[0])
            else:
                ambiguous.append(short)

    targets = query_targets(query)
    if not anchors and not targets and not ambiguous:
        return results, None
    ordered, included = [], set()
    incomplete, covered, resolved = [], set(), set()

    def add(rows, role):
        for row in rows:
            ident = row["evidence_id"]
            if ident not in included and len(ordered) < MAX_CODE_ITEMS:
                included.add(ident)
                ordered.append({**row, "context_role": role})

    links = []
    imports = []
    for group in anchors[:4]:
        row = group[0]
        parts, complete = function_rows(group, fetch)
        add(parts, "definition")
        symbol = row["symbol_name"]
        covered.update((symbol, f"{row['metadata'].get('module_name')}.{symbol}"))
        if not complete or any(part["evidence_id"] not in included for part in parts):
            incomplete.append(symbol)
        if not complete:
            continue
        # Match named calls to exact published modules, never to a global short name.
        calls = calls_in_definition("\n".join(part["content"] for part in parts))
        if not calls:
            continue
        bindings = defaultdict(list)
        rebound = set()
        for helper in fetch(file_path=row["file_path"], chunk_type="module"):
            tree = parsed_python(helper["content"])
            if tree is None:
                continue
            rebound.update(
                node.id
                for node in ast.walk(tree)
                if isinstance(node, ast.Name)
                and isinstance(node.ctx, (ast.Store, ast.Del))
            )
            for alias, target in module_bindings(tree, row["file_path"]):
                bindings[alias].append((target, helper))
        for call in sorted(calls)[:12]:
            matching = [
                (alias, target, helper)
                for alias, values in bindings.items()
                if (call == alias or call.startswith(alias + "."))
                and alias.partition(".")[0] not in rebound
                for target, helper in values
            ]
            if len(matching) != 1:
                continue
            alias, (module, member), helper = matching[0]
            name = ".".join(filter(None, (member, call[len(alias) :].lstrip("."))))
            imports.append(helper)
            if name:
                links.append((module, name))

    for module, name in list(dict.fromkeys(links))[:6]:
        candidates = fetch(module_name=module, symbol_name=name)
        identities = {
            (row["file_path"], row["metadata"].get("symbol_key")) for row in candidates
        }
        if len(identities) != 1 or not all(
            row["metadata"].get("symbol_type") in FUNCTION_KINDS for row in candidates
        ):
            incomplete.append(f"{module}.{name}")
            continue
        parts, complete = function_rows(candidates, fetch)
        add(parts, "dependency")
        resolved.update((name, f"{module}.{name}"))
        if not complete or any(part["evidence_id"] not in included for part in parts):
            incomplete.append(f"{module}.{name}")
    add(imports, "import")
    if any(row["evidence_id"] not in included for row in imports):
        incomplete.append("imports")
    missing = sorted(set(targets) - covered - resolved)
    ambiguous = [name for name in ambiguous if name not in resolved]
    # An ambiguous definition must not consume the rest of the targeted context.
    add(
        (row for row in results if not symbol_match(row["metadata"], names)),
        "support",
    )
    return ordered, {
        "status": "UNKNOWN" if missing or ambiguous or incomplete else "AVAILABLE",
        "missing_symbols": missing,
        "ambiguous_symbols": ambiguous,
        "incomplete_symbols": list(dict.fromkeys(incomplete)),
    }
