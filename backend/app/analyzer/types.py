import sys
from dataclasses import dataclass, field
from typing import Any, Protocol

ANALYZER_VERSION = "python-ast-v1"
PARSER_VERSION = f"CPython AST {sys.version_info.major}.{sys.version_info.minor}"


class AnalysisError(Exception):
    def __init__(self, code: str, message: str, status: str = "failed") -> None:
        super().__init__(message)
        self.code = code
        self.status = status

    def diagnostic(self) -> dict[str, str]:
        return {"code": self.code, "message": str(self), "status": self.status}


def limit_exceeded() -> AnalysisError:
    return AnalysisError("AST_LIMIT_EXCEEDED", "文件超过静态分析资源上限。", "skipped")


@dataclass(frozen=True, slots=True)
class Limits:
    max_file_bytes: int = 1_048_576
    max_nodes: int = 100_000
    max_depth: int = 200
    max_records: int = 2500


DEFAULT_LIMITS = Limits()


@dataclass(slots=True)
class CodeSymbol:
    symbol_key: str
    local_key: str
    name: str
    qualified_name: str
    symbol_type: str
    file_path: str
    module_name: str
    parent_symbol_key: str | None
    start_line: int
    end_line: int
    start_column: int
    end_column: int
    structure_hash: str
    body_hash: str | None
    signature: dict[str, Any] | None = None
    signature_hash: str | None = None
    decorators: list[str] = field(default_factory=list)
    decorators_hash: str | None = None
    bases: list[str] = field(default_factory=list)
    docstring: str | None = None
    is_async: bool = False
    method_kind: str | None = None
    imports: list[dict[str, Any]] = field(default_factory=list)
    calls: list[dict[str, Any]] = field(default_factory=list)
    children: list[dict[str, str]] = field(default_factory=list)
    duplicate: bool = False
    statement_spans: list[tuple[int, int]] = field(default_factory=list)


class Analyzer(Protocol):
    def supports(self, path: str) -> bool: ...

    def analyze(
        self, source: str, path: str, limits: Limits = DEFAULT_LIMITS
    ) -> list[CodeSymbol]: ...
