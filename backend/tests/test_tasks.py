import asyncio
import json
import subprocess
from dataclasses import replace
from hashlib import sha256
from time import monotonic, sleep

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.analyzer.isolation import run_isolated
from app.application import create_app
from app.approvals.policy import ReviewDirectory
from app.approvals.schemas import Principal
from app.core.database import Database
from app.core.exceptions import AppError
from app.models.task import TaskLog, TaskRecord
from app.tasks.repository import TaskRepository
from app.tasks.scheduler import TaskCancelled
from app.tasks.schemas import TaskInput, TaskType
from tests.knowledge_fixture import build, snapshot
from tests.test_approvals import approval_app as approval_app
from tests.test_approvals import call, headers, token
from tests.test_projects import migrate
from tests.test_risk_engine import create_comparison

API = "/api/v1/tasks"


def test_cancel_reaps_owned_ast_process(monkeypatch):
    launched = []
    popen = subprocess.Popen

    def capture(*args, **kwargs):
        child = popen(*args, **kwargs)
        launched.append(child)
        return child

    def cancelled():
        raise TaskCancelled

    monkeypatch.setattr(subprocess, "Popen", capture)
    with pytest.raises(TaskCancelled):
        run_isolated({}, 5, check_cancel=cancelled)
    assert launched and launched[0].poll() is not None


def project(client, tmp_path):
    fixture = build(tmp_path / "repo")
    row = client.post(
        "/api/v1/projects",
        json={"name": "Task fixture", "repository_path": fixture["root"]},
    )
    assert row.status_code == 201
    return row.json()["id"], fixture["target"]


def submit(client, kind, params, **options):
    return call(
        client,
        "dev",
        "POST",
        API,
        {"project_id": 1, "task_type": kind, "parameters": params, **options},
        202,
    )


def wait_for(client, task, *statuses):
    deadline = monotonic() + 10
    while monotonic() < deadline:
        row = call(client, "dev", "GET", API + "/" + task["task_id"])
        if row["status"] in statuses:
            return row
        sleep(0.05)
    raise AssertionError(row)


def test_ast_task_real_service_and_event_replay(approval_app, tmp_path):
    client = approval_app
    pid, sha = project(client, tmp_path)
    ids = create_comparison(client, pid, sha)
    before = snapshot(tmp_path / "repo")
    fields = {"comparison_id": ids[0]}
    item = submit(client, "AST_ANALYSIS", fields, idempotency_key="ast-fixture-1")
    assert (
        submit(client, "AST_ANALYSIS", fields, idempotency_key="ast-fixture-1")[
            "task_id"
        ]
        == item["task_id"]
    )
    call(
        client,
        "dev",
        "POST",
        API,
        {
            "project_id": 1,
            "task_type": "AST_ANALYSIS",
            "parameters": fields,
            "priority": "P0",
            "idempotency_key": "ast-fixture-1",
        },
        409,
    )
    detail = wait_for(client, item, "COMPLETED", "PARTIAL")
    assert detail["result"]["kind"] == "structure"
    assert detail["commit_sha"] == sha
    assert (
        client.get("/api/v1/structure-analyses/" + detail["result"]["id"]).status_code
        == 200
    )
    query = API + "/" + item["task_id"]
    history = call(client, "dev", "GET", query + "/events")["items"]
    assert history[0]["event_type"] == "task_created"
    assert any(event["stage"] == "AST_FILES" for event in history)
    assert any(
        event["stage"] == "AST_PERSIST" and event["progress"] == 95 for event in history
    )
    assert (
        call(client, "dev", "GET", query + "/progress")["progress_version"] == "ast-v1"
    )
    reply = client.get(
        query + "/stream",
        params={"once": True},
        headers={
            **headers("dev"),
            "Last-Event-ID": str(history[-2]["event_id"]),
        },
    )
    data = [
        json.loads(line[6:])
        for line in reply.text.splitlines()
        if line.startswith("data: ")
    ]
    assert [row["event_id"] for row in data] == [history[-1]["event_id"]]
    assert (
        client.get(query + "/stream?once=true", headers=headers("other")).status_code
        == 404
    )
    assert (
        "task_created"
        in client.get(API + "/stream?once=true", headers=headers("dev")).text
    )
    assert (
        call(client, "dev", "GET", API + "?task_type=AST_ANALYSIS&page=1")["total"] == 1
    )
    assert call(client, "dev", "GET", API + "/statistics")["terminal"] == 1
    assert call(client, "dev", "GET", query + "/attempts")["items"][0]["number"] == 1
    assert (
        call(client, "dev", "GET", query + "/logs?page_size=1")["items"][0]["level"]
        == "INFO"
    )
    assert snapshot(tmp_path / "repo") == before


