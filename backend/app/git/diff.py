from collections import Counter
from dataclasses import dataclass, field
from typing import Literal

from app.git.commits import SHA, CommitInfo, get_commit
from app.git.diff_parser import HUNK_PREVIEW_LINES, DiffHunk, preview_hunks
from app.git.reader import GitReader, GitReadError, execution_failed

CHANGE_TYPES = {
    "A": "added",
    "M": "modified",
    "D": "deleted",
    "R": "renamed",
    "C": "copied",
    "T": "type_changed",
}
DIFF_FLAGS = (
    "--no-ext-diff",
    "--no-textconv",
    "--no-color",
    "--no-relative",
    "--no-indent-heuristic",
    "--diff-algorithm=myers",
    "--src-prefix=a/",
    "--dst-prefix=b/",
    "--submodule=short",
    "--ignore-submodules=none",
    "--find-renames=50%",
    "--find-copies=50%",
    "--find-copies-harder",
    "-l200",
)
METADATA_LIMIT = 2_097_152


@dataclass(frozen=True, slots=True)
class DiffLimits:
    max_files: int = 1000
    file_bytes: int = 524_288
    total_bytes: int = 10_485_760


@dataclass(frozen=True, slots=True)
class ComparisonPlan:
    target: CommitInfo
    base: CommitInfo | None
    base_kind: Literal["commit", "empty_tree"]
    compare_mode: Literal["parent", "custom"]
    selected_parent_index: int | None


@dataclass(slots=True)
class ChangedFile:
    old_path: str | None
    new_path: str | None
    change_type: str
    old_blob_sha: str | None
    new_blob_sha: str | None
    old_mode: str | None
    new_mode: str | None
    similarity: int | None
    additions: int | None = None
    deletions: int | None = None
    is_binary: bool = False
    patch_text: str | None = None
    patch_available: bool = False
    truncated: bool = False
    warnings: list[str] = field(default_factory=list)

    @property
    def hunks(self) -> list[DiffHunk]:
        return preview_hunks(self.patch_text or "")[0]


@dataclass(frozen=True, slots=True)
class ChangeStatistics:
    total_files: int
    added_files: int
    modified_files: int
    deleted_files: int
    renamed_files: int
    copied_files: int
    type_changed_files: int
    unknown_files: int
    binary_files: int
    total_additions: int
    total_deletions: int
    unknown_line_count_files: int
    truncated_files: int
    total_changed_files: int | None
    unprocessed_files: int | None


@dataclass(frozen=True, slots=True)
class ComparisonResult:
    files: tuple[ChangedFile, ...]
    statistics: ChangeStatistics
    warnings: tuple[str, ...]
    partial: bool


def plan_comparison(
    reader: GitReader,
    target_ref: str,
    *,
    base_ref: str | None = None,
    parent_index: int = 0,
) -> ComparisonPlan:
    target = get_commit(reader, target_ref)
    if base_ref is not None:
        base = target if base_ref == target.sha else get_commit(reader, base_ref)
        return ComparisonPlan(target, base, "commit", "custom", None)
    if parent_index < 0 or parent_index >= max(1, len(target.parent_shas)):
        raise GitReadError("INVALID_PARENT_INDEX", "所选父提交不存在。", 400)
    if not target.parent_shas:
        return ComparisonPlan(target, None, "empty_tree", "parent", None)
    base = get_commit(reader, target.parent_shas[parent_index])
    return ComparisonPlan(target, base, "commit", "parent", parent_index)


def _raw_records(data: bytes) -> list[tuple[ChangedFile, bytes, bytes]]:
    parts = data.split(b"\0")[:-1]
    records = []
    index = 0
    while index + 1 < len(parts):
        metadata = parts[index].decode("ascii").lstrip(":").split()
        old_mode, new_mode, old_sha, new_sha, status = metadata
        code = status[0]
        renamed = code in "RC"
        if renamed and index + 2 >= len(parts):
            break
        entry = parts[index + 1]
        old = b"" if code == "A" else entry
        new = b"" if code == "D" else parts[index + 2] if renamed else entry
        similarity = int(status[1:]) if renamed and status[1:].isdigit() else None
        records.append(
            (
                ChangedFile(
                    old.decode("utf-8", errors="replace") or None,
                    new.decode("utf-8", errors="replace") or None,
                    CHANGE_TYPES.get(code, "unknown"),
                    old_sha if old_sha.strip("0") else None,
                    new_sha if new_sha.strip("0") else None,
                    old_mode if old_mode != "000000" else None,
                    new_mode if new_mode != "000000" else None,
                    similarity,
                ),
                old,
                new,
            )
        )
        index += 3 if renamed else 2
    return records


def _numstat(
    data: bytes,
) -> dict[tuple[bytes, bytes], tuple[int | None, int | None, bool]]:
    parts = data.split(b"\0")[:-1]
    stats = {}
    index = 0
    while index < len(parts):
        added, removed, path = parts[index].split(b"\t", 2)
        index += 1
        if path:
            key = (path, path)
        else:
            if index + 1 >= len(parts):
                break
            key = (parts[index], parts[index + 1])
            index += 2
        stats[key] = (
            (None, None, True) if added == b"-" else (int(added), int(removed), False)
        )
    return stats


