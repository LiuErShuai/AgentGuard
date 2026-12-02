from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from time import monotonic, sleep

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError

from app.application import create_app
from app.approvals.audit import verify_chain
from app.approvals.schemas import PolicyInput, Principal
from app.core.database import Database
from app.models.approval import ApprovalAudit, ApprovalRequest
from app.models.project import utc_now
from app.models.risk import RiskAssessmentRecord
from tests.knowledge_fixture import build
from tests.test_projects import migrate
from tests.test_risk_engine import create_comparison, save_workflow

API = "/api/v1"
APPROVAL = API + "/approvals"
ROSTER = {
    "owner": ["ADMIN", "PROJECT_OWNER"],
    "a": ["SECURITY_REVIEWER"],
    "b": ["APPROVER"],
    "c": ["SECURITY_REVIEWER"],
    "dev": ["DEVELOPER"],
    "read": ["AUDITOR"],
    "other": ["ADMIN"],
}


def test_default_policy_and_reserved_identity(approval_app):
    service = approval_app.app.state.approvals
    with service.database.session() as session:
        reviewed = service.policies.options(session, 1, "LOW", "REVIEW_RESULT")
        operation = service.policies.options(
            session, 1, "LOW", "AUTHORIZE_FUTURE_VALIDATION"
        )
        assert reviewed["auto"] and not operation["auto"]
        assert (
            service.policies.options(session, 1, "MEDIUM", "REVIEW_RESULT")[
                "required_approvals"
            ]
            == 1
        )
        assert not service.policies.options(session, 1, "UNKNOWN", "REVIEW_RESULT")[
            "auto"
        ]
    with pytest.raises(ValidationError):
        PolicyInput(
            project_id=1,
            name="Invalid",
            risk="CRITICAL",
            mode="QUORUM",
            required_approvals=1,
            reviewer_roles=["APPROVER"],
        )
    with pytest.raises(ValidationError):
        Principal(user_id="system", token_hash="a" * 64, projects={1: ["REVIEWER"]})


def token(user):
    return sha256(("approval fixture " + user).encode()).hexdigest()


def headers(user):
    return {
        "Authorization": "Bearer " + token(user),
        "X-AgentGuard-Workflow-Owner": "a" * 64,
    }


def call(client, user, method, path, payload=None, expected=200):
    response = client.request(method, path, headers=headers(user), json=payload)
    assert response.status_code == expected, response.text
    return response.json()


@pytest.fixture
def approval_app(settings, tmp_path):
    settings.agentguard_chroma_dir = tmp_path / "chroma"
    settings.agentguard_approval_principals = [
        Principal(
            user_id=name,
            token_hash=sha256(token(name).encode()).hexdigest(),
            projects={2 if name == "other" else 1: roles},
        )
        for name, roles in ROSTER.items()
    ]
    database = Database(settings)
    try:
        database.init_database()
        migrate(database, compare=True)
    finally:
        database.close_database()
    with TestClient(create_app(settings)) as client:
        yield client


def report_for(client, root, severity="CRITICAL", independent=True):
    fixture = build(root)
    project = client.post(
        API + "/projects",
        json={"name": "Synthetic review fixture", "repository_path": fixture["root"]},
    ).json()["id"]
    ids = create_comparison(client, project, fixture["target"])
    run = save_workflow(client, project, fixture["target"], ids)
    evaluated = client.post(
        API + "/risk-assessments", headers=headers("dev"), json={"workflow_run_id": run}
    )
    assert evaluated.status_code == 201
    assessment = evaluated.json()
    # Synthetic decision conditions for this integration test.
    with client.app.state.database.session() as session:
        row = session.get(RiskAssessmentRecord, assessment["id"])
        row.severity = severity
        state = dict(row.result)
        if independent:
            proof = {
                **state["evidence"][0],
                "evidence_id": "additional_ast_fixture",
                "source_type": "AST",
            }
            state["evidence"] = [*state["evidence"], proof]
        row.result = state
        session.commit()
    report = client.post(
        API + "/risk-assessments/" + assessment["id"] + "/reports",
        headers=headers("dev"),
    ).json()
    return assessment, report


def wait_checkpoint(client, ident, state):
    deadline = monotonic() + 8
    while monotonic() < deadline:
        value = call(client, "dev", "GET", APPROVAL + "/" + ident + "/status")
        if value["checkpoint_status"] == state:
            return value
        sleep(0.05)
    pytest.fail(f"Checkpoint did not reach {state}: {value}")


