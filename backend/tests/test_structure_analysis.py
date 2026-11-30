import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import pytest
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import func, select, text

from alembic import command
from app.analyzer.analysis import analyze_file_versions
from app.analyzer.comparator import compare_symbols
from app.analyzer.isolation import run_isolated
from app.analyzer.registry import analyze_source
from app.analyzer.source_loader import decode_source, load_source
from app.analyzer.types import AnalysisError, Limits
from app.core.config import Settings
from app.core.database import Database
from app.git.reader import GitReader
from app.models.git_history import ComparisonRecord
from app.models.project import Project, utc_now
from app.models.structure import CodeSymbolRecord, SymbolChangeRecord
from tests.git_fixture import git
from tests.structure_fixture import BASE, TARGET, build, snapshot
from tests.test_projects import migrate


@pytest.fixture(scope="module")
def fixture(tmp_path_factory):
    return build(tmp_path_factory.mktemp("ast") / "中文 测试仓库")


def symbols(source: str, path: str = "test.py"):
    return analyze_source(source, path)


@pytest.mark.parametrize("source", ["", "# only a comment\n", "def valid(): return 1"])
def test_parse_valid(source):
    assert symbols(source)[0].symbol_type == "module"


@pytest.mark.parametrize(
    ("source", "limits", "code"),
    [
        ("def invalid(:", Limits(), "AST_PARSE_FAILED"),
        (
            "type T = int" if sys.version_info < (3, 12) else "def incomplete(:",
            Limits(),
            "AST_PARSE_FAILED",
        ),
        ("a = 1\nb = 2", Limits(max_nodes=3), "AST_LIMIT_EXCEEDED"),
        ("a = 1 + (2 * 3)", Limits(max_depth=3), "AST_LIMIT_EXCEEDED"),
        ("a = 1\nb = 2", Limits(max_records=1), "AST_LIMIT_EXCEEDED"),
    ],
)
def test_parse_failure_and_limits(source, limits, code):
    with pytest.raises(AnalysisError) as error:
        analyze_source(source, "x.py", limits)
    assert error.value.code == code


def test_tree_and_signature_and_reference_facts():
    source = """
import os, re as rx
if flag:
    from ..pkg import item, thing as alias
try:
    from pkg import *
except ImportError:
    pass
a, b = 1, 2
class Obj(outer.Base):
    attr: int = 2
    @classmethod
    def make(cls): return cls()
    @staticmethod
    def run(x: int, /, y: int = 1, *args, ok=True, **kw) -> str:
        from . import helper
        return helper(x, *args, ok=ok, **kw)
    @property
    def prop(self): return self.attr
    async def send(self): return super().send()
    def __init__(self): pass
    @alias
    def decorated(self): return factory().execute()
    class Inner: pass
async def top():
    def nested(): return mod.utils.work()
    return nested()
if flag:
    def top(): pass
"""
    result = symbols(source)
    by_name = {item.qualified_name: item for item in result}
    assert {item.symbol_type for item in result} >= {
        "module",
        "variable",
        "class",
        "class_attribute",
        "method",
        "async_method",
        "function",
        "async_function",
        "nested_function",
    }
    assert len({item.symbol_key for item in result}) == len(result)
    assert len([item for item in result if item.name == "top" and item.duplicate]) == 2
    assert by_name["Obj"].bases == ["outer.Base"]
    assert by_name["Obj.Inner"].parent_symbol_key == by_name["Obj"].symbol_key
    assert by_name["Obj.make"].method_kind == "classmethod"
    assert by_name["Obj.run"].method_kind == "staticmethod"
    assert by_name["Obj.prop"].method_kind == "property"
    assert by_name["Obj.__init__"].method_kind == "constructor"
    assert by_name["Obj.decorated"].method_kind == "unresolved"
    sig = by_name["Obj.run"].signature
    assert [param["kind"] for param in sig["parameters"]] == [
        "positional_only",
        "positional_or_keyword",
        "var_positional",
        "keyword_only",
        "var_keyword",
    ]
    assert sig["returns"] == "str" and sig["parameters"][1]["default"] == "1"
    assert any(
        item["relative_level"] == 2 and item["conditional"]
        for item in result[0].imports
    )
    assert any(item["is_wildcard"] for item in result[0].imports)
    assert by_name["Obj.run"].imports[0]["relative_level"] == 1
    call = by_name["Obj.run"].calls[0]
    assert (
        call["has_star_args"]
        and call["has_star_kwargs"]
        and call["keyword_argument_names"] == ["ok"]
    )
    assert by_name["Obj.send"].calls[0]["call_type"] == "dynamic"
    assert by_name["Obj.decorated"].calls[0]["resolution_status"] == "unresolved"
    assert by_name["top.nested"].calls[0]["call_type"] == "attribute"


