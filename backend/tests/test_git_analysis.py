import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import func, select, text

from alembic import command
from app.core.config import Settings
from app.core.database import Database
from app.git.branches import list_branches
from app.git.commits import get_commit, get_head_commit, list_commits
from app.git.diff import (
    DiffLimits,
    compare_commits,
    compare_with_parent,
    plan_comparison,
)
from app.git.diff_parser import HUNK_PREVIEW_LINES, parse_hunks, preview_hunks
from app.git.reader import GitReader, GitReadError, timed_out
from app.models.git_history import ChangeFileRecord, CommitRecord
from app.models.project import Project
from app.schemas.git_history import ComparisonCreate
from app.services.git_history import GitHistoryService
from tests.git_fixture import build, git
from tests.test_projects import migrate


@pytest.fixture(scope="module")
def fixture_repo(tmp_path_factory):
    return build(tmp_path_factory.mktemp("git") / "中文 Git 仓库")


@pytest.fixture
def project_client(client: TestClient, settings: Settings, fixture_repo):
    database = Database(settings)
    database.init_database()
    try:
        migrate(database, compare=True)
        project = client.post(
            "/api/v1/projects",
            json={
                "name": "History",
                "repository_path": fixture_repo["root"],
            },
        )
        assert project.status_code == 201, project.text
        yield client, database, project.json()["id"]
    finally:
        database.close_database()


def test_branches_log_metadata_search_and_paging(fixture_repo) -> None:
    reader = GitReader(fixture_repo["root"])
    branches = list_branches(reader)
    assert (
        branches.current_branch == "main"
        and not branches.empty
        and not branches.detached
    )
    assert {item.full_ref for item in branches.items} == {
        "refs/heads/main",
        "refs/heads/side",
        "refs/heads/merged",
        "refs/remotes/origin/main",
    }
    assert (
        next(item for item in branches.items if item.is_remote).head_sha
        == fixture_repo["base"]
    )
    one = list_commits(reader, page_size=1)
    two = list_commits(reader, ref=one.resolved_ref_sha, page=2, page_size=1)
    assert one.has_more and one.total is None and not two.has_more
    assert [one.items[0].sha, two.items[0].sha] == [
        fixture_repo["target"],
        fixture_repo["base"],
    ]
    assert two.items[0].is_root and "保留第二段。" in two.items[0].message
    assert one.items[0].author_name == "Test Author"
    assert one.items[0].committed_at == datetime(2025, 2, 1, 1, tzinfo=UTC)
    assert len(list_commits(reader, keyword="资源", author="Test Author").items) == 1
    assert len(list_commits(reader, since=datetime(2025, 1, 20, tzinfo=UTC)).items) == 1
    assert len(list_commits(reader, until=datetime(2025, 1, 20, tzinfo=UTC)).items) == 1
    assert (
        list_commits(reader, sha=fixture_repo["base"][:10]).items[0].sha
        == fixture_repo["base"]
    )
    assert list_commits(reader, sha=fixture_repo["side"]).total == 0
    merged = get_commit(reader, "refs/heads/merged")
    assert merged.is_merge and merged.parent_shas == (
        fixture_repo["target"],
        fixture_repo["side"],
    )
    for bad, expected in [
        ("--all", "INVALID_COMMIT_REFERENCE"),
        ("deadbeef", "COMMIT_NOT_FOUND"),
    ]:
        with pytest.raises(GitReadError) as err:
            get_commit(reader, bad)
        assert err.value.code == expected


def test_empty_detached_sha256_and_invalid_worktree(tmp_path) -> None:
    empty = tmp_path / "empty"
    empty.mkdir()
    git(empty, "init", "--template=", "-b", "main", "--object-format=sha256")
    reader = GitReader(str(empty))
    assert get_head_commit(reader) is None
    assert list_branches(reader).empty and list_commits(reader).total == 0
    (empty / "hello.py").write_bytes(b"print(1)\n")
    git(empty, "add", "--all")
    git(empty, "commit", "-m", "SHA256")
    head = get_head_commit(reader)
    assert len(head.sha) == 64
    git(empty, "update-ref", "--no-deref", "HEAD", head.sha)
    assert list_branches(reader).detached
    assert compare_with_parent(reader, head.sha).statistics.added_files == 1
    with pytest.raises(GitReadError, match="仓库不可读"):
        GitReader(str(tmp_path))