def test_critical_concurrent_votes_checkpoint_and_audit(approval_app, tmp_path):
    client = approval_app
    _, report = report_for(client, tmp_path / "repo")
    created = call(
        client,
        "dev",
        "POST",
        APPROVAL,
        {"report_id": report["id"], "reviewers": ["a", "b"]},
        201,
    )
    ident = created["id"]
    path = APPROVAL + "/" + ident
    assert (
        created["risk"] == "CRITICAL" and created["policy"]["required_approvals"] == 2
    )
    assert wait_checkpoint(client, ident, "PAUSED")["status"] == "PENDING"
    call(client, "dev", "POST", path + "/resume", expected=409)
    call(client, "owner", "POST", path + "/decisions", {"decision": "APPROVE"}, 403)
    call(client, "other", "GET", path, expected=404)
    assert client.get(path).status_code == 401
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(
            pool.map(
                lambda user: call(
                    client, user, "POST", path + "/decisions", {"decision": "APPROVE"}
                ),
                ("a", "b"),
            )
        )
    assert {row["status"] for row in results} == {"IN_REVIEW", "APPROVED"}
    assert (
        call(client, "dev", "POST", path + "/resume")["checkpoint_status"] == "RESUMED"
    )
    assert (
        call(client, "dev", "POST", path + "/resume")["checkpoint_status"] == "RESUMED"
    )
    assert (
        call(client, "a", "POST", path + "/decisions", {"decision": "APPROVE"})[
            "status"
        ]
        == "APPROVED"
    )
    assert len(call(client, "dev", "GET", path)["decisions"]) == 2
    events = call(client, "dev", "GET", path + "/history")["items"]
    assert sum(item["action"] == "WORKFLOW_RESUMED" for item in events) == 1
    assert any(item["action"] == "APPROVAL_ACTION_DENIED" for item in events)
    stream = client.get(
        path + "/stream",
        params={"once": True, "after": events[-2]["id"]},
        headers=headers("dev"),
    )
    assert "WORKFLOW_RESUMED" in stream.text
    assert call(
        client, "read", "GET", API + "/approval-audit-logs/verify?project_id=1"
    )["valid"]
    with client.app.state.database.session() as session:
        entries = list(
            session.scalars(select(ApprovalAudit).order_by(ApprovalAudit.id))
        )
        assert len(entries) > 5
        assert verify_chain(entries)["valid"]
        entries[0].actor_id = "tampered"
        assert not verify_chain(entries)["valid"]
        session.rollback()
        with pytest.raises(IntegrityError):
            session.execute(text("update approval_audit_logs set actor_id='changed'"))
        session.rollback()
        with pytest.raises(IntegrityError):
            session.execute(text("delete from approval_decisions"))
    assert any(
        row["kind"] == "APPROVAL_APPROVED"
        for row in call(client, "dev", "GET", API + "/notifications")["items"]
    )
    assert call(client, "dev", "POST", API + "/notifications/read-all")["updated"] >= 1


def test_sequential_review_revision_and_report_binding(approval_app, tmp_path):
    client = approval_app
    assessment, report = report_for(client, tmp_path / "repo", "HIGH")
    body = {
        "project_id": 1,
        "risk": "HIGH",
        "name": "Two steps",
        "mode": "SEQUENTIAL",
        "required_approvals": 2,
        "reviewer_roles": ["SECURITY_REVIEWER", "APPROVER"],
    }
    policy = call(client, "owner", "POST", API + "/approval-policies", body, 201)
    call(client, "dev", "POST", API + "/approval-policies", body, 403)
    row = call(
        client,
        "dev",
        "POST",
        APPROVAL,
        {"report_id": report["id"], "reviewers": ["a", "b"]},
        201,
    )
    path = APPROVAL + "/" + row["id"]
    call(
        client,
        "owner",
        "PUT",
        API + "/approval-policies/" + policy["id"],
        {**body, "name": "New policy"},
    )
    call(client, "b", "POST", path + "/decisions", {"decision": "APPROVE"}, 409)
    detail = call(client, "a", "GET", path)
    first = detail["snapshot"]["findings"][0]
    call(
        client,
        "a",
        "POST",
        path + "/findings/" + first["finding_id"] + "/review",
        {
            "action": "DISPUTE",
            "reason": "Review the evidence scope",
            "evidence_refs": first["evidence_refs"],
        },
    )
    assert (
        call(client, "a", "POST", path + "/decisions", {"decision": "APPROVE"})[
            "status"
        ]
        == "IN_REVIEW"
    )
    revised = call(
        client,
        "b",
        "POST",
        path + "/revisions",
        {
            "decision": "REQUEST_ADDITIONAL_ANALYSIS",
            "comment": "Provide supporting data",
            "required_actions": ["Check reference"],
        },
    )
    assert (
        revised["status"] == "NEEDS_REVISION"
        and revised["policy"]["version"] == policy["version"]
    )
    call(client, "dev", "POST", path + "/resume", expected=409)
    call(
        client,
        "dev",
        "POST",
        path + "/revision-report",
        {"assessment_id": assessment["id"]},
        409,
    )
    call(
        client,
        "dev",
        "POST",
        APPROVAL,
        {"report_id": report["id"], "replaces": row["id"]},
        409,
    )
    client.app.state.risk.settings.agentguard_risk_report_version = "2.0"
    next_report = call(
        client,
        "dev",
        "POST",
        API + "/risk-assessments/" + assessment["id"] + "/reports",
        expected=201,
    )
    successor = call(
        client,
        "dev",
        "POST",
        APPROVAL,
        {
            "report_id": next_report["id"],
            "replaces": row["id"],
            "reviewers": ["a", "b"],
        },
        201,
    )
    assert successor["version"] == 2 and successor["commit_sha"] == row["commit_sha"]
    assert (
        call(client, "dev", "GET", path)["revisions"][0]["successor_id"]
        == successor["id"]
    )
    client.app.state.risk.settings.agentguard_risk_report_version = "3.0"
    call(
        client,
        "dev",
        "POST",
        API + "/risk-assessments/" + assessment["id"] + "/reports",
        expected=201,
    )
    call(
        client,
        "a",
        "POST",
        APPROVAL + "/" + successor["id"] + "/decisions",
        {"decision": "APPROVE"},
        409,
    )


