import ast
import hashlib
import json
from collections import defaultdict
from pathlib import PurePosixPath
from typing import Any

from app.analyzer.source_loader import python_path
from app.analyzer.types import (
    DEFAULT_LIMITS,
    AnalysisError,
    CodeSymbol,
    Limits,
    limit_exceeded,
)

DEFINITION = ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef
FUNCTION = ast.FunctionDef | ast.AsyncFunctionDef


def digest(value: Any) -> str:
    canonical = json.dumps(
        value, ensure_ascii=True, sort_keys=True, separators=(",", ":")
    )
    return hashlib.sha256(canonical.encode("ascii")).hexdigest()


def fingerprint(node: ast.AST | list[ast.stmt]) -> str:
    if isinstance(node, ast.Module):
        node = ast.Module(
            body=node.body,
            type_ignores=[
                ast.TypeIgnore(lineno=0, tag=item.tag) for item in node.type_ignores
            ],
        )
    return digest(
        ast.dump(ast.Module(body=node, type_ignores=[]), include_attributes=False)
        if isinstance(node, list)
        else ast.dump(node, include_attributes=False)
    )


def expression(node: ast.AST | None) -> str | None:
    return ast.unparse(node) if node is not None else None


def parse_python_source(source: str, limits: Limits) -> ast.Module:
    if len(source.encode("utf-8")) > limits.max_file_bytes * 4:
        raise limit_exceeded()
    try:
        tree = ast.parse(
            source, filename="<historical-python-source>", type_comments=True
        )
    except SyntaxError as error:
        line = error.lineno or 1
        raise AnalysisError(
            "AST_PARSE_FAILED", f"当前 Python 解析器无法解析第 {line} 行。"
        ) from error
    except (MemoryError, RecursionError, ValueError) as error:
        raise limit_exceeded() from error
    stack: list[tuple[ast.AST, int]] = [(tree, 1)]
    count = 0
    while stack:
        node, depth = stack.pop()
        count += 1
        if count > limits.max_nodes or depth > limits.max_depth:
            raise limit_exceeded()
        stack.extend((child, depth + 1) for child in ast.iter_child_nodes(node))
    return tree


def function_signature(node: FUNCTION) -> dict[str, Any]:
    params = []

    def add(arg: ast.arg, kind: str, default: ast.expr | None = None) -> None:
        params.append(
            {
                "name": arg.arg,
                "kind": kind,
                "default": expression(default),
                "annotation": expression(arg.annotation),
                "type_comment": arg.type_comment,
            }
        )

    arguments = node.args
    positional = [*arguments.posonlyargs, *arguments.args]
    defaults = [None] * (len(positional) - len(arguments.defaults)) + arguments.defaults
    for index, arg in enumerate(positional):
        kind = (
            "positional_only"
            if index < len(arguments.posonlyargs)
            else "positional_or_keyword"
        )
        add(arg, kind, defaults[index])
    if arguments.vararg:
        add(arguments.vararg, "var_positional")
    for arg, default in zip(arguments.kwonlyargs, arguments.kw_defaults, strict=True):
        add(arg, "keyword_only", default)
    if arguments.kwarg:
        add(arguments.kwarg, "var_keyword")
    returns = expression(node.returns)
    prefix = "async def" if isinstance(node, ast.AsyncFunctionDef) else "def"
    type_params = [ast.unparse(value) for value in getattr(node, "type_params", ())]
    generic = f"[{', '.join(type_params)}]" if type_params else ""
    text = f"{prefix} {node.name}{generic}({ast.unparse(arguments)})"
    if returns is not None:
        text += f" -> {returns}"
    return {
        "name": node.name,
        "parameters": params,
        "returns": returns,
        "is_async": isinstance(node, ast.AsyncFunctionDef),
        "type_parameters": type_params,
        "type_comment": node.type_comment,
        "display": text,
    }


def family(kind: str) -> str:
    return kind.removeprefix("async_")


def module_name(path: str) -> str:
    return ".".join(PurePosixPath(path).with_suffix("").parts)


