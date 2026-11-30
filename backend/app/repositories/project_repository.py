from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.project import Project
from app.schemas.project import ProjectQuery, ProjectStatisticsResponse

SORT_COLUMNS = {
    "created_at": Project.created_at,
    "updated_at": Project.updated_at,
    "last_checked_at": Project.last_checked_at,
    "name": func.lower(Project.name),
    "language": func.lower(Project.language),
    "current_branch": func.lower(Project.current_branch),
    "status": Project.status,
}


class ProjectRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create(self, project: Project) -> Project:
        self.session.add(project)
        return project

    def get_by_id(self, project_id: int) -> Project | None:
        return self.session.get(Project, project_id)

    def get_by_normalized_path(self, path: str) -> Project | None:
        return self.session.scalar(
            select(Project).where(Project.normalized_path == path)
        )

    def filters(self, query: ProjectQuery) -> list:
        conditions = []
        if query.status:
            conditions.append(Project.status == query.status)
        if query.keyword and (keyword := query.keyword.strip()):
            conditions.append(
                or_(
                    Project.name.icontains(keyword, autoescape=True),
                    Project.description.icontains(keyword, autoescape=True),
                )
            )
        return conditions

    def count(self, query: ProjectQuery) -> int:
        stmt = select(func.count()).select_from(Project).where(*self.filters(query))
        return self.session.scalar(stmt) or 0

    def list_projects(self, query: ProjectQuery) -> tuple[list[Project], int]:
        total = self.count(query)
        offset = (query.page - 1) * query.page_size
        if offset >= total:
            return [], total
        column = SORT_COLUMNS[query.sort_by]
        order = column.asc() if query.sort_order == "asc" else column.desc()
        stmt = (
            select(Project)
            .where(*self.filters(query))
            .order_by(order, Project.id.asc())
            .offset(offset)
            .limit(query.page_size)
        )
        return list(self.session.scalars(stmt)), total

    def update(self, project: Project, **changes: object) -> Project:
        for key, value in changes.items():
            setattr(project, key, value)
        return project

    def delete(self, project: Project) -> None:
        self.session.delete(project)

    def get_statistics(self) -> ProjectStatisticsResponse:
        stmt = select(Project.status, func.count()).group_by(Project.status)
        counts = {status: count for status, count in self.session.execute(stmt)}
        return ProjectStatisticsResponse(total=sum(counts.values()), **counts)
