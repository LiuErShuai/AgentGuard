from datetime import timedelta
from types import SimpleNamespace

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.core.exceptions import AppError
from app.models.approval import ApprovalRequest
from app.models.project import utc_now
from app.remediation import patches, verification
from app.remediation.schemas import Edit
from app.remediation.verification import compare
from tests.knowledge_fixture import ORDER, ORDER_PATH, snapshot
from tests.test_approvals import (
    APPROVAL,
    call,
    report_for,
    wait_checkpoint,
)
from tests.test_approvals import approval_app as approval_app
from tests.test_tasks import submit, wait_for

ROOT = "/api/v1/remediations"
BASE = ORDER.replace('"amount": amount', '"amount": amount * 2')


def diff(amount):
    return patches.from_edits(
        [
            Edit(
                file=ORDER_PATH,
                start_line=6,
                end_line=6,
                replacement='            "amount": ' + amount,
            ),
        ],
        {ORDER_PATH: BASE},
    )


def approve(client, approval):
    path = APPROVAL + "/" + approval["id"]
    wait_checkpoint(client, approval["id"], "PAUSED")
    for user in ["a", "b"][: approval["policy"]["required_approvals"]]:
        result = call(
            client, user, "POST", path + "/decisions", {"decision": "APPROVE"}
        )
    assert result["status"] == "APPROVED"
    assert (
        call(client, "dev", "POST", path + "/resume")["checkpoint_status"] == "RESUMED"
    )


def start(client, repo):
    _, report = report_for(client, repo)
    approval = call(
        client,
        "dev",
        "POST",
        APPROVAL,
        {"report_id": report["id"], "reviewers": ["a", "b"]},
        201,
    )
    approve(client, approval)
    detail = call(client, "dev", "GET", APPROVAL + "/" + approval["id"])
    item = next(
        item
        for item in detail["snapshot"]["findings"]
        if ORDER_PATH in item["affected_files"]
    )
    request = {
        "report_id": report["id"],
        "approval_id": approval["id"],
        "finding_ids": [item["finding_id"]],
    }
    row = call(client, "dev", "POST", ROOT, request, 201)
    assert call(client, "dev", "POST", ROOT, request, 201)["id"] == row["id"]
    assert row["source"]["files"] == [ORDER_PATH]
    return ROOT + "/" + row["id"]


def gate(client, path, stage):
    approval = call(
        client,
        "dev",
        "POST",
        path + "/approvals",
        {"stage": stage, "reviewers": ["a", "b"]},
    )
    approve(client, approval)
    return approval


def review(client, path, profiles):
    call(
        client,
        "dev",
        "POST",
        path + "/patches/review",
        {"summary": "Reviewed exact diff", "disposition": "REVIEW_REQUIRED"},
    )
    call(client, "dev", "POST", path + "/test-plans", {"profiles": profiles})


def test_patch_parser_rejects_scope_tamper_and_new_capabilities():
    original = {ORDER_PATH: BASE}
    valid = diff("amount")
    result = patches.parse(valid, original, 1, 10)
    assert result[ORDER_PATH].result == ORDER
    for bad in [
        diff("eval(amount)"),
        valid.replace(ORDER_PATH, "../escape.py"),
        valid.replace(ORDER_PATH, ".ssh/id_rsa.py"),
        valid.replace(ORDER_PATH, "unapproved.py"),
        valid.replace("amount * 2", "unexpected preimage"),
        valid.replace("+++ b/", "+++ a/"),
        valid.replace("diff --git", "Binary files"),
        diff("amount ("),
    ]:
        with pytest.raises(AppError, match=".+"):
            patches.parse(bad, original, 1, 10)
    with pytest.raises(AppError):
        patches.parse(valid, original, 1, 1)
    assert (
        compare(original, {ORDER_PATH: ORDER})[ORDER_PATH]["changed_public_signatures"]
        == []
    )


