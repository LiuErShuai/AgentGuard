import os
import re
import shutil
from dataclasses import dataclass
from pathlib import Path
from stat import S_ISDIR
from subprocess import TimeoutExpired

from app.git.types import ProjectStatus

GIT_ENV = {
    "GIT_OPTIONAL_LOCKS": "0",
    "GIT_TERMINAL_PROMPT": "0",
    "GIT_NO_LAZY_FETCH": "1",
    "GIT_ALLOW_PROTOCOL": "",
}
REPOSITORY_OVERRIDES = (
    "GIT_DIR",
    "GIT_WORK_TREE",
    "GIT_COMMON_DIR",
    "GIT_NAMESPACE",
    "GIT_OBJECT_DIRECTORY",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_INDEX_FILE",
)


@dataclass(frozen=True, slots=True)
class RepositoryInfo:
    repository_path: str
    status: ProjectStatus
    current_branch: str | None = None
    head_commit: str | None = None
    code: str | None = None
    message: str | None = None

    @property
    def valid(self) -> bool:
        return self.status in {ProjectStatus.ACTIVE, ProjectStatus.EMPTY}

    @property
    def has_commits(self) -> bool:
        return self.head_commit is not None


def normalize_repository_path(path: str) -> str:
    return os.path.normcase(os.path.normpath(path))


def read_git(executable: str, path: Path, *args: str) -> tuple[int, str, str]:
    from git import Git
    from git.exc import GitCommandNotFound

    try:
        command = Git().execute(
            [executable, "--no-replace-objects", "-C", str(path), *args],
            as_process=True,
            env=GIT_ENV,
            shell=False,
        )
    except GitCommandNotFound as error:
        raise FileNotFoundError from error
    process = command.proc
    try:
        stdout, stderr = process.communicate(timeout=5)
    except TimeoutExpired:
        process.kill()
        process.communicate()
        raise
    return (
        process.returncode,
        stdout.decode("utf-8", errors="replace").rstrip("\r\n"),
        stderr.decode("utf-8", errors="replace"),
    )


def inspect_repository(path: str) -> RepositoryInfo:
    def failure(status: ProjectStatus, code: str, message: str) -> RepositoryInfo:
        return RepositoryInfo(path, status, code=code, message=message)

    def access_denied() -> RepositoryInfo:
        return failure(
            ProjectStatus.UNAVAILABLE, "REPOSITORY_ACCESS_DENIED", "无法访问本地仓库。"
        )

    def unavailable() -> RepositoryInfo:
        return failure(
            ProjectStatus.UNAVAILABLE,
            "REPOSITORY_UNAVAILABLE",
            "暂时无法读取 Git 仓库。",
        )

    def invalid() -> RepositoryInfo:
        return failure(
            ProjectStatus.INVALID,
            "INVALID_GIT_REPOSITORY",
            "该目录不属于有效的 Git 工作区。",
        )

    def unsupported() -> RepositoryInfo:
        return failure(
            ProjectStatus.INVALID,
            "UNSUPPORTED_REPOSITORY",
            "仅支持具有工作区的本地 Git 仓库。",
        )

    def git_failure(stderr: str) -> RepositoryInfo:
        message = stderr.lower()
        if "dubious ownership" in message or "permission denied" in message:
            return access_denied()
        if "not a git repository" in message or "must be run in a work tree" in message:
            return invalid()
        return unavailable()

    directory = Path(path)
    if not directory.is_absolute() or path.startswith(("\\\\", "//")):
        return unsupported()
    try:
        directory = directory.resolve(strict=True)
        if directory.as_posix().startswith("//"):
            return unsupported()
        if not S_ISDIR(directory.stat().st_mode):
            return invalid()
    except (FileNotFoundError, NotADirectoryError):
        return failure(
            ProjectStatus.MISSING, "REPOSITORY_PATH_NOT_FOUND", "仓库路径不存在。"
        )
    except PermissionError:
        return access_denied()
    except (OSError, ValueError, RuntimeError):
        return unavailable()

    executable = shutil.which("git")
    if executable is None:
        return failure(
            ProjectStatus.UNAVAILABLE,
            "GIT_UNAVAILABLE",
            "未找到 Git，请检查安装及 PATH。",
        )
    if any(variable in os.environ for variable in REPOSITORY_OVERRIDES):
        return failure(
            ProjectStatus.UNAVAILABLE,
            "GIT_UNAVAILABLE",
            "当前进程设置了 Git 仓库覆盖变量，请从普通终端重新启动。",
        )

    try:
        code, bare, stderr = read_git(
            executable, directory, "rev-parse", "--is-bare-repository"
        )
        if code:
            return git_failure(stderr)
        if bare == "true":
            return unsupported()
        code, root_path, stderr = read_git(
            executable, directory, "rev-parse", "--show-toplevel"
        )
        if code:
            return git_failure(stderr)
        root = Path(root_path).resolve(strict=True)
        if not root.is_absolute() or root.as_posix().startswith("//"):
            return unsupported()
        branch_code, branch_ref, stderr = read_git(
            executable, root, "symbolic-ref", "--quiet", "HEAD"
        )
        if branch_code not in (0, 1):
            return git_failure(stderr)
        branch = branch_ref.removeprefix("refs/heads/") if branch_code == 0 else None
        head_code, head, stderr = read_git(
            executable, root, "rev-parse", "--verify", "--quiet", "HEAD^{commit}"
        )
        if head_code == 0 and re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", head):
            return RepositoryInfo(str(root), ProjectStatus.ACTIVE, branch, head)
        if head_code == 1 and branch is not None:
            ref_code, _, _ = read_git(
                executable, root, "show-ref", "--exists", branch_ref
            )
            if ref_code == 2:
                return RepositoryInfo(str(root), ProjectStatus.EMPTY, branch)
        return git_failure(stderr)
    except (ImportError, FileNotFoundError):
        return failure(
            ProjectStatus.UNAVAILABLE, "GIT_UNAVAILABLE", "无法启动 Git，请检查安装。"
        )
    except PermissionError:
        return access_denied()
    except (OSError, TimeoutExpired, ValueError, RuntimeError):
        return unavailable()
