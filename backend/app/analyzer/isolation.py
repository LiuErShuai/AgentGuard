import json
import subprocess
import sys
from pathlib import Path
from time import monotonic

from app.analyzer.types import AnalysisError
from app.analyzer.worker import OUTPUT_BYTES

WORKER = Path(__file__).with_name("worker.py").resolve()


def interruptible(command, payload, timeout, check_cancel):
    deadline = monotonic() + timeout
    with subprocess.Popen(
        command,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        cwd=WORKER.parent,
        shell=False,
    ) as process:
        try:
            while True:
                check_cancel()
                remaining = deadline - monotonic()
                if remaining <= 0:
                    raise subprocess.TimeoutExpired(command, timeout)
                try:
                    output, _ = process.communicate(
                        payload, timeout=min(0.1, remaining)
                    )
                    return subprocess.CompletedProcess(
                        command, process.returncode, output
                    )
                except subprocess.TimeoutExpired:
                    payload = None
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()


def run_isolated(
    request: dict, timeout: float, *, check_cancel=None
) -> tuple[dict, int]:
    if timeout <= 0:
        raise AnalysisError(
            "AST_ANALYSIS_TIMEOUT", "静态分析已达到任务时限。", "skipped"
        )
    try:
        command = [sys.executable, "-I", str(WORKER)]
        payload = json.dumps(request, ensure_ascii=True).encode("ascii")
        if check_cancel:
            result = interruptible(command, payload, timeout, check_cancel)
        else:
            result = subprocess.run(
                command,
                input=payload,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                timeout=timeout,
                cwd=WORKER.parent,
                shell=False,
                check=False,
            )
    except subprocess.TimeoutExpired as error:
        raise AnalysisError(
            "AST_ANALYSIS_TIMEOUT", "静态分析进程超时并已终止。", "skipped"
        ) from error
    except OSError as error:
        raise AnalysisError(
            "AST_PARSE_FAILED", "无法启动独立 AST 解析进程。"
        ) from error
    if result.returncode or len(result.stdout) > OUTPUT_BYTES:
        raise AnalysisError("AST_PARSE_FAILED", "独立 AST 解析进程未返回有效结果。")
    try:
        response = json.loads(result.stdout)
    except (ValueError, UnicodeError) as error:
        raise AnalysisError(
            "AST_PARSE_FAILED", "独立 AST 解析进程未返回有效结果。"
        ) from error
    if "error" in response:
        raise AnalysisError(**response["error"])
    return response, len(result.stdout)
