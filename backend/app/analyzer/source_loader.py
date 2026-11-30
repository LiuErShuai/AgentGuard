from io import BytesIO
from pathlib import PurePosixPath
from tokenize import detect_encoding

from app.analyzer.types import AnalysisError, limit_exceeded
from app.git.commits import SHA
from app.git.reader import GitReader, GitReadError

PYTHON_SUFFIXES = {".py", ".pyi"}


def python_path(path: str) -> bool:
    return PurePosixPath(path).suffix.lower() in PYTHON_SUFFIXES


def decode_source(content: bytes) -> str:
    if b"\0" in content:
        raise AnalysisError(
            "UNSUPPORTED_LANGUAGE", "二进制内容无法按 Python 源码分析。", "unsupported"
        )
    try:
        encoding, _ = detect_encoding(BytesIO(content).readline)
        return content.decode(encoding, errors="strict")
    except (SyntaxError, UnicodeError, LookupError) as error:
        raise AnalysisError(
            "SOURCE_DECODE_FAILED", "无法按 Python 源文件声明解码。"
        ) from error


def load_source(
    reader: GitReader, commit: str, path: str, expected_blob: str | None, max_bytes: int
) -> str:
    missing = AnalysisError(
        "SOURCE_BLOB_NOT_FOUND", "历史 Git 文件对象缺失或与比较记录不符。"
    )
    candidate = PurePosixPath(path)
    if (
        not SHA.fullmatch(commit)
        or not path
        or "\x00" in path
        or candidate.is_absolute()
        or ".." in candidate.parts
        or (expected_blob is not None and not SHA.fullmatch(expected_blob))
    ):
        raise missing
    if not python_path(path):
        raise AnalysisError(
            "UNSUPPORTED_LANGUAGE", "仅支持 .py 和 .pyi。", "unsupported"
        )
    try:
        tree = reader.run(
            "ls-tree",
            "-l",
            "-z",
            "--full-tree",
            commit,
            "--",
            path,
            limit=131_072,
            check=False,
        )
        record, _, tail = tree.data.partition(b"\0")
        header, separator, stored_path = record.partition(b"\t")
        if (
            tree.status
            or tree.truncated
            or tail
            or not separator
            or stored_path != path.encode("utf-8")
        ):
            raise missing
        mode, kind, raw_sha, raw_size = header.split()
        if kind != b"blob" or mode not in {b"100644", b"100755"}:
            raise AnalysisError(
                "UNSUPPORTED_LANGUAGE",
                "符号链接或子模块不作为 Python 源码读取。",
                "unsupported",
            )
        blob = raw_sha.decode("ascii")
        if not SHA.fullmatch(blob) or (
            expected_blob is not None and blob != expected_blob
        ):
            raise missing
        size = int(raw_size)
        if size > max_bytes:
            raise limit_exceeded()
        raw = reader.run("cat-file", "blob", blob, limit=max_bytes, check=False)
        if raw.status or raw.truncated or len(raw.data) != size:
            raise missing
    except GitReadError as error:
        if error.code == "GIT_OPERATION_TIMEOUT":
            raise AnalysisError(
                "AST_ANALYSIS_TIMEOUT", "历史源码读取超时。", "skipped"
            ) from error
        raise missing from error
    except (ValueError, UnicodeError) as error:
        raise missing from error
    return decode_source(raw.data)
