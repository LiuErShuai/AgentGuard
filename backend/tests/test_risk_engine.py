from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.agents.schemas import AgentGuardAnalysisReport
from app.agents.service import owner_digest
from app.application import create_app
from app.core.database import Database
from app.models.workflow import AgentFinding, WorkflowEvidence, WorkflowRun
from app.risk_engine.context import RiskContext
from app.risk_engine.engine import RiskEngine, confidence, deduplicate, score, severity
from app.risk_engine.history import compare
from app.risk_engine.rules import BaseRiskRule, RuleRegistry
from app.risk_engine.schemas import RiskAnalysisReport, RuleOptions, ScoringWeights
from tests.git_fixture import git
from tests.knowledge_fixture import ORDER_PATH, build, snapshot
from tests.test_projects import migrate

OWNER = "a" * 64
HEADERS = {"X-AgentGuard-Workflow-Owner": OWNER}
OTHER = {"X-AgentGuard-Workflow-Owner": "b" * 64}
API = "/api/v1"
BASE = API + "/risk-assessments"


def test_scoring_confidence_and_configuration():
    with pytest.raises(ValidationError):
        ScoringWeights(change=44)
    weights = ScoringWeights().model_dump()
    dimensions = {
        "change": 40,
        "dependency": 40,
        "security": None,
        "test": None,
        "evidence": 100,
    }
    quality = confidence([], dimensions)
    result = score(dimensions, weights, "test", quality)
    assert result.score == 50
    assert result.severity == "HIGH"
    assert result.missing_dimensions == ["security", "test"]
    assert sum(row["effective_weight"] for row in result.calculation) == pytest.approx(
        100
    )
    assert (
        score({**dimensions, "change": None}, weights, "test", quality).severity
        == "UNKNOWN"
    )
    assert [severity(i) for i in (None, 0, 19.999, 20, 40, 69.99, 70, 100)] == [
        "UNKNOWN",
        "LOW",
        "LOW",
        "MEDIUM",
        "HIGH",
        "HIGH",
        "CRITICAL",
        "CRITICAL",
    ]
    high = {
        name: 100 if value is not None else None for name, value in dimensions.items()
    }
    assert score(high, weights, "test", quality).severity == "HIGH"


def test_rules_traceability_dedup_and_graph_limit(settings):
    context = RiskContext(
        1,
        "Example",
        2,
        "a" * 40,
        str(uuid4()),
        "COMPLETED",
        {
            "total_files": 25,
            "total_additions": 300,
            "total_deletions": 10,
            "modules": 5,
        },
    )
    context.ast_complete, context.dep_complete = True, True
    path = "app/auth.py"
    context.comparison_ref = context.add("GIT_DIFF", "comparison:2", "Comparison")
    git_ref = context.add("GIT_DIFF", "file:2", "Changed file", path=path)
    ast_ref = context.add(
        "AST", "symbol_change:1", "Changed function", path=path, symbol="verify"
    )
    context.dependency_ref = context.add("DEPENDENCY", "impact:1", "Impact statistics")
    context.files = [
        {"path": path, "ref": git_ref},
        {"path": "migrations/001.py", "ref": context.comparison_ref},
    ]
    context.symbols = [
        {
            "path": path,
            "symbol": "verify",
            "kind": "function",
            "change": "modified",
            "calls": ["verify_token"],
            "body_changed": True,
            "route": False,
            "signature_changed": True,
            "inheritance_changed": False,
            "data_model": False,
            "decorators_changed": False,
            "ref": ast_ref,
        }
    ]
    context.dependency = {
        "direct": 4,
        "transitive": 2,
        "candidate": 1,
        "cycle_delta": 0,
    }
    context.impacts = [
        {
            "ref": context.dependency_ref,
            "path": path,
            "symbol": "verify",
            "module": "app.auth",
            "impact_type": "direct",
            "path_names": ["consumer", "verify"],
        }
    ]
    context.test = {
        "evidence_refs": [git_ref],
        "status": "UNMAPPED",
        "candidate_files": [],
        "confirmed_files": [],
    }
    registry = RuleRegistry(RuleOptions())
    registry.register(
        BaseRiskRule("TEST-TRAP", "Failing Rule", "UNKNOWN", lambda *_: 1 / 0)
    )
    rules, findings = registry.evaluate(context)
    assert {row.rule_id for row in rules if row.matched} == {
        "CHANGE-001",
        "DEP-001",
        "SEC-001",
        "TEST-001",
        "API-001",
        "DATA-001",
    }
    assert rules[-1].status == "FAILED"
    sample = findings[0]
    merged = deduplicate(
        1,
        [
            sample,
            sample.model_copy(
                update={"original_ids": ["old-id"], "source_agents": ["second"]}
            ),
        ],
    )
    assert len(merged) == 1
    combined, count = next(iter(merged.values()))
    assert (
        count == 2
        and combined.original_ids == ["old-id"]
        and "second" in combined.source_agents
    )
    registry.enable("TEST-TRAP", False)
    assert registry.evaluate(context)[0][-1].status == "DISABLED"
    cfg = settings.model_copy(update={"agentguard_risk_graph_max_nodes": 12})
    result = RiskEngine(registry, cfg).evaluate(context)
    assert result.scoring.dimensions["test"] is None
    assert result.graph.truncated and len(result.graph.nodes) == 12
    node_ids = {node["id"] for node in result.graph.nodes}
    assert all(
        edge.source in node_ids and edge.target in node_ids
        for edge in result.graph.edges
    )
    assert all(
        set(row.evidence_refs) <= set(context.evidence) for row in result.findings
    )


