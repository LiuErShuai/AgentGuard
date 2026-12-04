import re
from dataclasses import dataclass, field
from hashlib import sha256
from io import BytesIO
from pathlib import PurePosixPath
from typing import Protocol

from app.analyzer.source_loader import decode_source
from app.analyzer.types import AnalysisError
from app.git.commits import SHA
from app.git.reader import GitReader

SUFFIXES = {
    ".py": "python",
    ".pyi": "python",
    ".md": "markdown",
    ".mdx": "markdown",
    ".rst": "rst",
    ".txt": "text",
    ".json": "json",
    ".yaml": "yaml",
    ".yml": "yaml",
    ".toml": "toml",
    ".pdf": "pdf",
}
EXCLUDED = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    "dist",
    "build",
    "coverage",
    ".pytest_cache",
    ".idea",
    ".vscode",
    "tmp",
    "temp",
    "logs",
    "secrets",
}
PRIVATE_FILE = re.compile(
    r"(?:^\.|^id_(?:rsa|ed25519|ecdsa)|credential|secret|passwd|password|"
    r"api[-_]?key|private[-_]?key|service[-_]?account|(?:package-lock|pnpm-lock|"
    r"poetry\.lock|yarn\.lock)|\.(?:tmp|log|db|sqlite3?|pem|key|pfx|p12)$)",
    re.I,
)
PRIVATE_CONTENT = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----|"
    r"\b(?:gh[pousr]_[0-9A-Za-z]{16,}|github_pat_[0-9A-Za-z_]{16,}|"
    r"sk-(?:proj-)?[a-zA-Z0-9_-]{16,}|(?:AKIA|ASIA)[0-9A-Z]{16}|"
    r"xox[baprs]-[a-zA-Z0-9-]{12,}|AIza[a-zA-Z0-9_-]{30,})\b|"
    r"\b[a-z][a-z0-9+.-]{1,20}://[^\s/:@]+:[^\s/@]+@|"
    r"\b(?:api[_-]?key|(?:access|auth|refresh|bearer|client)[_-]?(?:token|secret)|"
    r"token|secret|password|passwd|authorization)[\w.-]{0,50}[\"']?\s*[:=]\s*"
    r"[\"']?(?:Bearer\s+)?[A-Za-z0-9][A-Za-z0-9_./+=:@-]{3,}",
    re.I,
)
MAX_TREE_BYTES = 8 * 1024 * 1024


class DocumentIssue(Exception):
    pass


class DocumentParseError(DocumentIssue):
    pass


def digest(data: bytes | str) -> str:
    return sha256(data.encode("utf-8") if isinstance(data, str) else data).hexdigest()


def safe_path(path: str) -> bool:
    candidate = PurePosixPath(path)
    return bool(
        candidate.parts
        and not candidate.is_absolute()
        and candidate.as_posix() == path
        and not any(char in path for char in "\\:\0\r\n")
        and not any(
            part.casefold() in EXCLUDED or part == ".." or PRIVATE_FILE.search(part)
            for part in candidate.parts
        )
        and not PRIVATE_CONTENT.search(path)
    )


def clean(content: str) -> str:
    if PRIVATE_CONTENT.search(content):
        raise DocumentIssue("内容包含疑似敏感凭证，已跳过。")
    if any(ord(char) < 32 and char not in "\r\n\t\f" for char in content):
        raise DocumentIssue("文件包含二进制控制字符。")
    return content.replace("\r\n", "\n").replace("\r", "\n")


@dataclass(frozen=True, slots=True)
class Source:
    path: str
    blob: str
    size: int


@dataclass(frozen=True, slots=True)
class Document:
    document_id: str
    content: str
    source_type: str
    source_path: str
    file_path: str
    commit_sha: str
    language: str
    file_size: int
    document_type: str
    metadata: dict = field(default_factory=dict)


class DocumentLoader(Protocol):
    def supports(self, path: str) -> bool: ...
    def load(self, source: Source, content: bytes, sha: str) -> Document: ...


class GitDocumentLoader:
    def supports(self, path: str) -> bool:
        return PurePosixPath(path).suffix.lower() in SUFFIXES

    def load(self, source: Source, content: bytes, sha: str) -> Document:
        path = source.path
        if not safe_path(path):
            raise DocumentIssue("路径不符合知识库安全规则。")
        suffix = PurePosixPath(path).suffix.lower()
        if suffix not in SUFFIXES:
            raise DocumentIssue("文件类型不支持。")
        language = SUFFIXES[suffix]
        metadata = {"blob_sha": source.blob}
        try:
            if language == "pdf":
                text, pages = pdf_text(content)
                metadata["pages"] = pages
            elif language == "python":
                text = decode_source(content)
            else:
                text = content.decode("utf-8-sig")
        except (UnicodeError, AnalysisError) as error:
            raise DocumentParseError("文本编码无效或含有二进制数据。") from error
        content_type = (
            "source_code"
            if language == "python"
            else "config"
            if language in {"json", "yaml", "toml"}
            else "documentation"
        )
        return Document(
            digest(f"{sha}\0{path}"),
            clean(text),
            "git",
            path,
            path,
            sha,
            language,
            source.size,
            content_type,
            metadata,
        )


def pdf_text(content: bytes) -> tuple[str, list[int]]:
    from pypdf import PdfReader
    from pypdf.errors import PdfReadError

    if not content.startswith(b"%PDF-"):
        raise DocumentParseError("PDF 文件格式无效。")
    try:
        pdf = PdfReader(BytesIO(content), strict=True)
        if pdf.is_encrypted or len(pdf.pages) > 30:
            raise DocumentIssue("PDF 已加密或超过 30 页上限。")
        text, starts, length = [], [], 0
        for page in pdf.pages:
            segment = page.extract_text().rstrip("\r\n")
            length += len(segment)
            if length > 200_000:
                raise DocumentIssue("PDF 提取文本超过上限。")
            starts.append(1 + sum(item.count("\n") + 1 for item in text))
            text.append(segment)
        return "\n".join(text), starts
    except (
        PdfReadError,
        ValueError,
        KeyError,
        TypeError,
        NotImplementedError,
    ) as error:
        raise DocumentParseError("PDF 无法安全读取。") from error


def files_at(reader: GitReader, sha: str) -> tuple[list[Source], bool]:
    if not SHA.fullmatch(sha):
        raise ValueError("Expected a fixed commit SHA")
    result = reader.run(
        "ls-tree", "-r", "-l", "-z", "--full-tree", sha, limit=MAX_TREE_BYTES
    )
    sources = []
    loader = GitDocumentLoader()
    for row in result.data.split(b"\0")[:-1]:
        header, _, name = row.partition(b"\t")
        mode, kind, blob, size = header.split()
        if kind != b"blob" or mode not in {b"100644", b"100755"}:
            continue
        try:
            path = name.decode("utf-8")
        except UnicodeError:
            continue
        if safe_path(path) and loader.supports(path):
            sources.append(Source(path, blob.decode("ascii"), int(size)))
    return sources, result.truncated


def read_blob(reader: GitReader, source: Source, limit: int) -> bytes:
    if not safe_path(source.path) or not SHA.fullmatch(source.blob):
        raise DocumentIssue("历史 Blob 无效。")
    if source.size > limit:
        raise DocumentIssue("文件超过字节上限。")
    raw = reader.run("cat-file", "blob", source.blob, limit=limit, check=False)
    if raw.status or raw.truncated or len(raw.data) != source.size:
        raise DocumentIssue("历史 Blob 无法完整读取。")
    return raw.data
