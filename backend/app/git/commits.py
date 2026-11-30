import re
from dataclasses import dataclass, replace
from datetime import UTC, datetime

from app.git.reader import GitReader, GitReadError, execution_failed

SHA = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")
FORMAT = "%H%x00%P%x00%an%x00%ae%x00%aI%x00%cn%x00%cI%x00%B"
LOG_FLAGS = (
    "--no-show-signature",
    "--no-notes",
    "--no-decorate",
    "--no-use-mailmap",
    "--encoding=UTF-8",
    "-z",
    f"--format={FORMAT}",
)


@dataclass(frozen=True, slots=True)
class CommitInfo:
    sha: str
    short_sha: str
    message: str
    summary: str
    author_name: str
    author_email: str
    authored_at: datetime
    committer_name: str
    committed_at: datetime
    parent_shas: tuple[str, ...]
    is_merge: bool
    is_root: bool


@dataclass(frozen=True, slots=True)
class CommitPage:
    items: tuple[CommitInfo, ...]
    page: int
    page_size: int
    resolved_ref_sha: str | None
    has_more: bool = False
    total: int | None = None
    warnings: tuple[str, ...] = ()


def _reference(value: str) -> str:
    forbidden = " ~^:?*[\\{}"
    if (
        not 1 <= len(value) <= 255
        or value.startswith(("-", "/", "."))
        or ".." in value
        or "//" in value
        or any(
            char in forbidden or ord(char) < 32 or ord(char) == 127 for char in value
        )
    ):
        raise GitReadError(
            "INVALID_COMMIT_REFERENCE", "请选择分支、引用或提交 SHA。", 400
        )
    return value


def resolve_commit(
    reader: GitReader, value: str = "HEAD", *, allow_empty: bool = False
) -> str | None:
    reference = _reference(value)
    output = reader.run(
        "rev-parse",
        "--verify",
        "--quiet",
        "--end-of-options",
        f"{reference}^{{commit}}",
        check=False,
        limit=8192,
    )
    sha = output.data.decode("ascii", errors="replace").strip()
    if output.status == 0 and SHA.fullmatch(sha):
        return sha
    if allow_empty and reference == "HEAD" and output.status == 1:
        branch = reader.run("symbolic-ref", "-q", "HEAD", check=False, limit=8192)
        if branch.status == 0:
            ref = branch.data.decode("utf-8", errors="replace").strip()
            if (
                reader.run("show-ref", "--exists", ref, check=False, limit=8192).status
                == 2
            ):
                return None
    if output.status == 1:
        raise GitReadError("COMMIT_NOT_FOUND", "找不到指定的提交。", 404)
    raise execution_failed()


def _parse_log(data: bytes) -> tuple[CommitInfo, ...]:
    fields = data.split(b"\0")[:-1]
    commits = []
    for offset in range(0, len(fields) - 7, 8):
        sha, parents, name, email, authored, committer, committed, message = (
            field.decode("utf-8", errors="replace")
            for field in fields[offset : offset + 8]
        )
        parent_shas = tuple(parents.split())
        if not SHA.fullmatch(sha) or any(
            not SHA.fullmatch(parent) for parent in parent_shas
        ):
            raise execution_failed()
        try:
            authored_at = datetime.fromisoformat(authored).astimezone(UTC)
            committed_at = datetime.fromisoformat(committed).astimezone(UTC)
        except ValueError as error:
            raise execution_failed() from error
        commits.append(
            CommitInfo(
                sha,
                sha[:12],
                message,
                message.partition("\n")[0].rstrip("\r"),
                name,
                email,
                authored_at,
                committer,
                committed_at,
                parent_shas,
                len(parent_shas) > 1,
                not parent_shas,
            )
        )
    return tuple(commits)


def get_commit(reader: GitReader, reference: str) -> CommitInfo:
    sha = resolve_commit(reader, reference)
    assert sha is not None
    result = reader.run("log", "-1", *LOG_FLAGS, sha, "--", limit=1_048_576)
    commits = _parse_log(result.data)
    if result.truncated:
        raise GitReadError("GIT_OUTPUT_LIMIT", "提交元数据超过读取上限。", 422)
    if not commits or commits[0].sha != sha:
        raise execution_failed()
    return _restore_shallow_parent(reader, commits[0])


