import os
import subprocess
from collections.abc import Iterator
from pathlib import Path
from unittest.mock import patch

import pytest
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError

from alembic import command
from app.core.config import Settings
from app.core.database import Database
from app.core.exceptions import AppError
from app.git.repository import inspect_repository
from app.models.project import Project, ProjectStatus
from app.schemas.project import ProjectCreate
from app.services.project_service import ProjectService

API = "/api/v1/projects"


@pytest.mark.parametrize("method", ["POST", "PATCH", "DELETE"])
def test_project_cors_preflight(client: TestClient, method: str) -> None:
    response = client.options(
        API,
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": method,
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert response.status_code == 200
    assert method in response.headers["access-control-allow-methods"]


def git(path: Path, *args: str) -> str:
    return subprocess.run(
        [
            "git",
            "-C",
            str(path),
            "-c",
            "user.name=AgentGuard Test",
            "-c",
            "user.email=agentguard@example.invalid",
            "-c",
            "commit.gpgsign=false",
            "-c",
            f"core.hooksPath={path / 'no-hooks'}",
            *args,
        ],
        check=True,
        capture_output=True,
        encoding="utf-8",
        timeout=10,
    ).stdout.strip()


def init(path: Path, *, committed: bool = False, bare: bool = False) -> Path:
    path.mkdir()
    args = ["init", "--template=", "-b", "main"]
    if bare:
        args.append("--bare")
    git(path, *args)
    if committed:
        git(path, "commit", "--allow-empty", "-m", "test")
    return path


@pytest.fixture
def worktree(tmp_path: Path) -> Path:
    return init(tmp_path / "中文 项目", committed=True)


def migrate(database: Database, *, compare: bool = False) -> None:
    cfg = Config(Path(__file__).resolve().parents[1] / "alembic.ini")
    with database.engine.begin() as connection:
        cfg.attributes["connection"] = connection
        command.upgrade(cfg, "head")
        if compare:
            command.check(cfg)


@pytest.fixture
def project_database(settings: Settings) -> Iterator[Database]:
    database = Database(settings)
    database.init_database()
    try:
        migrate(database)
        yield database
    finally:
        database.close_database()


@pytest.fixture
def projects_client(client: TestClient, project_database: Database) -> TestClient:
    return client


def payload(path: Path | str, name: str = "测试项目") -> dict[str, str]:
    return {"name": name, "repository_path": str(path)}


def test_migration_keeps_existing_data_and_matches_models(settings: Settings) -> None:
    database = Database(settings)
    try:
        database.init_database()
        migrate(database, compare=True)
        with database.engine.begin() as connection:
            assert set(inspect(connection).get_table_names()) == {
                "alembic_version",
                "projects",
                "commits",
                "change_comparisons",
                "change_files",
                "structure_analyses",
                "code_symbols",
                "symbol_changes",
                "dependency_analyses",
                "dependency_nodes",
                "dependency_edges",
                "impact_results",
                "knowledge_bases",
                "knowledge_documents",
                "knowledge_index_jobs",
                "llm_call_logs",
                "prompt_templates",
                "tool_execution_logs",
                "agent_workflow_runs",
                "agent_execution_logs",
                "agent_findings",
                "workflow_evidence",
                "workflow_events",
                "risk_assessments",
                "risk_findings",
                "risk_rule_executions",
                "risk_recommendations",
                "evidence_relationships",
                "risk_reports",
                "risk_history",
                "approval_requests",
                "approval_steps",
                "approval_assignments",
                "approval_decisions",
                "approval_policies",
                "approval_revisions",
                "approval_delegations",
                "approval_audit_logs",
                "user_notifications",
                "remediation_sessions",
                "remediation_versions",
                "remediation_events",
                "tasks",
                "task_attempts",
                "task_events",
                "task_dependencies",
                "task_logs",
                "comparison_test_plans",
                "report_catalog",
                "report_artifacts",
            }
            connection.execute(text("CREATE TABLE preserved (content TEXT)"))
            connection.execute(text("INSERT INTO preserved VALUES ('keep')"))
        migrate(database)
        with database.engine.connect() as connection:
            assert connection.scalar(text("SELECT content FROM preserved")) == "keep"
            assert (
                connection.scalar(text("SELECT version_num FROM alembic_version"))
                == "0012_reports"
            )
    finally:
        database.close_database()


def test_upgrade_existing_phase_one_sqlite(settings: Settings) -> None:
    database = Database(settings)
    try:
        database.init_database()
        with database.engine.begin() as connection:
            connection.execute(text("CREATE TABLE legacy (content TEXT)"))
            connection.execute(text("INSERT INTO legacy VALUES ('before')"))
        migrate(database)
        with database.engine.connect() as connection:
            assert connection.scalar(text("SELECT content FROM legacy")) == "before"
            assert inspect(connection).has_table("projects")
    finally:
        database.close_database()


def test_model_defaults_and_constraints(project_database: Database) -> None:
    with project_database.session() as session:
        project = Project(
            name="Name", repository_path="root", normalized_path="root", status="empty"
        )
        session.add(project)
        session.commit()
        assert project.language == "Python"
        assert project.created_at <= project.updated_at
        assert project.created_at.tzinfo is None
        for values in (
            {"name": None, "status": "empty", "normalized_path": "other"},
            {"name": "Name", "status": "unknown", "normalized_path": "other"},
            {"name": "Name", "status": "empty", "normalized_path": "root"},
        ):
            session.add(Project(repository_path="other", **values))
            with pytest.raises(IntegrityError):
                session.commit()
            session.rollback()


def test_git_worktree_child_and_detached(worktree: Path) -> None:
    child = worktree / "source"
    child.mkdir()
    info = inspect_repository(child.as_posix() + "/")
    assert info.valid and info.has_commits
    assert Path(info.repository_path) == worktree
    assert info.current_branch == "main"
    assert info.head_commit == git(worktree, "rev-parse", "HEAD")
    git(worktree, "update-ref", "--no-deref", "HEAD", info.head_commit)
    detached = inspect_repository(str(worktree))
    assert detached.status == ProjectStatus.ACTIVE
    assert detached.current_branch is None and detached.head_commit == info.head_commit


def test_git_empty_bare_regular_missing_and_file(tmp_path: Path) -> None:
    empty = inspect_repository(str(init(tmp_path / "empty")))
    assert empty.valid and empty.status == "empty" and not empty.has_commits
    assert empty.current_branch == "main"
    assert (
        inspect_repository(str(init(tmp_path / "bare", bare=True))).code
        == "UNSUPPORTED_REPOSITORY"
    )
    assert inspect_repository(str(tmp_path)).code == "INVALID_GIT_REPOSITORY"
    assert inspect_repository(str(tmp_path / "absent")).status == "missing"
    file = tmp_path / "file.txt"
    file.touch()
    assert inspect_repository(str(file)).status == "invalid"


def test_git_permission_and_missing_binary(worktree: Path) -> None:
    with patch("app.git.repository.read_git", side_effect=PermissionError):
        assert inspect_repository(str(worktree)).code == "REPOSITORY_ACCESS_DENIED"
    with patch("app.git.repository.shutil.which", return_value=None):
        assert inspect_repository(str(worktree)).code == "GIT_UNAVAILABLE"


def test_no_migration_keeps_service_healthy(client: TestClient, worktree: Path) -> None:
    assert client.get("/api/v1/health/database").status_code == 200
    assert client.get(API).json()["code"] == "DATABASE_MIGRATION_REQUIRED"
    assert client.get(API + "/statistics").status_code == 503
    assert (
        client.post(
            API + "/validate", json=payload(worktree) | {"name": None}
        ).status_code
        == 422
    )
    assert client.post(
        API + "/validate", json={"repository_path": str(worktree)}
    ).json()["valid"]


def test_crud_duplicate_alias_and_persistence(
    projects_client: TestClient, worktree: Path
) -> None:
    client = projects_client
    validation = client.post(API + "/validate", json={"repository_path": str(worktree)})
    assert validation.status_code == 200 and validation.json()["has_commits"]
    assert client.get(API).json()["total"] == 0
    response = client.post(API, json=payload(worktree, "  Demo  "))
    assert response.status_code == 201
    project = response.json()
    assert project["name"] == "Demo" and project["language"] == "Python"
    assert project["created_at"].endswith("Z") and project["updated_at"].endswith("Z")
    assert "normalized_path" not in project
    child = worktree / "sub"
    child.mkdir()
    alias = child.as_posix() + "/"
    if os.name == "nt":
        alias = alias.swapcase()
    duplicate = client.post(API, json=payload(alias))
    assert (
        duplicate.status_code == 409
        and duplicate.json()["code"] == "PROJECT_ALREADY_EXISTS"
    )
    url = f"{API}/{project['id']}"
    assert client.get(url).json() == project
    assert client.patch(url, json={"repository_path": str(worktree)}).status_code == 422
    assert client.patch(url, json={"name": None}).status_code == 422
    updated = client.patch(
        url, json={"name": "Renamed", "description": "Changed"}
    ).json()
    assert updated["name"] == "Renamed" and updated["description"] == "Changed"
    assert updated["created_at"] == project["created_at"]
    assert client.patch(url, json={"description": None}).json()["description"] is None
    response = client.delete(url)
    assert response.status_code == 204 and not response.content
    assert (worktree / ".git").exists()
    for result in (
        client.get(url),
        client.patch(url, json={}),
        client.delete(url),
        client.post(url + "/refresh"),
    ):
        assert (
            result.status_code == 404 and result.json()["code"] == "PROJECT_NOT_FOUND"
        )


def test_uniqueness_race_is_409(project_database: Database, worktree: Path) -> None:
    request = ProjectCreate(**payload(worktree))
    with project_database.session() as session:
        service = ProjectService(session)
        service.create(request)
        with patch.object(
            service.repository, "get_by_normalized_path", return_value=None
        ):
            with pytest.raises(AppError) as error:
                service.create(request)
        assert error.value.status_code == 409
        assert service.statistics().total == 1


def test_refresh_missing_then_recovered(
    projects_client: TestClient, worktree: Path
) -> None:
    client = projects_client
    project = client.post(API, json=payload(worktree)).json()
    url = f"{API}/{project['id']}/refresh"
    moved = worktree.rename(worktree.with_name("moved"))
    missing = client.post(url).json()
    assert missing["status"] == "missing" and missing["head_commit"] is None
    assert missing["last_checked_at"] >= project["last_checked_at"]
    assert client.get(API + "/statistics").json()["missing"] == 1
    moved.rename(worktree)
    active = client.post(url).json()
    assert (
        active["status"] == "active" and active["head_commit"] == project["head_commit"]
    )


def test_list_filter_sort_stats(
    projects_client: TestClient, worktree: Path, tmp_path: Path
) -> None:
    client = projects_client
    assert client.post(API, json=payload(worktree, "zeta")).status_code == 201
    empty = init(tmp_path / "empty")
    response = client.post(
        API, json=payload(empty, "Alpha") | {"description": "匹配 100%"}
    )
    assert response.json()["status"] == "empty"
    assert client.get(API, params={"keyword": "100%"}).json()["total"] == 1
    assert client.get(API, params={"keyword": "%nonexistent"}).json()["total"] == 0
    assert (
        client.get(API, params={"status": "empty"}).json()["items"][0]["name"]
        == "Alpha"
    )
    query = {"page_size": 1, "sort_by": "name", "sort_order": "asc"}
    first = client.get(API, params=query).json()
    second = client.get(API, params=query | {"page": 2}).json()
    assert (first["total"], first["items"][0]["name"], second["items"][0]["name"]) == (
        2,
        "Alpha",
        "zeta",
    )
    assert client.get(API, params={"page": 300}).json()["items"] == []
    assert client.get(API + "/statistics").json() == {
        "total": 2,
        "active": 1,
        "empty": 1,
        "missing": 0,
        "invalid": 0,
        "unavailable": 0,
    }
    for query in (
        {"sort_by": "description"},
        {"page_size": 101},
        {"page": 0},
        {"status": "bad"},
    ):
        assert client.get(API, params=query).status_code == 422


def test_invalid_input_and_validation_error_mapping(
    projects_client: TestClient, worktree: Path
) -> None:
    client = projects_client
    for repo in (str(worktree / "absent"), str(worktree.parent)):
        valid = client.post(API + "/validate", json={"repository_path": repo})
        assert valid.status_code == 200 and valid.json()["valid"] is False
        assert client.post(API, json=payload(repo)).status_code == 400
    assert client.post(API, json=payload("relative")).status_code == 422
    assert client.post(API, json=payload(worktree, " ")).status_code == 422
    assert client.get(API + "/0").status_code == 422
    with patch("app.git.repository.read_git", side_effect=PermissionError):
        assert client.post(API, json=payload(worktree)).status_code == 403
    with patch("app.git.repository.shutil.which", return_value=None):
        assert client.post(API, json=payload(worktree)).status_code == 503
        assert (
            client.post(
                API + "/validate", json={"repository_path": str(worktree)}
            ).status_code
            == 503
        )