def test_history_states_preserve_uncertainty():
    def entry(key, level):
        return {"fingerprint": key, "severity": level, "title": key, "finding_id": key}

    results = {
        item["fingerprint"]: item
        for item in compare(
            [entry("persist", "HIGH"), entry("new", "LOW"), entry("repeat", "MEDIUM")],
            [entry("persist", "LOW"), entry("missing", "CRITICAL")],
            ["repeat"],
        )
    }
    assert results["persist"]["severity_change"] == "INCREASED"
    assert results["new"]["transition"] == "NEW"
    assert results["repeat"]["transition"] == "REGRESSED"
    assert results["missing"]["transition"] == "NOT_OBSERVED"
    assert results["missing"]["resolution"] == "UNKNOWN"


@pytest.fixture
def risk_app(settings, tmp_path):
    settings.agentguard_chroma_dir = tmp_path / "chroma"
    database = Database(settings)
    try:
        database.init_database()
        migrate(database, compare=True)
    finally:
        database.close_database()
    with TestClient(create_app(settings)) as client:
        yield client


def create_comparison(client, project, commit):
    reply = client.post(
        f"{API}/projects/{project}/comparisons",
        json={"compare_mode": "parent", "target_commit": commit},
    )
    assert reply.status_code == 201
    comparison = reply.json()["comparison_id"]
    ast = client.post(f"{API}/comparisons/{comparison}/structure-analyses")
    assert ast.status_code == 201
    dependencies = client.post(
        f"{API}/structure-analyses/{ast.json()['id']}/dependency-analyses"
    )
    assert dependencies.status_code == 201
    return comparison, ast.json()["id"], dependencies.json()["id"]


def save_workflow(client, project, commit, ids, *, malformed=False):
    comparison, ast, graph = ids
    ident = str(uuid4())
    scope = {
        "project_id": project,
        "comparison_id": comparison,
        "commit_sha": commit,
        "structure_analysis_id": ast,
        "dependency_analysis_id": graph,
    }
    proof = {
        "evidence_id": "ev_test",
        "project_id": project,
        "commit_sha": commit,
        "source_type": "GIT_DIFF",
        "source_id": "fixture",
        "file_path": ORDER_PATH,
        "symbol_name": None,
        "content_summary": "Fixture test evidence",
        "metadata": {},
    }
    candidate = {
        "finding_id": "raw_fixture_id",
        "title": "<script>fixture</script>",
        "description": "<img data-render-marker='fixture'>",
        "basis": "Evidence-based fixture.",
        "category": "LOGIC_CHANGE",
        "severity": "CRITICAL",
        "affected_files": [ORDER_PATH],
        "affected_symbols": [],
        "evidence_refs": [proof["evidence_id"]],
        "recommendations": [],
        "limitations": [],
    }
    report = AgentGuardAnalysisReport(
        workflow_run_id=ident,
        project_id=project,
        comparison_id=comparison,
        commit_sha="c" * 40 if malformed else commit,
        overall_status="PARTIAL",
        specialist_results={},
        risk_findings=[candidate],
        evidence_registry=[proof],
        limitations=[],
        recommendations=[],
    ).model_dump(mode="json")
    with client.app.state.database.session() as session:
        session.add(
            WorkflowRun(
                id=ident,
                owner_hash=owner_digest(OWNER),
                project_id=project,
                comparison_id=comparison,
                commit_sha=commit,
                status="PARTIAL",
                scope=scope,
                report=report,
            )
        )
        session.flush()
        session.add_all(
            [
                AgentFinding(
                    run_id=ident, finding_id=candidate["finding_id"], finding=candidate
                ),
                WorkflowEvidence(
                    run_id=ident, evidence_id=proof["evidence_id"], evidence=proof
                ),
            ]
        )
        session.commit()
    return ident


