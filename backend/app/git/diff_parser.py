import re
from dataclasses import dataclass, field
from io import StringIO
from typing import Literal

HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@(?: (.*))?$")
HUNK_PREVIEW_LINES = 10_000


@dataclass(frozen=True, slots=True)
class DiffLine:
    type: Literal["context", "addition", "deletion", "metadata"]
    old_line_number: int | None
    new_line_number: int | None
    content: str


@dataclass(slots=True)
class DiffHunk:
    header: str
    old_start: int
    old_count: int
    new_start: int
    new_count: int
    section_header: str
    lines: list[DiffLine] = field(default_factory=list)
    complete: bool = True


def parse_hunks(patch: str, *, max_lines: int | None = None) -> list[DiffHunk]:
    hunks: list[DiffHunk] = []
    hunk = None
    old = new = old_remaining = new_remaining = 0
    parsed = 0
    for raw in StringIO(patch):
        line = raw.removesuffix("\n").removesuffix("\r")
        match = HUNK.fullmatch(line)
        if match:
            if hunk:
                hunk.complete = old_remaining == new_remaining == 0
            start_old, count_old, start_new, count_new, section = match.groups()
            old, new = int(start_old), int(start_new)
            old_remaining = int(count_old) if count_old is not None else 1
            new_remaining = int(count_new) if count_new is not None else 1
            hunk = DiffHunk(line, old, old_remaining, new, new_remaining, section or "")
            hunks.append(hunk)
        elif hunk:
            previous = len(hunk.lines)
            prefix = line[:1]
            if line.startswith("\\ "):
                hunk.lines.append(DiffLine("metadata", None, None, line))
            elif prefix == " " and old_remaining > 0 and new_remaining > 0:
                hunk.lines.append(DiffLine("context", old, new, line[1:]))
                old += 1
                new += 1
                old_remaining -= 1
                new_remaining -= 1
            elif prefix == "-" and old_remaining > 0:
                hunk.lines.append(DiffLine("deletion", old, None, line[1:]))
                old += 1
                old_remaining -= 1
            elif prefix == "+" and new_remaining > 0:
                hunk.lines.append(DiffLine("addition", None, new, line[1:]))
                new += 1
                new_remaining -= 1
            elif line and old_remaining == new_remaining == 0:
                hunk = None
            if hunk and len(hunk.lines) > previous:
                parsed += 1
                if max_lines is not None and parsed >= max_lines:
                    break
    if hunk:
        hunk.complete = old_remaining == new_remaining == 0
    return hunks


def preview_hunks(patch: str) -> tuple[list[DiffHunk], bool]:
    hunks = parse_hunks(patch, max_lines=HUNK_PREVIEW_LINES + 1)
    truncated = sum(len(hunk.lines) for hunk in hunks) > HUNK_PREVIEW_LINES
    if truncated:
        hunks[-1].lines.pop()
        if hunks[-1].lines:
            hunks[-1].complete = False
        else:
            hunks.pop()
    return hunks, truncated
