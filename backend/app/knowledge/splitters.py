import re
from bisect import bisect_right
from dataclasses import dataclass, field

from app.knowledge.loaders import Document

HEADING = re.compile(r"^ {0,3}(#{1,4})[ \t]+(.+?)\s*#*\s*$")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
SENTENCE = re.compile(r"(?<=[。！？.!?])\s+|(?<=[。！？])")
SYMBOL_KINDS = {
    "class",
    "function",
    "async_function",
    "method",
    "async_method",
    "nested_function",
}


@dataclass(frozen=True, slots=True)
class DocumentChunk:
    content: str
    chunk_type: str
    start_line: int
    end_line: int
    metadata: dict = field(default_factory=dict)


def split_text(text: str, size: int, overlap: int, start_line: int = 1):
    starts = [0, *(index + 1 for index, char in enumerate(text) if char == "\n")]
    overlap = min(overlap, size // 3)
    offset = 0
    while offset < len(text):
        end = min(offset + size, len(text))
        if end < len(text):
            lower = offset + size // 2
            breaks = [text.rfind("\n\n", lower, end), text.rfind("\n", lower, end)]
            sentences = list(SENTENCE.finditer(text, lower, end))
            candidates = [point + 1 for point in breaks if point >= 0]
            if sentences:
                candidates.append(sentences[-1].end())
            if candidates:
                end = candidates[0]
        part = text[offset:end]
        if part.strip():
            lead = len(part) - len(part.lstrip())
            last = offset + len(part.rstrip()) - 1
            start = start_line + bisect_right(starts, offset + lead) - 1
            finish = start_line + bisect_right(starts, last) - 1
            yield part.strip(), start, finish
        if end == len(text):
            break
        offset = max(offset + 1, end - overlap)


def markdown(text: str, size: int, overlap: int):
    lines = text.splitlines(keepends=True)
    headers = [(0, [], 0)]
    current = {}
    title = ""
    fence = ""
    for index, line in enumerate(lines):
        marker = FENCE.match(line)
        if marker:
            token = marker[1]
            if not fence:
                fence = token
            elif fence[0] == token[0] and len(token) >= len(fence):
                fence = ""
            continue
        match = HEADING.match(line) if not fence else None
        if not match:
            continue
        level, name = len(match[1]), match[2].strip()
        if not title:
            title = name
        current = {key: value for key, value in current.items() if key < level}
        current[level] = name
        headers.append((index, list(current.values()), level))
    for index, (start, path, level) in enumerate(headers):
        end = headers[index + 1][0] if index + 1 < len(headers) else len(lines)
        for text, first, last in split_text(
            "".join(lines[start:end]), size, overlap, start + 1
        ):
            yield DocumentChunk(
                text,
                "section",
                first,
                last,
                {
                    "heading_path": " / ".join(path),
                    "heading_level": level,
                    "document_title": title,
                },
            )


def python_chunks(document: Document, symbols: list[dict], size: int):
    lines = document.content.splitlines(keepends=True)
    scoped = [symbol for symbol in symbols if symbol["symbol_type"] in SYMBOL_KINDS]
    main = [symbol for symbol in symbols if symbol["symbol_type"] == "module"]
    children = {}
    for symbol in scoped:
        children.setdefault(symbol.get("parent_symbol_key"), []).append(symbol)
    for symbol in [*main, *scoped]:
        kind = symbol["symbol_type"]
        start, end = symbol["start_line"], min(len(lines), symbol["end_line"])
        metadata = {
            "symbol_key": symbol["symbol_key"],
            "symbol_name": symbol["qualified_name"],
            "symbol_short_name": symbol["qualified_name"].rsplit(".", 1)[-1],
            "symbol_type": kind,
            "symbol_start_line": start,
            "symbol_end_line": end,
            "module_name": symbol["module_name"],
            "signature": (symbol.get("signature") or {}).get("display", "")[:500],
        }
        scoped_children = (
            children.get(symbol["symbol_key"], [])
            if kind in {"module", "class"}
            else []
        )
        ranges = []
        for child in sorted(scoped_children, key=lambda item: item["start_line"]):
            if start < child["start_line"]:
                ranges.append((start, child["start_line"] - 1))
            start = max(start, child["end_line"] + 1)
        ranges.append((start, end))
        boundaries = {first for first, _ in symbol.get("statement_spans", [])}
        for first, last in ranges:
            yield from code_sections(
                lines, first, last, boundaries, kind, metadata, size
            )


def code_sections(lines, start, end, boundaries, kind, metadata, size):
    while start <= end and not lines[start - 1].strip():
        start += 1
    while start <= end and not lines[end - 1].strip():
        end -= 1
    if start > end:
        return
    raw = "".join(lines[start - 1 : end]).rstrip("\n")
    if len(raw) <= size:
        yield DocumentChunk(raw, kind, start, end, metadata)
        return
    partial = {**metadata, "partial_symbol": True}
    while start <= end:
        limit, count = start, 0
        while limit <= end and count + len(lines[limit - 1]) <= size:
            count += len(lines[limit - 1])
            limit += 1
        if limit == start:
            for text, first, last in split_text(lines[start - 1], size, 0, start):
                yield DocumentChunk(text, kind, first, last, partial)
            start += 1
            continue
        if limit <= end:
            limit = max(
                (point for point in boundaries if start < point <= limit), default=limit
            )
        content = "".join(lines[start - 1 : limit - 1]).rstrip("\n")
        if content.strip():
            yield DocumentChunk(content, kind, start, limit - 1, partial)
        start = limit


def chunks(document: Document, symbols: list[dict], size: int, overlap: int):
    if document.language == "python" and symbols:
        yield from python_chunks(document, symbols, size)
        return
    if document.language == "markdown":
        yield from markdown(document.content, size, overlap)
        return
    for text, start, end in split_text(document.content, size, overlap):
        extra = {}
        if document.language == "pdf":
            extra["page"] = bisect_right(document.metadata["pages"], start)
        if document.language == "python":
            extra["partial_symbol"] = True
        yield DocumentChunk(text, "text", start, end, extra)