def test_shallow_boundary_is_not_a_root(tmp_path, fixture_repo) -> None:
    source = Path(fixture_repo["root"]).as_uri()
    shallow = tmp_path / "shallow"
    git(tmp_path, "clone", "--depth=1", "--single-branch", "--", source, str(shallow))
    reader = GitReader(str(shallow))
    page = list_commits(reader)
    assert page.warnings and len(page.items) == 1
    assert not page.items[0].is_root and page.items[0].parent_shas == (
        fixture_repo["base"],
    )
    with pytest.raises(GitReadError) as exc:
        plan_comparison(reader, fixture_repo["target"])
    assert exc.value.code == "COMMIT_NOT_FOUND"


def test_phase_three_upgrade_preserves_project(settings: Settings) -> None:
    database = Database(settings)
    database.init_database()
    try:
        cfg = Config(Path(__file__).resolve().parents[1] / "alembic.ini")
        with database.engine.begin() as connection:
            cfg.attributes["connection"] = connection
            command.upgrade(cfg, "0001_projects")
        with database.session() as session:
            session.add(
                Project(
                    name="existing",
                    repository_path="existing",
                    normalized_path="existing",
                    status="empty",
                )
            )
            session.commit()
        migrate(database, compare=True)
        with database.session() as session:
            assert session.scalar(select(Project.name)) == "existing"
            assert (
                session.scalar(text("SELECT version_num FROM alembic_version"))
                == "0006_llm_infrastructure"
            )
    finally:
        database.close_database()


def test_diff_matches_git_and_keeps_worktree(fixture_repo) -> None:
    reader = GitReader(fixture_repo["root"])
    root = Path(fixture_repo["root"])
    index = (root / ".git" / "index").read_bytes()
    before = git(root, "--no-optional-locks", "status", "--porcelain=v1")
    result = compare_with_parent(reader, fixture_repo["target"])
    files = {item.new_path or item.old_path: item for item in result.files}
    stats = result.statistics
    assert not result.partial
    assert files["中文 文件.txt"].change_type == "renamed"
    assert (
        files["中文 文件.txt"].old_path == "old name.txt"
        and not files["中文 文件.txt"].hunks
    )
    assert files["seed-copy.txt"].change_type == "copied"
    assert files["asset.bin"].is_binary and files["asset.bin"].additions is None
    assert (
        files["new.py"].change_type == "added"
        and files["remove.txt"].change_type == "deleted"
    )
    assert (
        files["kind.txt"].change_type == "type_changed"
        and files["kind.txt"].new_mode == "120000"
    )
    assert files["mode.sh"].new_mode == "100755" and files["mode.sh"].additions == 0
    assert files["vendor"].new_mode == "160000"
    assert len(files["routine.py"].hunks) == 2
    ordinary = git(
        root,
        "diff",
        "--numstat",
        "-M50%",
        "-C50%",
        "--find-copies-harder",
        fixture_repo["base"],
        fixture_repo["target"],
    )
    counts = [line.split("\t", 2)[:2] for line in ordinary.splitlines()]
    assert stats.total_additions == sum(int(a) for a, _ in counts if a != "-")
    assert stats.total_deletions == sum(int(d) for _, d in counts if d != "-")
    assert stats.total_files == len(counts) == len(files)
    assert git(root, "rev-parse", "HEAD") == fixture_repo["target"]
    assert git(root, "--no-optional-locks", "status", "--porcelain=v1") == before
    assert (root / ".git" / "index").read_bytes() == index


