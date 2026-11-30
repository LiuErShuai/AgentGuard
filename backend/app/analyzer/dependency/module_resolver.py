from collections import defaultdict
from pathlib import PurePosixPath
from sys import stdlib_module_names

from app.analyzer.dependency.types import Match, identity


class ModuleIndex:
    def __init__(self, paths: list[str], roots: list[str], third_party: list[str]):
        self.paths: dict[str, str | None] = {}
        self.packages: set[str] = set()
        self.by_name: dict[str, list[str]] = defaultdict(list)
        self.namespaces: dict[str, str] = {}
        self.third_party = set(third_party)
        parents: set[str] = set()
        ordered_roots = sorted(
            (PurePosixPath(root).parts for root in roots), key=len, reverse=True
        )
        for path in sorted(paths):
            parts = PurePosixPath(path).with_suffix("").parts
            root = next(
                (root for root in ordered_roots if parts[: len(root)] == root), None
            )
            package = parts[-1] == "__init__"
            local = parts[len(root) :] if root is not None else ()
            names = local[:-1] if package else local
            name = (
                ".".join(names)
                if names and all(part.isidentifier() for part in names)
                else None
            )
            self.paths[path] = name
            if name:
                self.by_name[name].append(identity("m", path))
                if package:
                    self.packages.add(path)
                parents.update(
                    ".".join(names[:index]) for index in range(1, len(names))
                )
        self.namespaces = {
            name: identity("n", name) for name in sorted(parents - self.by_name.keys())
        }

    def absolute(self, path: str, module: str | None, level: int) -> str | None:
        if not level:
            return module
        name = self.paths.get(path)
        if not name:
            return None
        package = name.split(".") if path in self.packages else name.split(".")[:-1]
        if level > len(package):
            return None
        parts = package[: len(package) - level + 1]
        if module:
            parts.extend(module.split("."))
        return ".".join(parts)

    def find(self, name: str | None, *, relative: bool = False) -> Match:
        if not name:
            return Match()
        if name in self.by_name:
            return Match(tuple(self.by_name[name]), "internal")
        if name in self.namespaces:
            return Match((self.namespaces[name],), "namespace")
        top = name.split(".")[0]
        if relative or top in self.by_name or top in self.namespaces:
            return Match()
        if top in stdlib_module_names:
            return Match(category="stdlib")
        if top in self.third_party:
            return Match(category="third_party")
        return Match()