def test_comparison_changes_and_line_evidence():
    result = analyze_file_versions(
        {"source": BASE, "path": "old.py"},
        {"source": TARGET, "path": "new.py"},
        patch=(
            "@@ -4 +4 @@\n-    def create_order(self, data):\n"
            "+    def create_order(self, data, user_id: int):\n"
        ),
        renamed_file=True,
        truncated=True,
    )
    changes = {item["new_key"]: item for item in result["changes"]}
    by_name = {
        item["name"]: changes[item["symbol_key"]] for item in result["target_symbols"]
    }
    method = by_name["create_order"]
    assert method["matching_method"] == "git_renamed_path"
    assert method["details"]["added_parameters"][0]["name"] == "user_id"
    assert method["details"]["body_changed"]
    assert any(
        item["callee_name"] == "calculate_total"
        for item in method["details"]["added_calls"]
    )
    assert {(item["side"], item["line_number"]) for item in method["evidence"]} == {
        ("base", 4),
        ("target", 4),
    }
    assert all(item["parent_symbol_keys"] for item in method["evidence"])
    assert by_name["cancel_order"]["change_type"] == "added"
    assert (
        by_name["OrderService"]["details"]["added_children"][0]["name"]
        == "cancel_order"
    )
    assert (
        by_name["new"]["details"]["added_imports"][0]["imported_name"]
        == "calculate_total"
    )
    assert result["evidence_truncated"]


def test_formatting_rename_and_partial():
    original = symbols("def old(a):\n    return a + 2\n")
    moved = symbols("# comment\n\ndef old(a):return a+2\n")
    assert original[1].structure_hash == moved[1].structure_hash
    assert {item.change_type for item in compare_symbols(original, moved)} == {
        "unchanged",
        "moved",
    }
    assert [
        item
        for item in compare_symbols(original, symbols("def new(a): return a+2"))
        if item.change_type == "renamed"
    ][0].matching_confidence == "candidate"
    partial = analyze_file_versions(
        {"source": BASE, "path": "x.py"}, {"source": "def x(:", "path": "x.py"}
    )
    assert partial["status"] == "partial"
    assert {item["change_type"] for item in partial["changes"]} == {"unknown"}
    created = analyze_file_versions({}, {"source": BASE, "path": "x.py"})
    removed = analyze_file_versions({"source": BASE, "path": "x.py"}, {})
    assert {item["change_type"] for item in created["changes"]} == {"added"}
    assert {item["change_type"] for item in removed["changes"]} == {"deleted"}


def test_signature_order_defaults_annotations_decorators_and_bases():
    old = symbols(
        "class C(A):\n @property\n"
        " def f(self, x: int = 1, y=2, dropped=3)->int: return x"
    )
    new = symbols(
        "class C(B):\n @classmethod\n async def f(self, y=2, x: str = 4)->str: return y"
    )
    changes = compare_symbols(old, new)
    method = next(item for item in changes if item.symbol_type == "async_method")
    assert method.details["signature_changed"] and method.details["returns_changed"]
    assert method.details["async_changed"] and method.details["decorators_changed"]
    assert method.details["parameter_order_changed"]
    assert method.details["removed_parameters"][0]["name"] == "dropped"
    changed = next(
        item for item in method.details["modified_parameters"] if item["name"] == "x"
    )
    assert {"default", "annotation", "order"}.issubset(changed["fields"])
    assert next(item for item in changes if item.symbol_type == "class").details[
        "inheritance_changed"
    ]


def test_identical_versions_and_added_removed_definitions():
    before = symbols(
        "import old\ndef gone(): pass\nclass Gone: pass\n"
        "class Kept:\n def removed(self): self.close()\n"
        "def update(): return old.get()\n"
    )
    after = symbols(
        "import newer\ndef added(): return 1\nclass Added: pass\n"
        "class Kept: pass\ndef update(): return newer.get()\n"
    )
    assert {row.change_type for row in compare_symbols(before, before)} == {"unchanged"}
    changed = {
        (row.symbol_type, row.change_type) for row in compare_symbols(before, after)
    }
    assert changed >= {
        ("class", "added"),
        ("class", "deleted"),
        ("method", "deleted"),
        ("function", "added"),
        ("function", "deleted"),
        ("function", "modified"),
    }
    updates = compare_symbols(before, after)
    method = next(row for row in updates if row.symbol_type == "method")
    assert method.details["removed_calls"][0]["callee_expression"] == "self.close"
    module = next(row for row in updates if row.symbol_type == "module")
    assert module.details["removed_imports"][0]["module"] == "old"