def test_comparison_directions_parent_and_limits(fixture_repo) -> None:
    reader = GitReader(fixture_repo["root"], 60)
    forward = plan_comparison(
        reader, fixture_repo["target"], base_ref=fixture_repo["side"]
    )
    reverse = plan_comparison(
        reader, fixture_repo["side"], base_ref=fixture_repo["target"]
    )
    assert compare_commits(reader, forward).statistics.added_files >= 1
    assert compare_commits(reader, reverse).statistics.deleted_files >= 1
    assert (
        compare_with_parent(reader, fixture_repo["merge"]).statistics.total_files == 0
    )
    alternate = plan_comparison(reader, fixture_repo["merge"], parent_index=1)
    assert (
        alternate.base.sha == fixture_repo["side"]
        and alternate.selected_parent_index == 1
    )
    assert compare_commits(reader, alternate).statistics.total_files > 0
    initial = plan_comparison(reader, fixture_repo["base"])
    assert initial.base_kind == "empty_tree" and initial.base is None
    assert compare_commits(reader, initial).statistics.total_files == 7
    equal = plan_comparison(
        reader, fixture_repo["target"], base_ref=fixture_repo["target"]
    )
    assert compare_commits(reader, equal).statistics.total_files == 0
    partial = compare_commits(
        reader, forward, DiffLimits(max_files=5, file_bytes=64, total_bytes=64)
    )
    assert partial.partial and partial.statistics.unprocessed_files > 0
    assert any(file.truncated for file in partial.files)
    assert all(file.is_binary or file.additions is not None for file in partial.files)


def test_parser_line_numbers_and_metadata() -> None:
    patch_text = (
        "--- a/file\r\n+++ b/file\r\n@@ -1,3 +1,3 @@ section\r\n"
        " 一\r\n--old\r\n++new\r\n \r\n\\ No newline at end of file\r\n"
        "@@ -0,0 +8 @@\n+尾\n"
    )
    first, second = parse_hunks(patch_text)
    assert first.complete and first.section_header == "section"
    assert [
        (line.type, line.old_line_number, line.new_line_number) for line in first.lines
    ] == [
        ("context", 1, 1),
        ("deletion", 2, None),
        ("addition", None, 2),
        ("context", 3, 3),
        ("metadata", None, None),
    ]
    assert first.lines[1].content == "-old" and first.lines[2].content == "+new"
    assert second.old_start == 0 and second.new_count == 1
    assert not parse_hunks("@@ -1,3 +1,3 @@\n context\n")[0].complete


def test_structured_preview_limits_rows_without_changing_original_patch() -> None:
    count = HUNK_PREVIEW_LINES + 12
    original = f"@@ -0,0 +1,{count} @@\n" + "+\n" * count
    hunks, limited = preview_hunks(original)
    assert limited and not hunks[0].complete
    assert len(hunks[0].lines) == HUNK_PREVIEW_LINES
    assert hunks[0].lines[-1].new_line_number == HUNK_PREVIEW_LINES
    assert original.count("\n+") == count


def test_reader_terminates_timed_out_child(fixture_repo) -> None:
    reader = GitReader(fixture_repo["root"], timeout=1.5)
    process = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(10)"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    try:
        with patch("git.Git.execute", return_value=SimpleNamespace(proc=process)):
            with pytest.raises(GitReadError) as exc:
                reader.run("log", limit=164)
        assert exc.value.code == "GIT_OPERATION_TIMEOUT"
        assert (
            process.poll() is not None
            and process.stdout.closed
            and process.stderr.closed
        )
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()


