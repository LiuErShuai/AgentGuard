from dataclasses import dataclass

from app.git.commits import resolve_commit
from app.git.reader import GitReader


@dataclass(frozen=True, slots=True)
class BranchInfo:
    name: str
    full_ref: str
    head_sha: str
    is_current: bool
    is_remote: bool


@dataclass(frozen=True, slots=True)
class BranchList:
    items: tuple[BranchInfo, ...]
    current_branch: str | None
    head_sha: str | None
    detached: bool
    empty: bool
    warnings: tuple[str, ...]


def list_branches(reader: GitReader) -> BranchList:
    current = reader.run("symbolic-ref", "-q", "HEAD", check=False, limit=8192)
    ref = (
        current.data.decode("utf-8", errors="replace").strip()
        if current.status == 0
        else None
    )
    head = resolve_commit(reader, allow_empty=True)
    result = reader.run(
        "for-each-ref",
        "--sort=refname",
        "--count=1001",
        "--format=%(refname)%00%(objectname)%00%(symref)",
        "refs/heads",
        "refs/remotes",
        limit=1_048_576,
    )
    lines = result.data.split(b"\n")[:-1]
    branches = []
    for line in lines[:1000]:
        full, sha, symbolic = (
            line.decode("utf-8", errors="replace").rstrip("\r").split("\0")
        )
        if symbolic:
            continue
        remote = full.startswith("refs/remotes/")
        name = full.removeprefix("refs/remotes/" if remote else "refs/heads/")
        branches.append(BranchInfo(name, full, sha, full == ref, remote))
    return BranchList(
        tuple(branches),
        ref.removeprefix("refs/heads/") if ref else None,
        head,
        not ref and bool(head),
        head is None,
        ("分支列表超过读取上限。",) if result.truncated or len(lines) > 1000 else (),
    )