def test_approved_patch_applies_in_isolation_and_reports_static_results(
    approval_app, tmp_path
):
    client = approval_app
    service = client.app.state.remediation
    service.settings.agentguard_remediation_workspace_dir = tmp_path / "work"
    path = start(client, tmp_path / "repo")
    original = snapshot(tmp_path / "repo")
    call(client, "dev", "POST", path + "/plans")
    call(client, "dev", "POST", path + "/patches", {"diff": diff("amount")}, 409)
    gate(client, path, "PLAN")
    asset = call(client, "dev", "POST", path + "/patches", {"diff": diff("amount")})
    review(client, path, ["PYTHON_TEST"])
    stale = gate(client, path, "PATCH")
    reviewed = call(client, "a", "GET", path + "/approvals/" + stale["id"])
    assert reviewed["assets"]["PATCH"]["diff"] == diff("amount")
    assert reviewed["binding"]["patch_hash"] == asset["digest"]
    assert "EXECUTE_TESTS" not in reviewed["binding"]["allowed_operations"]
    call(client, "other", "GET", path + "/approvals/" + stale["id"], expected=404)
    call(
        client,
        "dev",
        "POST",
        path + "/test-plans",
        {"profiles": ["PYTHON_TEST", "PYTHON_LINT"]},
    )
    call(client, "dev", "POST", path + "/apply", expected=409)
    approved = gate(client, path, "PATCH")
    assert approved["id"] != stale["id"]
    call(client, "dev", "POST", path + "/patches", {"diff": diff("amount + 0")})
    call(client, "dev", "POST", path + "/apply", expected=409)
    review(client, path, ["PYTHON_TEST", "PYTHON_LINT"])
    gate(client, path, "PATCH")
    assert (
        call(client, "dev", "GET", path + "/versions/PATCH")["items"][0]["version"] == 2
    )
    resource = {"resource_id": path.rsplit("/", 1)[-1]}
    validation = submit(client, "PATCH_VALIDATION", resource)
    assert (
        wait_for(client, validation, "COMPLETED")["result"]["business_status"]
        == "VALIDATED"
    )
    call(client, "other", "POST", path + "/executions", expected=404)
    work = call(client, "dev", "POST", path + "/apply")
    assert call(client, "dev", "POST", path + "/apply")["id"] == work["id"]
    checkout = service.workspace_path(work["payload"]["workspace_id"]) / "checkout"
    assert (checkout / ORDER_PATH).read_bytes() == ORDER.replace(
        '"amount": amount', '"amount": amount + 0'
    ).encode()
    (checkout / ORDER_PATH).write_bytes(b"# drift\n")
    call(client, "dev", "POST", path + "/executions", expected=409)
    call(client, "dev", "POST", path + "/reassess", expected=409)
    (checkout / ORDER_PATH).write_bytes(
        ORDER.replace('"amount": amount', '"amount": amount + 0').encode()
    )
    reassessment = submit(client, "RISK_REASSESSMENT", resource)
    completed = wait_for(client, reassessment, "PARTIAL")
    report = call(client, "dev", "POST", path + "/reassess")
    assert completed["result"]["id"] == report["id"]
    report_task = call(
        client,
        "dev",
        "POST",
        "/api/v1/reports/generate",
        {
            "project_id": 1,
            "report_type": "REMEDIATION_VERIFICATION",
            "source_id": report["id"],
        },
        202,
    )
    report_link = wait_for(client, report_task, "COMPLETED")["result"]["id"]
    unified = call(client, "dev", "GET", "/api/v1/reports/" + report_link + "/content")
    assert (
        unified["snapshot"]["sections"][0]["data"]["verification"] == report["payload"]
    )
    assert report["payload"]["findings"][0]["resolution"] == "UNKNOWN"
    assert report["payload"]["status"] == "PARTIALLY_VERIFIED"
    execution = call(client, "dev", "POST", path + "/executions")
    assert (
        execution["payload"]
        == report["payload"]["execution"]
        == {
            "status": "NOT_RUN",
            "reason": "LOCAL_STATIC_ONLY",
            "results": [],
        }
    )
    assert call(client, "dev", "POST", path + "/executions")["id"] == execution["id"]
    risk = report["payload"]["risk_comparison"]
    assert risk["scope"] == "PATCH_FILES_WITH_HISTORICAL_BASELINE"
    assert len(risk["after"]["rules"]) == 6
    assert risk["after"]["statistics"]["total"] >= 0
    for format in ["json", "markdown", "html"]:
        from tests.test_approvals import headers

        response = client.get(
            f"{path}/reports/{report['id']}/download?format={format}",
            headers=headers("dev"),
        )
        assert response.status_code == 200 and "NOT_RUN" in response.text
        assert "attachment" in response.headers["Content-Disposition"]
    call(client, "dev", "POST", path + "/finish", expected=409)
    gate(client, path, "FINAL")
    result = call(client, "dev", "POST", path + "/finish")
    assert (
        result["status"] == "FINAL_APPROVED"
        and result["versions"]["REPORT"]["payload"]["status"] == "PARTIALLY_VERIFIED"
    )
    with service.database.session() as session, pytest.raises(IntegrityError):
        session.execute(
            text("UPDATE remediation_versions SET text='tampered' WHERE kind='PATCH'")
        )
    assert snapshot(tmp_path / "repo") == original


def test_expired_grant_and_rollback(approval_app, tmp_path):
    client = approval_app
    service = client.app.state.remediation
    service.settings.agentguard_remediation_workspace_dir = tmp_path / "work"
    path = start(client, tmp_path / "repo")
    call(client, "dev", "POST", path + "/plans")
    grant = gate(client, path, "PLAN")
    with service.database.session() as session:
        row = session.get(ApprovalRequest, grant["id"])
        row.expires_at = utc_now() - timedelta(minutes=1)
        session.commit()
    call(client, "dev", "POST", path + "/patches", {"diff": diff("amount")}, 409)
    assert gate(client, path, "PLAN")["id"] != grant["id"]
    call(client, "dev", "POST", path + "/patches", {"diff": diff("amount")})
    review(client, path, ["PYTHON_TEST"])
    patched = gate(client, path, "PATCH")
    assert (
        call(client, "dev", "DELETE", path + "/approvals/PATCH")["approvals"].get(
            "PATCH"
        )
        is None
    )
    assert (
        call(client, "dev", "GET", APPROVAL + "/" + patched["id"])["status"]
        == "CANCELLED"
    )
    call(client, "dev", "POST", path + "/apply", expected=409)
    assert gate(client, path, "PATCH")["id"] != patched["id"]
    work = call(client, "dev", "POST", path + "/apply")
    root = service.workspace_path(work["payload"]["workspace_id"])
    assert root.exists()
    assert call(client, "dev", "POST", path + "/cancel")["status"] == "CANCELLED"
    assert not root.exists()
    call(client, "dev", "POST", path + "/executions", expected=409)


def test_verification_preserves_blockers_and_rejects_new_critical_findings():
    row = SimpleNamespace(
        id="test", commit_sha="a" * 40, report_id="risk", source={"findings": []}
    )
    patch = SimpleNamespace(digest="d" * 64)
    assert (
        verification.report(row, patch, {"status": "PASSED"}, {}, None)["status"]
        == "PARTIALLY_VERIFIED"
    )
    risk = {"new_critical_findings": ["risk_critical"], "after": {"findings": []}}
    assert (
        verification.report(row, patch, {"status": "PASSED"}, {}, risk)["status"]
        == "FAILED"
    )
