import os
import shutil
import subprocess
from pathlib import Path, PurePosixPath
from uuid import UUID

from app.core.exceptions import AppError
from app.git.reader import GitReader
from app.remediation.patches import relative


def unavailable(message):
    return AppError("REMEDIATION_WORKSPACE_BLOCKED", message, 409)


def isolated_env():
    names = {"PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "PATHEXT"}
    return {k: v for k, v in os.environ.items() if k.upper() in names}


def git(cwd, *args, stdin=None):
    executable = shutil.which("git")
    if not executable:
        raise unavailable("Git 不可用。")
    env = {
        **isolated_env(),
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_NO_REPLACE_OBJECTS": "1",
    }
    try:
        completed = subprocess.run(
            [executable, "-c", f"core.hooksPath={os.devnull}", *args],
            cwd=cwd,
            env=env,
            input=stdin,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            shell=False,
            timeout=35,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise unavailable("隔离 Git 命令无法完成。") from error
    if completed.returncode:
        raise unavailable("隔离 Git 命令检查失败。")


def workspace_root(root, repository, ident):
    root = root.resolve()
    source = Path(repository).resolve()
    if root.is_relative_to(source) or source.is_relative_to(root):
        raise unavailable("工作区与原始仓库必须位于彼此独立的目录。")
    try:
        target = root / str(UUID(str(ident)))
    except ValueError as error:
        raise unavailable("工作区标识无效。") from error
    if target.exists() or target.resolve() != target:
        raise unavailable("工作区已存在，需使用新的执行版本。")
    return target


def materialize(root, repository, sha, ident):
    reader = GitReader(repository, timeout=50)
    target = workspace_root(root, repository, ident)
    tree = reader.run("ls-tree", "-r", "-l", "-z", "--full-tree", sha, limit=350_000)
    if tree.truncated:
        raise unavailable("历史文件清单超过隔离配额。")
    files = []
    seen, size = set(), 0
    for entry in tree.data.split(b"\x00")[:-1]:
        header, _, encoded = entry.partition(b"\t")
        mode, kind, blob, count = header.split()
        try:
            path = encoded.decode("utf-8")
        except UnicodeError as error:
            raise unavailable("工作区文件名不支持。") from error
        if any(
            part.casefold().startswith(".env") for part in PurePosixPath(path).parts
        ):
            raise unavailable("历史快照包含受保护的环境文件。")
        if (
            not relative(path)
            or path.casefold() in seen
            or mode not in {b"100644", b"100755"}
            or kind != b"blob"
        ):
            raise unavailable("历史快照含非普通文件、链接或不安全路径。")
        seen.add(path.casefold())
        count = int(count)
        size += count
        if len(seen) > 700 or size > 12_000_000:
            raise unavailable("历史快照超过隔离文件或容量限制。")
        files.append((path, blob.decode("ascii"), count))
    objects = reader.run(
        "rev-parse", "--path-format=absolute", "--git-path", "objects", limit=8192
    )
    obj_path = Path(objects.data.decode("utf-8").strip()).resolve(strict=True)
    if not obj_path.is_dir():
        raise unavailable("无法确认历史 Git 对象目录。")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.mkdir()
    bare = target / "objects.git"
    path = target / "checkout"
    try:
        object_format = reader.run(
            "rev-parse", "--show-object-format", limit=32
        ).data.strip()
        if object_format not in {b"sha1", b"sha256"}:
            raise unavailable("Git 对象格式不受支持。")
        git(
            target,
            "init",
            "--bare",
            "--template=",
            "--object-format=" + object_format.decode(),
            str(bare),
        )
        (bare / "objects" / "info" / "alternates").write_bytes(
            (obj_path.as_posix() + "\n").encode("utf-8")
        )
        git(
            target,
            "--git-dir",
            str(bare),
            "worktree",
            "add",
            "--detach",
            "--no-checkout",
            str(path),
            sha,
        )
        for name, blob, size in files:
            output = reader.run("cat-file", "blob", blob, limit=max(size, 1))
            if output.truncated or len(output.data) != size:
                raise unavailable("历史文件读取不完整。")
            artifact = path.joinpath(*name.split("/"))
            artifact.parent.mkdir(parents=True, exist_ok=True)
            artifact.write_bytes(output.data)
    except Exception:
        shutil.rmtree(target)
        raise
    return path


def apply(workspace, diff, before, changes):
    payload = diff.encode("utf-8")
    for name in changes:
        file = workspace / name
        if file.is_symlink() or file.read_bytes() != before[name].encode("utf-8"):
            raise unavailable("工作区文件与授权快照不同。")
    try:
        git(workspace, "apply", "--check", "--whitespace=nowarn", "-", stdin=payload)
        git(workspace, "apply", "--whitespace=nowarn", "-", stdin=payload)
        for name, change in changes.items():
            if (workspace / name).read_bytes() != change.result.encode("utf-8"):
                raise unavailable("应用结果与校验后的补丁不同。")
    except Exception:
        for name in changes:
            (workspace / name).write_bytes(before[name].encode("utf-8"))
        raise