def test_blob_loader_and_encodings(fixture):
    reader = GitReader(fixture["root"])
    assert "return data" in load_source(
        reader, fixture["base"], fixture["name"], None, 5000
    )
    assert "calculate_total(data)" in load_source(
        reader, fixture["target"], fixture["name"], None, 5000
    )
    assert "typed()" in load_source(reader, fixture["target"], "新 名.pyi", None, 5000)
    assert "café" in load_source(reader, fixture["target"], "latin.py", None, 5000)
    assert "gone" in load_source(reader, fixture["base"], "gone.py", None, 5000)
    for path, blob, limit, code in [
        ("gone.py", None, 5000, "SOURCE_BLOB_NOT_FOUND"),
        (fixture["name"], "0" * 40, 5000, "SOURCE_BLOB_NOT_FOUND"),
        (fixture["name"], None, 1, "AST_LIMIT_EXCEEDED"),
        ("data.py", None, 5000, "UNSUPPORTED_LANGUAGE"),
        ("readme.txt", None, 5000, "UNSUPPORTED_LANGUAGE"),
    ]:
        with pytest.raises(AnalysisError) as error:
            load_source(reader, fixture["target"], path, blob, limit)
        assert error.value.code == code
    assert decode_source(b"\xef\xbb\xbf# comment\r\n").startswith("#")
    with pytest.raises(AnalysisError) as error:
        decode_source(b"# coding: utf-8\n\xff")
    assert error.value.code == "SOURCE_DECODE_FAILED"


def test_isolation_timeout_kills_child():
    real_popen = subprocess.Popen
    children = []

    def capture(*args, **kwargs):
        child = real_popen(*args, **kwargs)
        children.append(child)
        return child

    with (
        patch("subprocess.Popen", side_effect=capture),
        pytest.raises(AnalysisError) as error,
    ):
        run_isolated(
            {"base": {}, "target": {"source": BASE, "path": "x.py"}, "limits": {}},
            0.001,
        )
    assert error.value.code == "AST_ANALYSIS_TIMEOUT"
    assert len(children) == 1 and children[0].poll() is not None


def test_api_persist_partial_reuse_scope_and_safety(
    client: TestClient, settings: Settings, fixture
):
    database = Database(settings)
    try:
        migrate(database, compare=True)
        api = "/api/v1"
        project = client.post(
            api + "/projects",
            json={"name": "orders", "repository_path": fixture["root"]},
        ).json()
        comp = client.post(
            f"{api}/projects/{project['id']}/comparisons",
            json={"compare_mode": "parent", "target_commit": fixture["target"]},
        ).json()
        prefix = f"{api}/comparisons/{comp['comparison_id']}"
        assert (
            client.get(prefix + "/structure-availability").json()["supported_files"]
            >= 3
        )
        created = client.post(prefix + "/structure-analyses")
        assert created.status_code == 201, created.text
        result = created.json()
        assert result["status"] == "partial"
        assert result["statistics"]["signature_changed_symbols"] == 1
        assert result["statistics"]["unsupported_files"] >= 2
        path = f"{api}/structure-analyses/{result['id']}"
        files = client.get(path + "/files").json()["items"]
        assert (
            next(row for row in files if row["new_path"] == "broken.py")["status"]
            == "partial"
        )
        order = next(row for row in files if row["new_path"] == fixture["name"])
        assert client.get(path + f"/files/{order['file_id']}").json() == order
        query = {"file_id": order["file_id"], "keyword": "create_order"}
        change = client.get(path + "/changes", params=query).json()["items"][0]
        detail = client.get(path + f"/changes/{change['id']}").json()
        assert detail["details"]["added_parameters"][0]["name"] == "user_id"
        assert client.get(path + f"/symbols/{detail['new_symbol']['id']}").json()[
            "signature"
        ]
        for label, field in (("imports", "imported_name"), ("calls", "callee_name")):
            params = {"file_id": order["file_id"], "side": "target"}
            rows = client.get(path + f"/{label}", params=params).json()["items"]
            assert any(row[field] == "calculate_total" for row in rows)
        assert (
            client.get(path + "/symbols", params={"file_id": 99999}).status_code == 404
        )
        assert client.get(path + "/files", params={"page_size": 101}).status_code == 422
        assert client.get(path + "/changes/99999").status_code == 404
        with database.session() as session:
            count = session.scalar(select(func.count()).select_from(CodeSymbolRecord))
        again = client.post(prefix + "/structure-analyses").json()
        assert again["id"] != result["id"]
        with database.session() as session:
            assert (
                session.scalar(select(func.count()).select_from(CodeSymbolRecord))
                == count
            )
        assert (
            client.get(prefix + "/structure-analyses", params={"page_size": 1}).json()[
                "total"
            ]
            == 2
        )
        assert client.delete(path).status_code == 204
        assert client.get(path).status_code == 404
        remaining = f"{api}/structure-analyses/{again['id']}"
        assert client.get(remaining + f"/changes/{change['id']}").status_code == 404
        assert client.get(remaining + "/symbols").json()["total"] > 0
        assert client.delete(prefix).status_code == 204
        assert client.get(remaining).status_code == 404
        with database.session() as session:
            assert (
                session.scalar(select(func.count()).select_from(SymbolChangeRecord))
                == 0
            )
        root = Path(fixture["root"])
        assert not (root / "EXECUTED").exists()
        assert fixture["snapshot"] == snapshot(root)
        assert not (root / "__pycache__").exists()
    finally:
        database.close_database()