def _restore_shallow_parent(reader: GitReader, commit: CommitInfo) -> CommitInfo:
    if not commit.is_root or not reader.is_shallow():
        return commit
    raw = reader.run("cat-file", "commit", commit.sha, limit=1_048_576)
    header = raw.data.partition(b"\n\n")[0]
    parents = tuple(
        line[7:].decode("ascii")
        for line in header.split(b"\n")
        if line.startswith(b"parent ")
    )
    if any(not SHA.fullmatch(sha) for sha in parents):
        raise execution_failed()
    return replace(
        commit, parent_shas=parents, is_root=not parents, is_merge=len(parents) > 1
    )


def get_commit_parents(reader: GitReader, reference: str) -> tuple[str, ...]:
    return get_commit(reader, reference).parent_shas


def get_head_commit(reader: GitReader) -> CommitInfo | None:
    sha = resolve_commit(reader, allow_empty=True)
    return get_commit(reader, sha) if sha else None


def list_commits(
    reader: GitReader,
    *,
    ref: str = "HEAD",
    page: int = 1,
    page_size: int = 20,
    keyword: str = "",
    author: str = "",
    since: datetime | None = None,
    until: datetime | None = None,
    sha: str | None = None,
) -> CommitPage:
    offset = (page - 1) * page_size
    if page < 1 or not 1 <= page_size <= 100 or offset > 50_000:
        raise GitReadError(
            "INVALID_HISTORY_PAGE", "历史查询超出分页范围，请缩小筛选条件。", 400
        )
    if "\x00" in keyword or "\x00" in author or len(keyword) > 200 or len(author) > 200:
        raise GitReadError("INVALID_HISTORY_FILTER", "提交筛选值无效。", 400)
    resolved = resolve_commit(reader, ref, allow_empty=True)
    if not resolved:
        return CommitPage((), page, page_size, None, total=0)
    filters = ["--fixed-strings", "--regexp-ignore-case"]
    if keyword:
        filters.append(f"--grep={keyword}")
    if author:
        filters.append(f"--author={author}")
    if since is not None:
        filters.append(f"--since-as-filter={since.isoformat()}")
    if until is not None:
        filters.append(f"--until={until.isoformat()}")
    scope = resolved
    if sha:
        if not re.fullmatch(r"[0-9a-fA-F]{4,64}", sha):
            raise GitReadError(
                "INVALID_COMMIT_REFERENCE", "SHA 需为十六进制提交标识。", 400
            )
        try:
            found = resolve_commit(reader, sha)
        except GitReadError as error:
            if error.code != "COMMIT_NOT_FOUND":
                raise
            return CommitPage((), page, page_size, resolved, total=0)
        assert found
        reachable = reader.run(
            "merge-base", "--is-ancestor", found, resolved, check=False, limit=8192
        )
        if reachable.status == 1:
            return CommitPage((), page, page_size, resolved, total=0)
        if reachable.status:
            raise execution_failed()
        scope = found
        if page != 1:
            return CommitPage((), page, page_size, resolved)
        filters.extend(("--no-walk",))
    result = reader.run(
        "log",
        *LOG_FLAGS,
        "--topo-order",
        *filters,
        f"--skip={offset}",
        f"--max-count={1 if sha else page_size + 1}",
        scope,
        "--",
        limit=4_194_304,
    )
    items = _parse_log(result.data)
    warnings = []
    if result.truncated:
        warnings.append("提交元数据超出输出上限，列表不完整。")
    if reader.is_shallow():
        warnings.append("历史仅覆盖本机浅克隆已有的提交。")
    return CommitPage(
        tuple(_restore_shallow_parent(reader, item) for item in items[:page_size]),
        page,
        page_size,
        resolved,
        not result.truncated and len(items) > page_size,
        warnings=tuple(warnings),
    )
