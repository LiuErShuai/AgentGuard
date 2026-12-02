import json

import pytest
from sqlalchemy import event, text
from sqlalchemy.exc import IntegrityError

from app.reports.adapters import test_totals as totals
from app.reports.service import canonical, render
from tests.knowledge_fixture import snapshot
from tests.test_approvals import approval_app as approval_app
from tests.test_approvals import call, headers, report_for
from tests.test_tasks import submit, wait_for

API = "/api/v1"


def generate(client, kind, source, **options):
    body = {"project_id": 1, "report_type": kind, "source_id": str(source), **options}
    task = call(client, "dev", "POST", API + "/reports/generate", body, 202)
    row = wait_for(client, task, "COMPLETED")
    path = API + "/reports/" + row["result"]["id"]
    return path, call(client, "dev", "GET", path + "/content")


def test_formats_escape_text_and_preserve_unknown_test_rates():
    body = {
        "title": "<tag>示例</tag>",
        "scope": {"source": "<tag>"},
        "limitations": [],
        "sections": [{"kind": "test_execution", "data": {"status": "NOT_RUN"}}],
    }
    raw = canonical(body)
    assert json.loads(render(raw, "json")) == body
    assert b"NOT_RUN" in render(raw, "markdown")
    html = render(raw, "html").decode()
    assert "&lt;tag&gt;" in html and "<tag>" not in html
    assert "Content-Security-Policy" in html
    assert totals([{"status": "NOT_RUN"}])["pass_rate"] is None
    assert (
        totals([{"status": "PASSED"}, {"status": "ERROR"}, {"status": "SKIPPED"}])[
            "pass_rate"
        ]
        == 50
    )
    assert totals([])["execution_coverage"] is None


def test_unified_reports_versions_exports_and_access(approval_app, tmp_path):
    client = approval_app
    client.app.state.settings.agentguard_report_output_dir = tmp_path / "reports"
    assessment, risk = report_for(client, tmp_path / "repo", "HIGH")
    comp = assessment["comparison_id"]
    before = snapshot(tmp_path / "repo")
    planned = submit(
        client,
        "TEST_PLAN_GENERATION",
        {"comparison_id": comp, "assessment_id": assessment["id"]},
    )
    plan = wait_for(client, planned, "COMPLETED")["result"]["id"]

    test_path, tested = generate(client, "TEST_EXECUTION", plan)
    assert tested["metadata"]["completeness"] == "PARTIAL"
    tests = tested["snapshot"]["sections"][0]
    assert tests["data"]["statistics"]["pass_rate"] is None
    assert tests["status"] == "NOT_RUN"
    assert tests["data"]["execution_id"] is None
    assert call(client, "dev", "GET", test_path + "/artifacts")["items"] == []

    path, first = generate(
        client,
        "COMPREHENSIVE_ANALYSIS",
        comp,
        risk_report_id=risk["id"],
        test_plan_id=plan,
    )
    assert first["snapshot"]["scope"]["target_commit"] == assessment["commit_sha"]
    sections = {item["kind"]: item for item in first["snapshot"]["sections"]}
    assert sections["risk"]["data"]["score"] == assessment["score"]
    assert sections["test_execution"]["status"] == "NOT_RUN"
    assert sections["approval"]["status"] == "UNAVAILABLE"
    approval = call(
        client,
        "dev",
        "POST",
        API + "/approvals",
        {"report_id": risk["id"], "reviewers": ["a"]},
        201,
    )
    second_path, second = generate(
        client,
        "COMPREHENSIVE_ANALYSIS",
        comp,
        risk_report_id=risk["id"],
        test_plan_id=plan,
        approval_id=approval["id"],
    )
    latest = {item["kind"]: item for item in second["snapshot"]["sections"]}
    assert latest["approval"]["data"]["source_report_id"] == risk["id"]
    assert latest["approval"]["data"]["report_hash"] == approval["report_hash"]
    assert second["snapshot"]["report_version"] == 2
    assert second["metadata"]["version"] == 2 and first["metadata"]["version"] == 1
    assert (
        call(client, "dev", "GET", path + "/versions")["items"][0]["id"]
        == second["metadata"]["id"]
    )
    assert call(client, "dev", "GET", path + "/content") == first
    for format in ("json", "markdown", "html"):
        task = call(
            client, "dev", "POST", second_path + "/export", {"format": format}, 202
        )
        wait_for(client, task, "COMPLETED")
        response = client.get(
            second_path + "/download", params={"format": format}, headers=headers("dev")
        )
        assert (
            response.status_code == 200
            and "nosniff" in response.headers["X-Content-Type-Options"]
        )
        assert b"NOT_RUN" in response.content
        if format == "json":
            assert response.json() == second["snapshot"]
    assert len(call(client, "dev", "GET", second_path + "/artifacts")["items"]) == 3
    file = tmp_path / "reports" / "1" / second["metadata"]["id"] / "report.html"
    file.write_bytes(b"changed")
    assert (
        client.get(
            second_path + "/download?format=html", headers=headers("dev")
        ).status_code
        == 409
    )
    assert (
        client.get(
            second_path + "/download?format=../../outside", headers=headers("dev")
        ).status_code
        == 422
    )
    assert (
        client.get(
            second_path + "/content",
            headers={**headers("dev"), "X-AgentGuard-Workflow-Owner": "b" * 64},
        ).status_code
        == 404
    )
    call(client, "other", "GET", second_path + "/content", expected=404)
    call(client, "other", "GET", API + "/projects/1/dashboard", expected=403)
    statements = []
    engine = client.app.state.database.engine

    def capture(_conn, _cursor, statement, _parameters, _context, _many):
        if "report_catalog" in statement and statement.lstrip().upper().startswith(
            "SELECT"
        ):
            statements.append(statement)

    event.listen(engine, "before_cursor_execute", capture)
    try:
        listing = call(client, "dev", "GET", API + "/reports?query=" + str(comp))
        versions = call(client, "dev", "GET", path + "/versions")
    finally:
        event.remove(engine, "before_cursor_execute", capture)
    assert len(versions["items"]) == 2
    assert len(statements) == 4
    assert all("report_catalog.snapshot" not in stmt for stmt in statements)
    assert listing["total"] >= 2
    stats = call(client, "dev", "GET", API + "/projects/1/dashboard")
    assert stats["comparisons"] == 1 and stats["tests"]["pass_rate"] is None
    assert stats["risks"]["latest"]["score"] == assessment["score"]
    assert stats["tests"]["states"]["NOT_RUN"] > 0
    activity = call(client, "dev", "GET", API + "/dashboard/activities")
    assert {"comparison", "risk", "report"} <= {
        item["kind"] for item in activity["items"]
    }
    other_comp = call(
        client,
        "dev",
        "POST",
        "/api/v1/projects/1/comparisons",
        {"compare_mode": "parent", "target_commit": assessment["commit_sha"]},
        201,
    )
    assert other_comp["comparison_id"] != comp
    wrong = call(
        client,
        "dev",
        "POST",
        API + "/reports/generate",
        {
            "project_id": 1,
            "report_type": "COMPREHENSIVE_ANALYSIS",
            "source_id": str(other_comp["comparison_id"]),
            "risk_report_id": risk["id"],
        },
        202,
    )
    assert wait_for(client, wrong, "BLOCKED")["error_code"] == "REPORT_SOURCE_SCOPE"
    with client.app.state.database.session() as session, pytest.raises(IntegrityError):
        session.execute(text("UPDATE report_catalog SET snapshot='corrupt'"))
    assert snapshot(tmp_path / "repo") == before
