import json
import subprocess
import sys
from pathlib import Path

from app.analyzer.types import AnalysisError
from app.analyzer.worker import OUTPUT_BYTES

WORKER = Path(__file__).with_name("worker.py").resolve()


def run_isolated(request: dict, timeout: float) -> tuple[dict, int]:
    if timeout <= 0:
        raise AnalysisError(
            "AST_ANALYSIS_TIMEOUT", "静态分析已达到任务时限。", "skipped"
        )
    try:
        result = subprocess.run(
            [sys.executable, "-I", str(WORKER)],
            input=json.dumps(request, ensure_ascii=True).encode("ascii"),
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
