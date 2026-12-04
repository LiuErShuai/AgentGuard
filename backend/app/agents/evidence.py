from typing import Any

from sqlalchemy import select

from app.git.diff_parser import parse_hunks
from app.models.git_history import ChangeFileRecord, ComparisonRecord
from app.models.structure import CodeSymbolRecord, StructureAnalysisRecord
from app.repositories.structure_repository import StructureRepository
from app.schemas.structure import DetailQuery

DIFF_TOOL = "get_git_diff"
SYMBOL_TOOL = "get_file_symbols"
TOOL_PATCH_LIMIT = 2500


def diff_reference(row: dict[str, Any]) -> dict:
    patch = row["patch"]
    excerpt = patch[:1200]
    truncated = row["truncated"] or len(excerpt) < len(patch)
    if truncated and not excerpt.endswith("\n"):
        excerpt = excerpt.rpartition("\n")[0]
    locations = []
    for hunk in parse_hunks(excerpt, max_lines=80)[:4]:
        for side, change, path, commit in (
            ("base", "deletion", row["old_path"], row["base_commit_sha"]),
            ("target", "addition", row["new_path"], row["commit_sha"]),
        ):
            if not path or not commit:
                continue
            numbers = [
                line.old_line_number if side == "base" else line.new_line_number
                for line in hunk.lines
                if line.type == change
            ]
            if numbers and all(number is not None and number > 0 for number in numbers):
                locations.append(
                    {
                        "side": side,
                        "file_path": path,
                        "commit_sha": commit,
                        "start_line": min(numbers),
                        "end_line": max(numbers),
                    }
                )
    return {
        "comparison_id": row["comparison_id"],
        "locations": locations,
        "excerpt": excerpt,
        "truncated": truncated,
    }


def source_record_id(source_id):
    if not source_id.isascii() or not source_id.isdecimal() or len(source_id) > 18:
        return None
    return int(source_id) if str(int(source_id)) == source_id else None


def stored_diff_source(session, scope, source_id):
    file_id = source_record_id(source_id)
    if file_id is None or scope.comparison_id is None:
        return None
    comparison = session.get(ComparisonRecord, scope.comparison_id)
    if (
        comparison is None
        or comparison.project_id != scope.project_id
        or comparison.target_commit_sha != scope.commit_sha
    ):
        return None
    file = session.get(ChangeFileRecord, file_id)
    if file is None or file.comparison_id != comparison.id or not file.patch_available:
        return None
    patch = file.patch_text or ""
    return {
        "comparison_id": comparison.id,
        "path": file.new_path or file.old_path,
        "old_path": file.old_path,
        "new_path": file.new_path,
        "base_commit_sha": comparison.base_commit_sha,
        "commit_sha": comparison.target_commit_sha,
        "patch": patch[:TOOL_PATCH_LIMIT],
        "truncated": file.truncated or len(patch) > TOOL_PATCH_LIMIT,
    }


def stored_symbol_source(session, scope, source_id):
    symbol_id = source_record_id(source_id)
    if symbol_id is None or scope.structure_analysis_id is None:
        return None
    analysis = session.get(StructureAnalysisRecord, scope.structure_analysis_id)
    if analysis is None or analysis.comparison_id != scope.comparison_id:
        return None
    repository = StructureRepository(session)
    symbol = session.scalar(
        select(CodeSymbolRecord).where(
            CodeSymbolRecord.id == symbol_id,
            CodeSymbolRecord.project_id == scope.project_id,
            CodeSymbolRecord.commit_sha == scope.commit_sha,
            CodeSymbolRecord.id.in_(repository.symbol_ids(analysis.id, DetailQuery())),
        )
    )
    return repository.pack_symbol(symbol)