def summarize(files: list[ChangedFile], total: int | None) -> ChangeStatistics:
    types = Counter(file.change_type for file in files)
    return ChangeStatistics(
        total_files=len(files),
        added_files=types["added"],
        modified_files=types["modified"],
        deleted_files=types["deleted"],
        renamed_files=types["renamed"],
        copied_files=types["copied"],
        type_changed_files=types["type_changed"],
        unknown_files=types["unknown"],
        binary_files=sum(file.is_binary for file in files),
        total_additions=sum(file.additions or 0 for file in files),
        total_deletions=sum(file.deletions or 0 for file in files),
        unknown_line_count_files=sum(file.additions is None for file in files),
        truncated_files=sum(file.truncated for file in files),
        total_changed_files=total,
        unprocessed_files=None if total is None else total - len(files),
    )


def _patch(
    reader: GitReader,
    file: ChangedFile,
    versions: tuple[str, str],
    old: bytes,
    new: bytes,
    limit: int,
) -> int:
    if file.is_binary or (file.old_blob_sha and file.old_blob_sha == file.new_blob_sha):
        return 0
    args = ["diff", *DIFF_FLAGS, "--unified=3", "--patch"]
    try:
        paths = tuple(
            dict.fromkeys(path.decode("utf-8") for path in (old, new) if path)
        )
    except UnicodeDecodeError:
        file.truncated = True
        file.warnings.append("路径不能按 UTF-8 读取，跳过文本 Patch。")
        return 0
    if limit <= 0:
        file.truncated = True
        file.warnings.append("比较的 Patch 总配额已用完。")
        return 0
    # For edited copies, selecting paths can cherry-pick a different rename pairing.
    # Blob-to-blob comparison fixes the two byte sources selected by raw diff.
    if (
        file.change_type in {"copied", "renamed"}
        and file.old_blob_sha
        and file.new_blob_sha
    ):
        if "160000" not in (file.old_mode, file.new_mode):
            versions_for_patch = (file.old_blob_sha, file.new_blob_sha, "--")
        else:
            versions_for_patch = (*versions, "--", *paths)
    else:
        versions_for_patch = (*versions, "--", *paths)
    result = reader.run(
        *args, *versions_for_patch, limit=limit, attr_source=versions[1]
    )
    raw = result.data
    if result.truncated:
        file.truncated = True
        file.warnings.append("Patch 超过大小限制，已保留完整行前缀。")
        raw = raw[: raw.rfind(b"\n") + 1]
    file.patch_text = raw.decode("utf-8", errors="replace") or None
    file.patch_available = bool(file.patch_text)
    if (
        file.patch_available
        and not file.truncated
        and file.additions is not None
        and raw.count(b"\n") <= HUNK_PREVIEW_LINES
    ):
        counts = Counter(line.type for hunk in file.hunks for line in hunk.lines)
        if counts["addition"] != file.additions or counts["deletion"] != file.deletions:
            file.warnings.append(
                "Patch 行数与 Git numstat 不一致，统计以 numstat 为准。"
            )
    return len(result.data)


def compare_commits(
    reader: GitReader, plan: ComparisonPlan, limits: DiffLimits = DiffLimits()
) -> ComparisonResult:
    target = plan.target.sha
    if plan.base and plan.base.sha == target:
        return ComparisonResult((), summarize([], 0), (), False)
    if plan.base:
        base = plan.base.sha
    else:
        result = reader.run("hash-object", "-t", "tree", "--stdin", limit=128)
        base = result.data.decode("ascii").strip()
        if not SHA.fullmatch(base):
            raise execution_failed()
    versions = (base, target)
    raw = reader.run(
        "diff",
        *DIFF_FLAGS,
        "--raw",
        "--no-abbrev",
        "-z",
        *versions,
        "--",
        limit=METADATA_LIMIT,
        attr_source=target,
    )
    num = reader.run(
        "diff",
        *DIFF_FLAGS,
        "--numstat",
        "-z",
        *versions,
        "--",
        limit=METADATA_LIMIT,
        attr_source=target,
    )
    records = _raw_records(raw.data)
    stats = _numstat(num.data)
    total = None if raw.truncated else len(records)
    warnings = []
    if raw.truncated or len(records) > limits.max_files:
        warnings.append("文件列表达到读取上限，统计仅覆盖已处理文件。")
    if num.truncated:
        warnings.append("Git 行数统计达到读取上限，部分文件行数未知。")
    files = []
    remaining = limits.total_bytes
    patch_timeout = False
    for file, old, new in records[: limits.max_files]:
        key = (old or new, new or old)
        if key in stats:
            file.additions, file.deletions, file.is_binary = stats[key]
            try:
                if not patch_timeout:
                    remaining -= _patch(
                        reader,
                        file,
                        versions,
                        old,
                        new,
                        min(limits.file_bytes, remaining),
                    )
            except GitReadError as error:
                if error.code != "GIT_OPERATION_TIMEOUT":
                    raise
                patch_timeout = True
            if (
                patch_timeout
                and not file.is_binary
                and file.old_blob_sha != file.new_blob_sha
            ):
                file.truncated = True
                file.warnings.append("Patch 读取达到比较时限，Git 行数统计已保留。")
        else:
            file.truncated = True
            file.warnings.append("未获取到可匹配的 Git 行数统计，跳过 Patch。")
        files.append(file)
    partial = bool(warnings) or any(file.truncated or file.warnings for file in files)
    if any(file.truncated for file in files):
        warnings.append("部分文件的 Patch 有截断或无法读取，请查看文件警告。")
    return ComparisonResult(
        tuple(files), summarize(files, total), tuple(warnings), partial
    )


def compare_with_parent(
    reader: GitReader,
    target_ref: str,
    parent_index: int = 0,
    limits: DiffLimits = DiffLimits(),
) -> ComparisonResult:
    return compare_commits(
        reader, plan_comparison(reader, target_ref, parent_index=parent_index), limits
    )