def test_upgrade_preserves_existing_comparison(settings: Settings):
    database = Database(settings)
    try:
        database.init_database()
        cfg = Config(Path(__file__).resolve().parents[1] / "alembic.ini")
        with database.engine.begin() as connection:
            cfg.attributes["connection"] = connection
            command.upgrade(cfg, "0002_git_history")
        with database.session() as session:
            project = Project(
                name="previous",
                repository_path="previous",
                normalized_path="previous",
                status="active",
            )
            session.add(project)
            session.flush()
            session.add(
                ComparisonRecord(
                    project_id=project.id,
                    target_commit_sha="a" * 40,
                    base_kind="empty_tree",
                    compare_mode="parent",
                    status="completed",
                    statistics={},
                    analysis_options={},
                    warnings=[],
                    completed_at=utc_now(),
                )
            )
            session.commit()
        migrate(database, compare=True)
        with database.session() as session:
            assert session.scalar(select(Project.name)) == "previous"
            assert (
                session.scalar(select(ComparisonRecord.target_commit_sha)) == "a" * 40
            )
            assert (
                session.scalar(text("SELECT version_num FROM alembic_version"))
                == "0006_llm_infrastructure"
            )
    finally:
        database.close_database()


def test_initial_commit_failure_and_identical_compared_commits(
    client: TestClient, settings: Settings, tmp_path: Path
):
    root = tmp_path / "initial"
    root.mkdir()
    git(root, "init", "--template=", "-b", "main")
    (root / "bad.py").write_bytes(b"def malformed(:\n")
    git(root, "add", "--all")
    git(root, "commit", "-m", "initial")
    head = git(root, "rev-parse", "HEAD")
    database = Database(settings)
    try:
        migrate(database)
        project = client.post(
            "/api/v1/projects", json={"name": "initial", "repository_path": str(root)}
        ).json()
        endpoint = f"/api/v1/projects/{project['id']}/comparisons"
        parent = client.post(
            endpoint, json={"compare_mode": "parent", "target_commit": head}
        ).json()
        failed = client.post(
            f"/api/v1/comparisons/{parent['comparison_id']}/structure-analyses"
        ).json()
        assert failed["base_commit_sha"] is None and failed["status"] == "failed"
        assert failed["statistics"]["failed_files"] == 1
        failed_id = failed["id"]
        file = client.get(f"/api/v1/structure-analyses/{failed_id}/files").json()[
            "items"
        ][0]
        assert file["base_status"] == "absent"
        assert file["diagnostics"][0]["code"] == "AST_PARSE_FAILED"
        assert str(root) not in file["diagnostics"][0]["message"]
        same = client.post(
            endpoint,
            json={"compare_mode": "custom", "base_commit": head, "target_commit": head},
        ).json()
        unchanged = client.post(
            f"/api/v1/comparisons/{same['comparison_id']}/structure-analyses"
        ).json()
        assert unchanged["status"] == "completed"
        assert unchanged["statistics"]["total_changed_files"] == 0
    finally:
        database.close_database()