def test_risk_api_real_git_history_reports_and_permissions(risk_app, tmp_path):
    client = risk_app
    root = tmp_path / "repo"
    fixture = build(root)
    project = client.post(
        API + "/projects", json={"name": "Fixture", "repository_path": fixture["root"]}
    ).json()["id"]
    ids = create_comparison(client, project, fixture["target"])
    first = save_workflow(client, project, fixture["target"], ids)
    with ThreadPoolExecutor(max_workers=2) as workers:
        attempts = list(
            workers.map(
                lambda _: client.post(
                    BASE, headers=HEADERS, json={"workflow_run_id": first}
                ),
                range(2),
            )
        )
    assert all(response.status_code == 201 for response in attempts)
    primary = attempts[0].json()
    assert primary["id"] == attempts[1].json()["id"]
    assert primary["result"]["scoring"]["dimensions"]["test"] is None
    assert (
        client.post(BASE, headers=OTHER, json={"workflow_run_id": first}).status_code
        == 404
    )
    assert (
        client.post(
            BASE,
            headers=HEADERS,
            json={"workflow_run_id": first, "project_id": project + 1},
        ).status_code
        == 404
    )
    assert (
        client.post(
            BASE,
            headers=HEADERS,
            json={"workflow_run_id": first, "commit_sha": "e" * 40},
        ).status_code
        == 404
    )
    invalid = save_workflow(client, project, fixture["target"], ids, malformed=True)
    assert (
        client.post(
            BASE, headers=HEADERS, json={"workflow_run_id": invalid}
        ).status_code
        == 409
    )
    (root / ORDER_PATH).write_bytes(
        b"def create_order(customer, value, *, note=None):\n    return value\n"
    )
    git(root, "add", "--all")
    git(root, "commit", "-m", "Fixture contract update")
    sha = git(root, "rev-parse", "HEAD")
    before = snapshot(root)
    next_ids = create_comparison(client, project, sha)
    later_id = save_workflow(client, project, sha, next_ids)
    later = client.post(
        BASE, headers=HEADERS, json={"workflow_run_id": later_id}
    ).json()
    assert later["id"] != primary["id"]
    path = BASE + "/" + later["id"]
    history = client.get(path + "/history", headers=HEADERS).json()
    assert history["previous"]["id"] == primary["id"]
    assert any(change["transition"] == "PERSISTING" for change in history["items"])
    assert client.get(path + "/evidence", headers=HEADERS).json()["commit_sha"] == sha
    assert (
        client.get(path + "/findings?page_size=1", headers=HEADERS).json()["total"] >= 1
    )
    assert client.get(path + "/rules", headers=HEADERS).json()["total"] == 6
    assert client.get(BASE, headers=OTHER).json()["total"] == 0
    report = client.post(path + "/reports", headers=HEADERS).json()
    assert client.post(path + "/reports", headers=HEADERS).json()["id"] == report["id"]
    assert client.get(API + "/risk-reports", headers=HEADERS).json()["total"] == 1
    report_path = f"{API}/risk-reports/{report['id']}"
    exported = client.get(
        report_path + "/download", params={"format": "html"}, headers=HEADERS
    )
    assert exported.status_code == 200
    assert "attachment" in exported.headers["content-disposition"]
    assert "sandbox" in exported.headers["content-security-policy"]
    assert "<script>" not in exported.text and "&lt;script&gt;" in exported.text
    assert "<img data-render-marker" not in exported.text and "&lt;img" in exported.text
    assert (
        client.get(
            report_path + "/download", params={"format": "../private"}, headers=HEADERS
        ).status_code
        == 422
    )
    assert client.get(report_path + "/download", headers=OTHER).status_code == 404
    parsed = RiskAnalysisReport.model_validate_json(
        client.get(report_path + "/preview", headers=HEADERS).text
    )
    assert (
        parsed.assessment.commit_sha == sha
        and parsed.assessment.score == later["score"]
    )
    markdown = client.get(
        report_path + "/preview", params={"format": "markdown"}, headers=HEADERS
    )
    assert "&lt;script&gt;" in markdown.text
    client.app.state.risk.settings.agentguard_risk_report_version = "2.0"
    assert client.post(path + "/reports", headers=HEADERS).json()["version"] == 2
    assert snapshot(Path(root)) == before
