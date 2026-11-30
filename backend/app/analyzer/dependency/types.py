from dataclasses import dataclass, field
from hashlib import sha256
from typing import Literal

VERSION = "python-dependency-v1"
Relation = Literal["IMPORT", "CALL", "INHERIT"]
State = Literal["resolved", "candidate", "unresolved", "external"]
Kind = Literal["module", "class", "function", "method"]


def identity(prefix: str, value: str) -> str:
    return f"{prefix}-{sha256(value.encode()).hexdigest()}"


@dataclass(frozen=True, slots=True)
class DependencyNode:
    node_key: str
    node_type: Kind
    name: str
    qualified_name: str
    file_path: str | None
    module_name: str | None
    symbol_key: str | None
    commit_sha: str
    metadata: dict = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class DependencyEdge:
    source_node_key: str
    target_node_key: str | None
    edge_type: Relation
    resolution_status: State
    confidence_level: str
    source_file: str
    line_number: int
    evidence: dict
    metadata: dict = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class Match:
    keys: tuple[str, ...] = ()
    category: str = "unknown"
    conditional: bool = False

    @property
    def status(self) -> State:
        if self.keys:
            return "candidate" if self.conditional or len(self.keys) > 1 else "resolved"
        return (
            "external" if self.category in {"stdlib", "third_party"} else "unresolved"
        )