def test_quorum_delegation_expiration_and_reassignment(approval_app, tmp_path):
    client = approval_app
    _, report = report_for(client, tmp_path / "repo", "HIGH")
    policy = {
        "project_id": 1,
        "name": "Allow replacement",
        "risk": "HIGH",
        "mode": "QUORUM",
        "required_approvals": 1,
        "reviewer_roles": ["SECURITY_REVIEWER", "APPROVER"],
        "veto_on_rejection": False,
    }
    call(client, "owner", "POST", API + "/approval-policies", policy, 201)
    result = call(
        client,
        "dev",
        "POST",
        APPROVAL,
        {"report_id": report["id"], "reviewers": ["a", "b"]},
        201,
    )
    path = APPROVAL + "/" + result["id"]
    call(
        client,
        "owner",
        "POST",
        path + "/assignments",
        {"reviewers": ["a", "b"], "reason": "Confirm roster"},
    )
    now = datetime.now(UTC)
    body = {
        "project_id": 1,
        "approval_id": result["id"],
        "delegate_id": "c",
        "starts_at": now.isoformat(),
        "ends_at": (now + timedelta(minutes=10)).isoformat(),
    }
    call(
        client,
        "a",
        "POST",
        API + "/approval-delegations",
        {**body, "delegate_id": "b"},
        403,
    )
    delegation = call(client, "a", "POST", API + "/approval-delegations", body, 201)
    assert call(client, "c", "GET", APPROVAL + "/my-pending")["total"] == 1
    assert (
        call(
            client,
            "b",
            "POST",
            path + "/decisions",
            {"decision": "REJECT", "comment": "Dissent"},
        )["status"]
        == "IN_REVIEW"
    )
    assert (
        call(client, "c", "POST", path + "/decisions", {"decision": "APPROVE"})[
            "status"
        ]
        == "APPROVED"
    )
    assert call(client, "dev", "GET", path)["decisions"][-1]["reviewer_id"] == "a"
    call(client, "a", "POST", API + f"/approval-delegations/{delegation['id']}/revoke")
    second = call(
        client,
        "dev",
        "POST",
        APPROVAL,
        {"report_id": report["id"], "operation": "AUTHORIZE_FUTURE_VALIDATION"},
        201,
    )
    db = client.app.state.database
    with db.session() as session:
        session.get(ApprovalRequest, second["id"]).expires_at = utc_now() + timedelta(
            minutes=30
        )
        session.commit()
    client.app.state.approvals.maintenance()
    assert any(
        item["kind"] == "APPROVAL_REMINDER"
        for item in call(client, "a", "GET", API + "/notifications")["items"]
    )
    with db.session() as session:
        session.get(ApprovalRequest, second["id"]).expires_at = utc_now() - timedelta(
            seconds=1
        )
        session.commit()
    client.app.state.approvals.maintenance()
    expired = APPROVAL + "/" + second["id"]
    assert call(client, "dev", "GET", expired + "/status")["status"] == "EXPIRED"
    call(client, "a", "POST", expired + "/decisions", {"decision": "APPROVE"}, 409)
