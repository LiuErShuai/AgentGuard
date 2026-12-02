import ast
import re
from collections import Counter
from dataclasses import dataclass
from difflib import unified_diff
from pathlib import PurePosixPath

from app.core.exceptions import AppError
from app.knowledge.loaders import safe_path

PATH = re.compile(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*")
HUNK = re.compile(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@(?: .*)?")
PROTECTED = {
    "con",
    "prn",
    "aux",
    "nul",
    *{f"com{i}" for i in range(10)},
    *{f"lpt{i}" for i in range(10)},
}
CAPABILITIES = {
    "subprocess",
    "ctypes",
    "socket",
    "urllib",
    "requests",
    "pickle",
    "marshal",
    "builtins",
}
CALLS = {
    "eval",
    "exec",
    "compile",
    "__import__",
    "system",
    "popen",
    "Popen",
    "loads",
    "rmtree",
}


def invalid(message="补丁格式不正确或与原始快照不匹配。"):
    return AppError("REMEDIATION_PATCH_INVALID", message, 422)


def relative(path):
    return bool(PATH.fullmatch(path)) and all(
        segment not in {".", ".."}
        and not segment.endswith(".")
        and segment.split(".")[0].casefold() not in PROTECTED
        and segment.casefold() != ".git"
        for segment in path.split("/")
    )


def eligible(path):
    return relative(path) and safe_path(path) and PurePosixPath(path).suffix == ".py"


@dataclass
class Delta:
    path: str
    result: str
    additions: int
    deletions: int


def risky_nodes(tree):
    items = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names = [item.name for item in node.names]
        elif isinstance(node, ast.ImportFrom):
            names = [node.module or ""]
        else:
            names = []
        if isinstance(node, ast.Call):
            func = node.func
            name = getattr(func, "id", getattr(func, "attr", ""))
            if name in CALLS:
                items.append(ast.dump(node))
        if {name.split(".")[0] for name in names} & CAPABILITIES:
            items.append(ast.dump(node))
    return Counter(items)


def inspect_python(original, replacement):
    try:
        before, after = ast.parse(original), ast.parse(replacement)
    except (SyntaxError, ValueError, RecursionError) as error:
        raise invalid("修改前后的 Python 必须能够完成静态解析。") from error
    if risky_nodes(after) - risky_nodes(before):
        raise invalid("补丁引入了需要独立人工处理的执行、反序列化或网络能力。")


def parse(diff, sources, max_files, max_lines):
    if not diff.endswith("\n") or "\r" in diff or "\x00" in diff:
        raise invalid()
    parts = re.split(r"(?m)(?=^diff --git )", diff)
    if parts[0] or not 1 <= len(parts) - 1 <= max_files:
        raise invalid()
    results = {}
    for segment in parts[1:]:
        rows = segment.split("\n")[:-1]
        match = re.fullmatch(r"diff --git a/([^ ]+) b/([^ ]+)", rows[0])
        if not match:
            raise invalid()
        path, dest = match.groups()
        if path != dest or path not in sources or path in results or not eligible(path):
            raise invalid("补丁路径超出允许的历史文件范围。")
        offset = (
            2
            if len(rows) > 1
            and re.fullmatch(r"index [a-f0-9]+\.\.[a-f0-9]+ 100644", rows[1])
            else 1
        )
        if rows[offset : offset + 2] != ["--- a/" + path, "+++ b/" + path]:
            raise invalid()
        original = sources[path].split("\n")[:-1]
        cursor, add, remove = 0, 0, 0
        output = []
        index = offset + 2
        while index < len(rows):
            header = HUNK.fullmatch(rows[index])
            if not header:
                raise invalid()
            old, length, new, other = header.groups()
            expected_old, expected_new = int(length or "1"), int(other or "1")
            start = int(old) - bool(expected_old)
            target = int(new) - bool(expected_new)
            if not cursor <= start <= len(original):
                raise invalid()
            output.extend(original[cursor:start])
            if target != len(output):
                raise invalid()
            cursor = start
            index += 1
            old_count, new_count = 0, 0
            while index < len(rows) and not rows[index].startswith("@@ "):
                mark, line = rows[index][:1], rows[index][1:]
                if mark not in {" ", "+", "-"}:
                    raise invalid()
                if mark != "+":
                    if cursor >= len(original) or original[cursor] != line:
                        raise invalid()
                    cursor += 1
                    old_count += 1
                if mark != "-":
                    output.append(line)
                    new_count += 1
                add += mark == "+"
                remove += mark == "-"
                index += 1
            if (expected_old, expected_new) != (old_count, new_count):
                raise invalid()
        if not add + remove:
            raise invalid()
        output.extend(original[cursor:])
        replacement = "\n".join(output) + ("\n" if output else "")
        inspect_python(sources[path], replacement)
        results[path] = Delta(path, replacement, add, remove)
    if sum(item.additions + item.deletions for item in results.values()) > max_lines:
        raise invalid("补丁超出行数限制。")
    return results


def from_edits(edits, sources):
    grouped = {}
    for edit in edits:
        if edit.file not in sources:
            raise invalid("AI 修改文件超出许可范围。")
        grouped.setdefault(edit.file, []).append(edit)
    result = []
    for path, items in sorted(grouped.items()):
        original = sources[path]
        lines = original.splitlines(keepends=True)
        boundary = len(lines)
        for item in sorted(items, key=lambda value: value.start_line, reverse=True):
            if not 1 <= item.start_line <= item.end_line <= boundary:
                raise invalid("AI 修改行号超出原文件范围或与其他编辑重叠。")
            if "\r" in item.replacement or "\x00" in item.replacement:
                raise invalid()
            change = item.replacement
            if change and not change.endswith("\n"):
                change += "\n"
            lines[item.start_line - 1 : item.end_line] = change.splitlines(
                keepends=True
            )
            boundary = item.start_line - 1
        if original != "".join(lines):
            result.append("diff --git a/" + path + " b/" + path + "\n")
            result.extend(
                unified_diff(
                    original.splitlines(keepends=True),
                    lines,
                    "a/" + path,
                    "b/" + path,
                )
            )
    if not result:
        raise invalid("模型没有提供可应用的源码变化。")
    return "".join(result)