def assigned_names(node: ast.AST):
    if isinstance(node, ast.Name):
        yield node.id
    elif isinstance(node, ast.Tuple | ast.List):
        for item in node.elts:
            yield from assigned_names(item)
    elif isinstance(node, ast.Starred):
        yield from assigned_names(node.value)


class Visitor(ast.NodeVisitor):
    def __init__(
        self, path: str, source: str, tree: ast.Module, limits: Limits
    ) -> None:
        self.path = path
        self.mod = module_name(path)
        self.limits = limits
        self.records = 1
        self.conditional = 0
        self.groups: dict[tuple[str, str, str], list[CodeSymbol]] = defaultdict(list)
        self.symbols = [
            CodeSymbol(
                f"{path}::module",
                "module",
                self.mod,
                self.mod,
                "module",
                path,
                self.mod,
                None,
                1,
                max(1, len(source.splitlines())),
                0,
                0,
                fingerprint(tree),
                fingerprint(tree.body),
                docstring=ast.get_docstring(tree, clean=False),
            )
        ]
        self.scope = [self.symbols[0]]

    @property
    def parent(self) -> CodeSymbol:
        return self.scope[-1]

    def bump(self) -> None:
        self.records += 1
        if self.records > self.limits.max_records:
            raise limit_exceeded()

    def make(self, node: ast.AST, name: str, kind: str) -> CodeSymbol:
        self.bump()
        parent = self.parent
        group = self.groups[(parent.local_key, family(kind), name)]
        key = f"{parent.local_key}/{family(kind)}:{name}#{len(group) + 1}"
        name = (
            name
            if parent.symbol_type == "module"
            else f"{parent.qualified_name}.{name}"
        )
        decorators = getattr(node, "decorator_list", [])
        first = min(decorators, key=lambda item: item.lineno) if decorators else node
        symbol = CodeSymbol(
            f"{self.path}::{key}",
            key,
            name.rsplit(".", 1)[-1],
            name,
            kind,
            self.path,
            self.mod,
            parent.symbol_key,
            first.lineno,
            node.end_lineno,
            first.col_offset,
            node.end_col_offset,
            fingerprint(node),
            fingerprint(node.body) if isinstance(node, DEFINITION) else None,
            decorators=[ast.unparse(item) for item in decorators],
            decorators_hash=digest(
                [ast.dump(item, include_attributes=False) for item in decorators]
            ),
            docstring=ast.get_docstring(node, clean=False)
            if isinstance(node, DEFINITION)
            else None,
        )
        self.symbols.append(symbol)
        group.append(symbol)
        parent.children.append(
            {
                "name": symbol.name,
                "symbol_type": kind,
                "local_key": key,
                "structure_hash": symbol.structure_hash,
            }
        )
        return symbol

    def visit(self, node: ast.AST) -> Any:
        conditional = isinstance(node, ast.If | ast.Try | ast.TryStar | ast.Match)
        if conditional:
            self.conditional += 1
        try:
            return super().visit(node)
        finally:
            if conditional:
                self.conditional -= 1

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        symbol = self.make(node, node.name, "class")
        symbol.bases = [ast.unparse(base) for base in node.bases]
        for item in (
            *node.decorator_list,
            *node.bases,
            *node.keywords,
            *getattr(node, "type_params", ()),
        ):
            self.visit(item)
        self.visit_body(symbol, node.body)

    def visit_FunctionDef(self, node: FUNCTION) -> None:
        asynchronous = isinstance(node, ast.AsyncFunctionDef)
        if self.parent.symbol_type == "class":
            kind = "async_method" if asynchronous else "method"
        elif self.parent.symbol_type == "module":
            kind = "async_function" if asynchronous else "function"
        else:
            kind = "nested_function"
        symbol = self.make(node, node.name, kind)
        symbol.is_async = asynchronous
        signature = function_signature(node)
        symbol.signature = signature
        symbol.statement_spans = [
            (statement.lineno, statement.end_lineno) for statement in node.body[:1000]
        ]
        symbol.signature_hash = digest(
            {k: v for k, v in signature.items() if k not in {"name", "display"}}
        )
        if family(kind) == "method":
            recognized = {"staticmethod", "classmethod", "property"} & set(
                symbol.decorators
            )
            symbol.method_kind = (
                next(iter(recognized))
                if len(recognized) == 1
                else (
                    "constructor"
                    if node.name == "__init__"
                    else "unresolved"
                    if symbol.decorators
                    else "instance"
                )
            )
        for item in (
            *node.decorator_list,
            node.args,
            node.returns,
            *getattr(node, "type_params", ()),
        ):
            if item is not None:
                self.visit(item)
        self.visit_body(symbol, node.body)

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_body(self, symbol: CodeSymbol, statements: list[ast.stmt]) -> None:
        self.scope.append(symbol)
        for child in statements:
            self.visit(child)
        self.scope.pop()

    def visit_Assign(self, node: ast.Assign | ast.AnnAssign) -> None:
        scope = self.parent.symbol_type
        if scope in {"module", "class"}:
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            kind = "variable" if scope == "module" else "class_attribute"
            for name in dict.fromkeys(
                name for target in targets for name in assigned_names(target)
            ):
                self.make(node, name, kind)
        self.generic_visit(node)

    visit_AnnAssign = visit_Assign

    def visit_Import(self, node: ast.Import | ast.ImportFrom) -> None:
        plain = isinstance(node, ast.Import)
        for item in node.names:
            self.bump()
            self.parent.imports.append(
                {
                    "source_file": self.path,
                    "source_symbol_key": self.parent.symbol_key,
                    "import_type": "import" if plain else "from",
                    "module": item.name if plain else node.module,
                    "imported_name": None if plain else item.name,
                    "alias": item.asname,
                    "relative_level": 0 if plain else node.level,
                    "line_number": node.lineno,
                    "is_wildcard": item.name == "*",
                    "scope": family(self.parent.symbol_type),
                    "conditional": bool(self.conditional),
                    "resolution_status": "unresolved",
                }
            )

    visit_ImportFrom = visit_Import

    def visit_Call(self, node: ast.Call) -> None:
        self.bump()
        fn = node.func
        root = fn
        while isinstance(root, ast.Attribute):
            root = root.value
        kind = (
            "direct"
            if isinstance(fn, ast.Name)
            else "attribute"
            if isinstance(fn, ast.Attribute) and isinstance(root, ast.Name)
            else "dynamic"
            if isinstance(fn, ast.Attribute | ast.Call | ast.Subscript | ast.Lambda)
            else "unknown"
        )
        self.parent.calls.append(
            {
                "source_file": self.path,
                "caller_symbol_key": self.parent.symbol_key,
                "callee_expression": ast.unparse(fn),
                "callee_name": fn.id
                if isinstance(fn, ast.Name)
                else fn.attr
                if isinstance(fn, ast.Attribute)
                else None,
                "call_type": kind,
                "line_number": node.lineno,
                "column_number": node.col_offset,
                "positional_argument_count": sum(
                    not isinstance(arg, ast.Starred) for arg in node.args
                ),
                "keyword_argument_names": [
                    item.arg for item in node.keywords if item.arg is not None
                ],
                "has_star_args": any(isinstance(arg, ast.Starred) for arg in node.args),
                "has_star_kwargs": any(item.arg is None for item in node.keywords),
                "resolution_status": "unresolved",
                "expression_hash": fingerprint(node),
            }
        )
        self.generic_visit(node)


class PythonAnalyzer:
    def supports(self, path: str) -> bool:
        return python_path(path)

    def analyze(
        self, source: str, path: str, limits: Limits = DEFAULT_LIMITS
    ) -> list[CodeSymbol]:
        if not self.supports(path):
            raise AnalysisError(
                "UNSUPPORTED_LANGUAGE", "仅支持 .py 和 .pyi。", "unsupported"
            )
        tree = parse_python_source(source, limits)
        try:
            visitor = Visitor(path, source, tree, limits)
            visitor.visit(tree)
            for group in visitor.groups.values():
                if len(group) > 1:
                    for symbol in group:
                        symbol.duplicate = True
        except (RecursionError, MemoryError, ValueError) as error:
            raise limit_exceeded() from error
        return visitor.symbols