def test_api_history_file_scope_constraints_and_cascade(
    project_client, fixture_repo
) -> None:
    client, db, project_id = project_client
    project = f"/api/v1/projects/{project_id}"
    endpoint = f"{project}/comparisons"
    brief = {"compare_mode": "parent", "target_commit": fixture_repo["target"]}
    assert (
        client.get(f"{project}/branches").json()["head_sha"] == fixture_repo["target"]
    )
    assert client.get(f"{project}/commits", params={"page_size": 1}).json()["has_more"]
    assert (
        client.get(f"{project}/commits", params={"page_size": 101}).status_code == 422
    )
    assert client.get(f"{project}/commits/3456789").status_code == 404
    assert client.get(f"{project}/commits/{fixture_repo['target']}/parents").json()[
        "parent_shas"
    ] == [fixture_repo["base"]]
    assert (
        client.post(endpoint, json=brief | {"parent_index": 99}).json()["code"]
        == "INVALID_PARENT_INDEX"
    )
    assert (
        client.post(
            endpoint,
            json={"compare_mode": "custom", "target_commit": fixture_repo["target"]},
        ).status_code
        == 422
    )
    created = client.post(endpoint, json=brief)
    assert created.status_code == 201, created.text
    comparison = created.json()
    path = f"/api/v1/comparisons/{comparison['comparison_id']}"
    assert comparison["statistics"]["renamed_files"] == 1
    assert client.get(endpoint).json()["total"] == 1
    assert (
        client.get("/api/v1/comparisons", params={"project_id": project_id}).json()[
            "items"
        ][0]
        == comparison
    )
    file = client.get(
        f"{path}/files", params={"keyword": "routine", "sort_by": "additions"}
    ).json()["items"][0]
    assert "patch_text" not in file and "hunks" not in file
    assert len(client.get(f"{path}/files/{file['id']}").json()["hunks"]) == 2
    assert (
        client.get(f"{path}/files", params={"is_binary": "true"}).json()["total"] == 1
    )
    assert (
        client.get(f"{path}/files", params={"change_type": "garbage"}).status_code
        == 422
    )
    equal = client.post(
        endpoint,
        json={
            "compare_mode": "custom",
            "base_commit": fixture_repo["target"],
            "target_commit": fixture_repo["target"],
        },
    ).json()
    assert (
        client.get(
            f"/api/v1/comparisons/{equal['comparison_id']}/files/{file['id']}"
        ).status_code
        == 404
    )
    assert (
        client.delete(path).status_code == 204 and client.get(path).status_code == 404
    )
    with db.session() as session:
        assert session.scalar(select(func.count()).select_from(ChangeFileRecord)) == 0
        assert session.scalar(select(func.count()).select_from(CommitRecord)) == 2
    assert client.delete(project).status_code == 204
    assert client.get(f"{project}/branches").status_code == 404
    with db.session() as session:
        for table in ("commits", "change_comparisons", "change_files"):
            assert session.scalar(text(f"SELECT count(*) FROM {table}")) == 0


def test_api_partial_timeout_and_atomic_rollback(
    project_client, fixture_repo, settings
) -> None:
    client, db, project_id = project_client
    endpoint = f"/api/v1/projects/{project_id}/comparisons"
    payload = ComparisonCreate(
        compare_mode="parent", target_commit=fixture_repo["target"]
    )
    settings.agentguard_max_changed_files = 1
    settings.agentguard_max_file_patch_bytes = 64
    partial = client.post(endpoint, json=payload.model_dump()).json()
    assert (
        partial["status"] == "partial"
        and partial["statistics"]["unprocessed_files"] > 0
    )
    with patch("app.services.git_history.compare_commits", side_effect=timed_out()):
        assert client.post(endpoint, json=payload.model_dump()).status_code == 504
    failed = client.get(endpoint).json()["items"][0]
    assert failed["status"] == "failed" and failed["statistics"] is None
    with pytest.raises(RuntimeError), db.session() as session:
        with patch.object(
            session, "add_all", side_effect=RuntimeError("injected after flush")
        ):
            GitHistoryService(session, settings).create(project_id, payload)
    assert client.get(endpoint).json()["total"] == 2
    with db.session() as session:
        project = GitHistoryService(session, settings).project(project_id)
        project.repository_path = str(Path(fixture_repo["root"]) / "missing")
        session.commit()
    assert client.get(f"/api/v1/projects/{project_id}/branches").status_code == 409
    assert (
        client.get(f"/api/v1/comparisons/{partial['comparison_id']}").status_code == 200
    )
