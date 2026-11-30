from collections.abc import Iterable
from dataclasses import asdict
from threading import BoundedSemaphore

from sqlalchemy import func, or_, select
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.exceptions import AppError
from app.git.branches import list_branches
from app.git.commits import CommitInfo, get_commit, list_commits
from app.git.diff import DIFF_FLAGS, DiffLimits, compare_commits, plan_comparison
from app.git.diff_parser import preview_hunks
from app.git.reader import GitReader, GitReadError
from app.models.git_history import ChangeFileRecord, CommitRecord, ComparisonRecord
from app.models.project import Project, utc_now
from app.schemas.git_history import (
    ChangedFileDetail,
    ChangedFilePage,
    ChangedFileResponse,
    CommitQuery,
    ComparisonCreate,
    ComparisonPage,
    ComparisonResponse,
    FileQuery,
    PageQuery,
    ParentsResponse,
)

COMPARE_SLOTS = BoundedSemaphore(2)


def git_error(problem: GitReadError) -> AppError:
    return AppError(problem.code, str(problem), problem.status)


class GitHistoryService:
    def __init__(self, session: Session, settings: Settings) -> None:
        self.session = session
        self.settings = settings

    def project(self, project_id: int) -> Project:
        project = self.session.get(Project, project_id)
        if project is None:
            raise AppError("PROJECT_NOT_FOUND", "该项目不存在或已移除。", 404)
        return project

    def reader(self, project: Project) -> GitReader:
        return GitReader(
            project.repository_path, self.settings.agentguard_git_timeout_seconds
        )

    def cache(self, project_id: int, commits: Iterable[CommitInfo]) -> None:
        rows = [
            {
                "project_id": project_id,
                "sha": item.sha,
                "summary": item.summary,
                "message": item.message,
                "author_name": item.author_name,
                "author_email": item.author_email,
                "committer_name": item.committer_name,
                "authored_at": item.authored_at.replace(tzinfo=None),
                "committed_at": item.committed_at.replace(tzinfo=None),
                "parent_shas": list(item.parent_shas),
            }
            for item in commits
        ]
        if rows:
            stmt = insert(CommitRecord).on_conflict_do_nothing(
                index_elements=["project_id", "sha"]
            )
            self.session.execute(stmt, rows)

    def branches(self, project_id: int):
        try:
            return list_branches(self.reader(self.project(project_id)))
        except GitReadError as problem:
            raise git_error(problem) from problem

    def commits(self, project_id: int, query: CommitQuery):
        if query.page_size > self.settings.agentguard_max_commit_page_size:
            raise AppError("INVALID_HISTORY_PAGE", "每页提交数超出服务限制。", 400)
        try:
            page = list_commits(
                self.reader(self.project(project_id)), **query.model_dump()
            )
        except GitReadError as problem:
            raise git_error(problem) from problem
        self.cache(project_id, page.items)
        self.session.commit()
        return page

    def commit(self, project_id: int, ref: str) -> CommitInfo:
        try:
            commit = get_commit(self.reader(self.project(project_id)), ref)
        except GitReadError as problem:
            raise git_error(problem) from problem
        self.cache(project_id, [commit])
        self.session.commit()
        return commit

    def parents(self, project_id: int, ref: str) -> ParentsResponse:
        commit = self.commit(project_id, ref)
        return ParentsResponse(
            target_commit=commit.sha,
            parent_shas=commit.parent_shas,
            default_parent_index=0 if commit.parent_shas else None,
            is_root=commit.is_root,
        )

    def create(self, project_id: int, request: ComparisonCreate) -> ComparisonResponse:
        if not COMPARE_SLOTS.acquire(blocking=False):
            raise AppError("ANALYSIS_BUSY", "当前比较任务已满，请稍后重试。", 429)
        try:
            return self._create(project_id, request)
        finally:
            COMPARE_SLOTS.release()

    def _create(self, project_id: int, request: ComparisonCreate) -> ComparisonResponse:
        project = self.project(project_id)
        created = utc_now()
        try:
            reader = self.reader(project)
            plan = plan_comparison(
                reader,
                request.target_commit,
                base_ref=request.base_commit,
                parent_index=request.parent_index
                if request.parent_index is not None
                else 0,
            )
        except GitReadError as problem:
            raise git_error(problem) from problem
        limits = DiffLimits(
            self.settings.agentguard_max_changed_files,
            self.settings.agentguard_max_file_patch_bytes,
            self.settings.agentguard_max_total_patch_bytes,
        )
        record = ComparisonRecord(
            project_id=project_id,
            target_commit_sha=plan.target.sha,
            base_commit_sha=plan.base.sha if plan.base else None,
            base_kind=plan.base_kind,
            compare_mode=plan.compare_mode,
            selected_parent_index=plan.selected_parent_index,
            analysis_options={
                **asdict(limits),
                "timeout_seconds": self.settings.agentguard_git_timeout_seconds,
                "git_diff_flags": list(DIFF_FLAGS),
                "context_lines": 3,
            },
            created_at=created,
        )
        try:
            result = compare_commits(reader, plan, limits)
        except GitReadError as problem:
            record.status = "failed"
            record.statistics = None
            record.warnings = [str(problem)]
            record.completed_at = utc_now()
            self.session.add(record)
            self.session.commit()
            raise git_error(problem) from problem
        record.status = "partial" if result.partial else "completed"
        record.statistics = asdict(result.statistics)
        record.warnings = list(result.warnings)
        record.completed_at = utc_now()
        self.cache(project_id, [plan.target, *([plan.base] if plan.base else [])])
        self.session.add(record)
        self.session.flush()
        self.session.add_all(
            [
                ChangeFileRecord(comparison_id=record.id, **asdict(file))
                for file in result.files
            ]
        )
        self.session.commit()
        return self.response(record, project.name)

    @staticmethod
    def response(row: ComparisonRecord, project_name: str) -> ComparisonResponse:
        return ComparisonResponse(
            comparison_id=row.id,
            project_id=row.project_id,
            project_name=project_name,
            base_commit_sha=row.base_commit_sha,
            target_commit_sha=row.target_commit_sha,
            base_kind=row.base_kind,
            compare_mode=row.compare_mode,
            selected_parent_index=row.selected_parent_index,
            status=row.status,
            statistics=row.statistics,
            analysis_options=row.analysis_options,
            warnings=row.warnings,
            created_at=row.created_at,
            completed_at=row.completed_at,
        )

    def comparison(self, comparison_id: int) -> ComparisonRecord:
        record = self.session.get(ComparisonRecord, comparison_id)
        if record is None:
            raise AppError("COMPARISON_NOT_FOUND", "找不到该比较记录。", 404)
        return record

    def comparison_detail(self, comparison_id: int) -> ComparisonResponse:
        row = self.comparison(comparison_id)
        return self.response(row, self.project(row.project_id).name)

    def history(
        self, query: PageQuery, project_id: int | None = None
    ) -> ComparisonPage:
        stmt = select(ComparisonRecord, Project.name).join(
            Project, ComparisonRecord.project_id == Project.id
        )
        if project_id is not None:
            self.project(project_id)
            stmt = stmt.where(ComparisonRecord.project_id == project_id)
        total = (
            self.session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
        )
        rows = self.session.execute(
            stmt.order_by(
                ComparisonRecord.created_at.desc(), ComparisonRecord.id.desc()
            )
            .offset((query.page - 1) * query.page_size)
            .limit(query.page_size)
        )
        return ComparisonPage(
            items=[self.response(row, name) for row, name in rows],
            total=total,
            page=query.page,
            page_size=query.page_size,
        )

    def files(self, comparison_id: int, query: FileQuery) -> ChangedFilePage:
        self.comparison(comparison_id)
        filters = [ChangeFileRecord.comparison_id == comparison_id]
        if query.keyword.strip():
            term = query.keyword.strip()
            filters.append(
                or_(
                    ChangeFileRecord.old_path.icontains(term, autoescape=True),
                    ChangeFileRecord.new_path.icontains(term, autoescape=True),
                )
            )
        if query.change_type is not None:
            filters.append(ChangeFileRecord.change_type == query.change_type)
        if query.is_binary is not None:
            filters.append(ChangeFileRecord.is_binary.is_(query.is_binary))
        order_column = {
            "path": func.coalesce(ChangeFileRecord.new_path, ChangeFileRecord.old_path),
            "additions": ChangeFileRecord.additions,
            "deletions": ChangeFileRecord.deletions,
        }[query.sort_by]
        order = order_column.asc() if query.sort_order == "asc" else order_column.desc()
        total = (
            self.session.scalar(
                select(func.count()).select_from(ChangeFileRecord).where(*filters)
            )
            or 0
        )
        rows = self.session.scalars(
            select(ChangeFileRecord)
            .where(*filters)
            .order_by(order.nulls_last(), ChangeFileRecord.id)
            .offset((query.page - 1) * query.page_size)
            .limit(query.page_size)
        )
        return ChangedFilePage(
            items=[ChangedFileResponse.model_validate(row) for row in rows],
            total=total,
            page=query.page,
            page_size=query.page_size,
        )

    def file(self, comparison_id: int, file_id: int) -> ChangedFileDetail:
        self.comparison(comparison_id)
        row = self.session.scalar(
            select(ChangeFileRecord).where(
                ChangeFileRecord.id == file_id,
                ChangeFileRecord.comparison_id == comparison_id,
            )
        )
        if row is None:
            raise AppError("CHANGED_FILE_NOT_FOUND", "该文件不属于当前比较。", 404)
        hunks, hunks_truncated = preview_hunks(row.patch_text or "")
        return ChangedFileDetail(
            **ChangedFileResponse.model_validate(row).model_dump(),
            patch_text=row.patch_text,
            hunks=hunks,
            hunks_truncated=hunks_truncated,
        )

    def delete(self, comparison_id: int) -> None:
        self.session.delete(self.comparison(comparison_id))
        self.session.commit()
