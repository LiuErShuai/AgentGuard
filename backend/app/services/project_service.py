from sqlite3 import SQLITE_CONSTRAINT_UNIQUE

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.git.repository import inspect_repository, normalize_repository_path
from app.models.project import Project, ProjectStatus, utc_now
from app.repositories.project_repository import ProjectRepository
from app.schemas.project import (
    ProjectCreate,
    ProjectListResponse,
    ProjectQuery,
    ProjectResponse,
    ProjectStatisticsResponse,
    ProjectUpdate,
    ProjectValidationResponse,
)


def duplicate_project() -> AppError:
    return AppError("PROJECT_ALREADY_EXISTS", "该 Git 仓库已注册。", 409)


class ProjectService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.repository = ProjectRepository(session)

    @staticmethod
    def validate(path: str) -> ProjectValidationResponse:
        info = inspect_repository(path)
        if info.code == "GIT_UNAVAILABLE":
            raise AppError(info.code, info.message or "Git 暂不可用。", 503)
        return ProjectValidationResponse.model_validate(info, from_attributes=True)

    def create(self, payload: ProjectCreate) -> Project:
        info = inspect_repository(payload.repository_path)
        if not info.valid:
            code = info.code or "INVALID_GIT_REPOSITORY"
            status = {
                "REPOSITORY_ACCESS_DENIED": 403,
                "GIT_UNAVAILABLE": 503,
                "REPOSITORY_UNAVAILABLE": 503,
            }.get(code, 400)
            raise AppError(code, info.message or "仓库校验失败。", status)

        normalized = normalize_repository_path(info.repository_path)
        if self.repository.get_by_normalized_path(normalized) is not None:
            raise duplicate_project()
        project = self.repository.create(
            Project(
                name=payload.name,
                description=payload.description,
                language=payload.language,
                repository_path=info.repository_path,
                normalized_path=normalized,
                current_branch=info.current_branch,
                head_commit=info.head_commit,
                status=info.status,
                last_checked_at=utc_now(),
            )
        )
        try:
            self.session.commit()
        except IntegrityError as error:
            self.session.rollback()
            if getattr(
                error.orig, "sqlite_errorcode", None
            ) == SQLITE_CONSTRAINT_UNIQUE and "projects.normalized_path" in str(
                error.orig
            ):
                raise duplicate_project() from error
            raise
        return project

    def get(self, project_id: int) -> Project:
        project = self.repository.get_by_id(project_id)
        if project is None:
            raise AppError("PROJECT_NOT_FOUND", "该项目不存在或已移除。", 404)
        return project

    def list(self, query: ProjectQuery) -> ProjectListResponse:
        items, total = self.repository.list_projects(query)
        return ProjectListResponse(
            items=[ProjectResponse.model_validate(project) for project in items],
            total=total,
            page=query.page,
            page_size=query.page_size,
        )

    def update(self, project_id: int, payload: ProjectUpdate) -> Project:
        project = self.repository.update(
            self.get(project_id), **payload.model_dump(exclude_unset=True)
        )
        self.session.commit()
        return project

    def delete(self, project_id: int) -> None:
        self.repository.delete(self.get(project_id))
        self.session.commit()

    def refresh(self, project_id: int) -> Project:
        project = self.get(project_id)
        info = inspect_repository(project.repository_path)
        status, branch, head = info.status, info.current_branch, info.head_commit
        if (
            info.valid
            and normalize_repository_path(info.repository_path)
            != project.normalized_path
        ):
            status, branch, head = ProjectStatus.INVALID, None, None
        checked_at = utc_now()
        self.repository.update(
            project,
            status=status,
            current_branch=branch,
            head_commit=head,
            last_checked_at=checked_at,
            updated_at=checked_at,
        )
        self.session.commit()
        return project

    def statistics(self) -> ProjectStatisticsResponse:
        return self.repository.get_statistics()
