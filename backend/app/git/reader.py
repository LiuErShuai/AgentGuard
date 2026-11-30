import os
import shutil
from dataclasses import dataclass
from pathlib import Path
from subprocess import DEVNULL, TimeoutExpired
from threading import Thread
from time import monotonic

from app.git.repository import GIT_ENV, REPOSITORY_OVERRIDES, normalize_repository_path

READ_ENV = {
    **GIT_ENV,
    "GIT_ATTR_NOSYSTEM": "1",
    "GIT_CONFIG_COUNT": "0",
    "GIT_CONFIG_PARAMETERS": "",
    **{
        name: "0"
        for name in (
            "GIT_TRACE",
            "GIT_TRACE_PACKET",
            "GIT_TRACE_PACK_ACCESS",
            "GIT_TRACE_PERFORMANCE",
            "GIT_TRACE_SETUP",
            "GIT_TRACE_SHALLOW",
            "GIT_TRACE2",
            "GIT_TRACE2_EVENT",
            "GIT_TRACE2_PERF",
        )
    },
}


class GitReadError(Exception):
    def __init__(self, code: str, message: str, status: int = 500) -> None:
        super().__init__(message)
        self.code = code
        self.status = status


def execution_failed() -> GitReadError:
    return GitReadError("GIT_EXECUTION_FAILED", "Git 无法完成读取操作。")


def timed_out() -> GitReadError:
    return GitReadError(
        "GIT_OPERATION_TIMEOUT", "Git 读取超时，请缩小分析范围后重试。", 504
    )


def unavailable() -> GitReadError:
    return GitReadError(
        "REPOSITORY_UNAVAILABLE", "仓库不可读，请检查本地路径及访问权限。", 409
    )


@dataclass(frozen=True, slots=True)
class Output:
    data: bytes
    status: int
    truncated: bool


class GitReader:
    """One fixed-deadline, read-only Git operation against a verified worktree."""

    def __init__(self, root: str, timeout: float = 30) -> None:
        self.deadline = monotonic() + timeout
        self._shallow: bool | None = None
        self.executable = shutil.which("git")
        if not self.executable or any(
            key in os.environ for key in REPOSITORY_OVERRIDES
        ):
            raise GitReadError(
                "GIT_UNAVAILABLE", "Git 未安装或当前终端覆盖了仓库配置。", 503
            )
        path = Path(root)
        try:
            if not path.is_absolute() or path.as_posix().startswith("//"):
                raise unavailable()
            self.root = path.resolve(strict=True)
            if not self.root.is_dir() or self.root.as_posix().startswith("//"):
                raise unavailable()
        except (OSError, RuntimeError, ValueError) as error:
            raise unavailable() from error
        root_result = self.run(
            "rev-parse", "--show-toplevel", limit=64_000, check=False
        )
        try:
            actual = Path(root_result.data.decode("utf-8").rstrip("\r\n")).resolve(
                strict=True
            )
        except (OSError, UnicodeError, RuntimeError, ValueError) as error:
            raise unavailable() from error
        if (
            root_result.status
            or root_result.truncated
            or (
                normalize_repository_path(str(actual))
                != normalize_repository_path(str(self.root))
            )
        ):
            raise unavailable()

    def is_shallow(self) -> bool:
        if self._shallow is None:
            result = self.run("rev-parse", "--is-shallow-repository", limit=128)
            self._shallow = result.data.strip() == b"true"
        return self._shallow

    def remaining(self) -> float:
        remaining = self.deadline - monotonic()
        if remaining <= 0:
            raise timed_out()
        return remaining

    def run(
        self, *args: str, limit: int, check: bool = True, attr_source: str | None = None
    ) -> Output:
        self.remaining()
        try:
            from git import Git
            from git.exc import GitCommandNotFound
        except ImportError as error:
            raise GitReadError("GIT_UNAVAILABLE", "无法启动 Git。", 503) from error
        command = [
            self.executable,
            "--no-pager",
            "--no-replace-objects",
            "--literal-pathspecs",
            "-C",
            str(self.root),
        ]
        if attr_source:
            command.append(f"--attr-source={attr_source}")
        try:
            child = Git().execute(
                [*command, *args],
                istream=DEVNULL,
                as_process=True,
                shell=False,
                env=READ_ENV,
            )
        except (GitCommandNotFound, OSError) as error:
            raise GitReadError("GIT_UNAVAILABLE", "无法启动 Git。", 503) from error
        process = child.proc
        stdout = process.stdout
        stderr = process.stderr
        chunks: list[bytes] = []

        def read_stdout() -> None:
            assert stdout is not None
            chunks.append(stdout.read(limit + 1))

        def drain_stderr() -> None:
            assert stderr is not None
            while stderr.read(8192):
                pass

        readers = [Thread(target=fn, daemon=True) for fn in (read_stdout, drain_stderr)]
        for thread in readers:
            thread.start()
        truncated = False
        try:
            readers[0].join(self.remaining())
            if readers[0].is_alive():
                raise timed_out()
            truncated = len(chunks[0]) > limit
            if truncated and process.poll() is None:
                process.kill()
            process.wait(timeout=self.remaining())
        except TimeoutExpired as error:
            raise timed_out() from error
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()
            for thread in readers:
                thread.join()
            if stdout:
                stdout.close()
            if stderr:
                stderr.close()
        if check and process.returncode and not truncated:
            raise execution_failed()
        return Output(chunks[0][:limit], process.returncode, truncated)