def test_dependencies_queue_cancellation_and_test_plan(approval_app, tmp_path):
    client = approval_app
    pid, sha = project(client, tmp_path)
    ids = create_comparison(client, pid, sha)
    first = submit(client, "TEST_PLAN_GENERATION", {"comparison_id": ids[0]})
    second = submit(
        client,
        "TEST_PLAN_GENERATION",
        {"comparison_id": ids[0]},
        parent_task_id=first["task_id"],
        dependencies=[{"task_id": first["task_id"]}],
    )
    first = wait_for(client, first, "COMPLETED")
    second = wait_for(client, second, "COMPLETED")
    root = API + "/" + first["task_id"]
    assert (
        call(client, "dev", "GET", root + "/children")["items"][0]["task_id"]
        == second["task_id"]
    )
    child_progress = call(client, "dev", "GET", root + "/progress")
    assert child_progress["weights_version"] == "equal-v1"
    assert child_progress["children_progress_percent"] == 100
    plan = call(client, "dev", "GET", root + "/test-plan")
    assert plan["commit_sha"] == sha
    assert all(
        item["status"] == "NOT_RUN" and item["actual_result"] is None
        for item in plan["items"]
    )
    call(
        client,
        "dev",
        "POST",
        API,
        {"project_id": 1, "task_type": "TEST_EXECUTION", "parameters": {}},
        422,
    )

    scheduler = client.app.state.tasks
    with scheduler.repo.write() as session:
        row = session.get(TaskRecord, first["task_id"])
        row.status = "PAUSED"
    blocked = submit(
        client,
        "TEST_PLAN_GENERATION",
        {"comparison_id": ids[0]},
        dependencies=[{"task_id": first["task_id"]}],
    )
    wait_for(client, blocked, "WAITING_DEPENDENCY")
    cancelled = call(client, "dev", "POST", API + "/" + blocked["task_id"] + "/cancel")
    assert cancelled["status"] == "CANCELLED"
    scheduler.settings.agentguard_task_queue_capacity = 1
    call(
        client,
        "dev",
        "POST",
        API,
        {
            "project_id": 1,
            "task_type": "AST_ANALYSIS",
            "parameters": {"comparison_id": ids[0]},
        },
        429,
    )
    scheduler.settings.agentguard_task_log_max_bytes = 4096
    scheduler.repo.prune()
    with scheduler.repo.database.session() as session:
        assert session.scalar(select(func.count()).select_from(TaskLog)) <= 5


def test_retry_and_running_cancellation(approval_app, tmp_path):
    client = approval_app
    pid, sha = project(client, tmp_path)
    ids = create_comparison(client, pid, sha)
    scheduler = client.app.state.tasks
    kind = TaskType.AST_ANALYSIS
    previous = scheduler.registry.get(kind)
    calls = []

    async def transient(ctx, params):
        calls.append(ctx.attempt_id)
        if len(calls) == 1:
            raise AppError("ANALYSIS_BUSY", "fixture busy", 429)
        await asyncio.sleep(20)

    scheduler.registry.handlers[kind] = replace(
        previous, threaded=False, cooperative=False, run=transient
    )
    item = submit(client, kind, {"comparison_id": ids[0]})
    wait_for(client, item, "RETRY_WAITING")
    wait_for(client, item, "RUNNING")
    call(client, "dev", "POST", API + "/" + item["task_id"] + "/cancel")
    wait_for(client, item, "CANCELLED")
    attempts = call(client, "dev", "GET", API + "/" + item["task_id"] + "/attempts")[
        "items"
    ]
    assert [record["status"] for record in attempts] == ["FAILED", "CANCELLED"]
    assert attempts[0]["error_code"] == "ANALYSIS_BUSY"
    scheduler.settings.agentguard_task_default_timeout = 1
    timed = submit(client, kind, {"comparison_id": ids[0]})
    assert wait_for(client, timed, "TIMEOUT")["error_code"] == "TASK_EXECUTION_TIMEOUT"
    timed_path = API + "/" + timed["task_id"]

    async def finished(ctx, params):
        return {"kind": "structure", "id": str(ids[1])}

    scheduler.registry.handlers[kind] = replace(
        previous, threaded=False, cooperative=False, run=finished
    )
    assert call(client, "dev", "POST", timed_path + "/retry")["status"] == "QUEUED"
    assert wait_for(client, timed, "COMPLETED", "PARTIAL")["attempt_number"] == 2


def test_startup_recovers_queued_work_and_marks_unlinked_running_interrupted(
    settings, tmp_path
):
    settings.agentguard_chroma_dir = tmp_path / "chroma"
    settings.agentguard_approval_principals = [
        Principal(
            user_id="dev",
            token_hash=sha256(token("dev").encode()).hexdigest(),
            projects={1: ["DEVELOPER"]},
        ),
    ]
    database = Database(settings)
    database.init_database()
    migrate(database, compare=True)
    database.close_database()
    with TestClient(create_app(settings)) as first:
        pid, sha = project(first, tmp_path)
        ids = create_comparison(first, pid, sha)
    repo = TaskRepository(database, ReviewDirectory(settings), settings)
    parameters = {"comparison_id": ids[0]}
    input = TaskInput(task_type="AST_ANALYSIS", project_id=1, parameters=parameters)
    try:
        queued = repo.create(input, "dev", None, parameters, 2)
        stale = repo.create(input, "dev", None, parameters, 2)
        with repo.write() as session:
            repo.transition(
                session, session.get(TaskRecord, stale["task_id"]), "RUNNING"
            )
    finally:
        database.close_database()
    with TestClient(create_app(settings)) as second:
        interrupted = wait_for(second, stale, "INTERRUPTED")
        assert interrupted["error_code"] == "TASK_RESTARTED"
        assert wait_for(second, queued, "COMPLETED", "PARTIAL")["attempt_number"] == 1
