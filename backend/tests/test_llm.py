import asyncio
from pathlib import Path
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage, AIMessageChunk, HumanMessage, ToolMessage
from openai import RateLimitError
from pydantic import SecretStr

from app.application import create_app
from app.core.config import Settings
from app.core.database import Database
from app.core.exceptions import AppError
from app.llm.model_manager import ModelManager
from app.llm.service import UsageTracker, parse_json, public_text
from app.llm.tools import ToolRegistry, require_path
from app.schemas.llm import ChatRequest, CodeExplanation, Scope
from tests.knowledge_fixture import build, snapshot
from tests.test_projects import migrate

API = "/api/v1"
LLM = API + "/llm"
USAGE = {"input_tokens": 4, "output_tokens": 2, "total_tokens": 6}
ANSWER = {
    "summary": "AST",
    "explanation": "Python 语法树",
    "related_symbols": [],
    "evidence": [],
    "limitations": [],
}


class Model:
    def __init__(self, *replies):
        self.replies = iter(replies)
        self.messages = []

    def bind(self, **_):
        return self

    async def ainvoke(self, messages, **_):
        self.messages.append(list(messages))
        reply = next(self.replies)
        if isinstance(reply, Exception):
            raise reply
        return reply

    async def astream(self, messages, **_):
        self.messages.append(list(messages))
        for reply in self.replies:
            if isinstance(reply, Exception):
                raise reply
            yield reply


@pytest.fixture
def app_client(settings, tmp_path):
    settings.openai_api_key = SecretStr("synthetic-configured-key")
    settings.openai_base_url = SecretStr("https://example.invalid/v1")
    settings.openai_model = "fixture-chat"
    settings.agentguard_llm_max_retries = 1
    settings.agentguard_chroma_dir = tmp_path / "chroma"
    db = Database(settings)
    try:
        db.init_database()
        migrate(db, compare=True)
        with TestClient(create_app(settings)) as client:
            yield client
    finally:
        db.close_database()


def test_reads_openai_environment(monkeypatch):
    monkeypatch.setenv("DEBUG", "release")
    monkeypatch.setenv("OPENAI_API_KEY", "fixture-key-only")
    monkeypatch.setenv("OPENAI_BASE_URL", "https://api.deepseek.com/")
    monkeypatch.setenv("OPENAI_MODEL", "fixture-chat")
    monkeypatch.setenv("EMBEDDING_MODEL", "fictional-embedding")
    settings = Settings()
    assert not settings.debug
    assert settings.agentguard_embedding_model == ""
    assert "fixture-key-only" not in repr(settings)
    manager = ModelManager(settings)
    assert manager.credential.get_secret_value() == "fixture-key-only"
    assert manager.require("fixture-chat") == "https://api.deepseek.com"
    assert manager.metadata()["model"] == "fixture-chat"
    assert manager.metadata()["capabilities_verified"] is False
    with pytest.raises(AppError) as unknown:
        manager.require("other-model")
    assert unknown.value.code == "LLM_MODEL_NOT_ALLOWED"


@pytest.mark.parametrize(
    ("variable", "value", "code"),
    [
        ("OPENAI_API_KEY", None, "LLM_KEY_MISSING"),
        ("OPENAI_API_KEY", "   ", "LLM_KEY_MISSING"),
        ("OPENAI_BASE_URL", None, "LLM_BASE_URL_MISSING"),
        ("OPENAI_BASE_URL", "  ", "LLM_BASE_URL_MISSING"),
        ("OPENAI_BASE_URL", "http://example.invalid/v1", "LLM_INVALID_ENDPOINT"),
        ("OPENAI_BASE_URL", "https://example.invalid:99999/v1", "LLM_INVALID_ENDPOINT"),
        (
            "OPENAI_BASE_URL",
            "https://example.invalid/v1/chat/completions",
            "LLM_INVALID_ENDPOINT",
        ),
        ("OPENAI_MODEL", None, "LLM_MODEL_MISSING"),
        ("OPENAI_MODEL", "  ", "LLM_MODEL_MISSING"),
    ],
)
def test_invalid_or_missing_openai_configuration(monkeypatch, variable, value, code):
    for name, baseline in (
        ("OPENAI_API_KEY", "fixture-key"),
        ("OPENAI_BASE_URL", "https://example.invalid/v1"),
        ("OPENAI_MODEL", "fixture-chat"),
    ):
        monkeypatch.setenv(name, baseline)
    if value is None:
        monkeypatch.delenv(variable)
    else:
        monkeypatch.setenv(variable, value)
    manager = ModelManager(Settings())
    with pytest.raises(AppError) as missing:
        manager.require()
    assert missing.value.code == code
    health = asyncio.run(manager.health(probe=True))
    assert (health["status"], health["code"], health["probed"]) == (
        "unavailable",
        code,
        False,
    )


def test_legacy_model_environment_is_ignored(monkeypatch):
    for name in ("OPENAI_API_KEY", "OPENAI_BASE_URL", "OPENAI_MODEL"):
        monkeypatch.delenv(name, raising=False)
    for name, value in {
        "AGENTGUARD_LLM_API_KEY": "legacy-key",
        "AGENTGUARD_LLM_BASE_URL": "https://legacy.invalid",
        "AGENTGUARD_LLM_MODEL": "legacy-model",
        "AGENTGUARD_LLM_PROVIDER": "legacy-provider",
        "AGENTGUARD_LLM_THINKING_MODE": "legacy-thinking",
        "AGENTGUARD_LLM_TIMEOUT": "not-a-number",
        "AGENTGUARD_LLM_PRICE_TABLE": "not-json",
        "AGENTGUARD_LLM_TOOL_ENABLED": "false",
        "DEEPSEEK_API_KEY": "legacy-deepseek-key",
        "DEEPSEEK_BASE_URL": "https://api.deepseek.com",
        "DEEPSEEK_MODEL": "legacy-deepseek-model",
    }.items():
        monkeypatch.setenv(name, value)
    settings = Settings()
    assert settings.openai_api_key is None
    assert settings.openai_base_url is None
    assert not settings.openai_model
    assert settings.agentguard_llm_timeout == 60
    assert not settings.agentguard_llm_price_table
    assert settings.agentguard_llm_tool_enabled is True
    with pytest.raises(AppError) as missing:
        ModelManager(settings).require()
    assert missing.value.code == "LLM_KEY_MISSING"


def test_chat_openai_receives_only_the_unified_model_configuration(
    app_client, monkeypatch
):
    service = app_client.app.state.llm
    workflows = app_client.app.state.workflows
    assert workflows.llm is service
    assert workflows.manager.llm.manager is service.manager
    constructor = {}
    fake = Model()

    def create_model(**options):
        constructor.update(options)
        return fake

    monkeypatch.setattr("app.llm.model_manager.ChatOpenAI", create_model)
    monkeypatch.setenv("DEEPSEEK_MODEL", "ignored")
    assert service.manager.get_chat_model(ChatRequest(text="fixture")) is fake
    assert constructor["model"] == "fixture-chat"
    assert constructor["base_url"] == "https://example.invalid/v1"
    assert constructor["api_key"] is service.settings.openai_api_key
    assert "extra_body" not in constructor


def test_configured_health_does_not_claim_upstream_verification(app_client):
    health = app_client.get(LLM + "/health").json()
    assert health["status"] == "ready"
    assert health["probed"] is False
    assert health["capabilities_verified"] is False


def test_startup_reports_missing_model_settings(settings):
    settings.openai_api_key = SecretStr("startup-private-key")
    settings.openai_base_url = None
    settings.openai_model = "fixture-chat"
    with TestClient(create_app(settings)) as client:
        assert client.get("/api/v1/health").status_code == 200
        health = client.get(LLM + "/health", params={"probe": True}).json()
        assert health["code"] == "LLM_BASE_URL_MISSING"
        assert health["probed"] is False
    log = (settings.log_dir / "agentguard.log").read_text(encoding="utf-8")
    assert "LLM_BASE_URL_MISSING" in log
    assert "startup-private-key" not in log


def test_prompt_version_messages_metadata_and_repeat(app_client, monkeypatch):
    client = app_client
    service = client.app.state.llm
    model = Model(AIMessage(content="说明", usage_metadata=USAGE))
    monkeypatch.setattr(service.manager, "get_chat_model", lambda _: model)
    result = client.get(LLM + "/prompts/code_explanation/versions").json()
    assert [item["version"] for item in result["items"]] == [2, 1]
    assert len({item["content_hash"] for item in result["items"]}) == 2
    path = LLM + "/prompts/code_explanation/preview"
    assert client.post(path, json={"variables": {}}).status_code == 422
    assert (
        client.post(path, json={"variables": {"question": "语法树"}}).status_code == 200
    )
    ident = str(uuid4())
    body = {
        "text": "语法树",
        "prompt_id": "code_explanation",
        "prompt_version": 1,
        "history": [
            {"role": "user", "content": "first"},
            {"role": "assistant", "content": "second"},
        ],
        "request_id": ident,
    }
    response = client.post(LLM + "/chat", json=body)
    assert response.status_code == 200, response.text
    assert response.json()["usage"]["total_tokens"] == 6
    assert [message.type for message in model.messages[0]] == [
        "system",
        "human",
        "ai",
        "human",
    ]
    assert client.post(LLM + "/chat", json=body).status_code == 409
    log = client.get(LLM + "/calls").json()["items"][0]
    assert log["status"] == "completed" and log["prompt_version"] == 1
    assert "synthetic-configured-key" not in client.get(LLM + "/health").text
    assert (
        client.post(
            LLM + "/chat", json={"text": "synthetic-configured-key"}
        ).status_code
        == 422
    )
    assert (
        client.post(
            LLM + "/chat", json={"text": "hello", "history": body["history"][:1]}
        ).status_code
        == 422
    )
    assert client.get(LLM + "/usage").json()["total_tokens"] == 6


@pytest.mark.parametrize(
    "text", ["", "not json", "{}", '{"summary":3}', '{"summary":"ok","extra":1}']
)
def test_invalid_json(text):
    with pytest.raises(AppError) as invalid:
        parse_json(text, CodeExplanation)
    assert invalid.value.code == "LLM_INVALID_STRUCTURED_OUTPUT"


def test_structured_output_repair_and_rate_limit(app_client, monkeypatch):
    import json

    req = httpx.Request("POST", "https://example.invalid/chat")
    error = RateLimitError(
        "limit", response=httpx.Response(429, request=req), body=None
    )
    model = Model(
        error,
        AIMessage(content="{}", usage_metadata=USAGE),
        AIMessage(content=json.dumps(ANSWER), usage_metadata=USAGE),
    )
    monkeypatch.setattr(
        app_client.app.state.llm.manager, "get_chat_model", lambda _: model
    )
    response = app_client.post(
        LLM + "/structured",
        json={"text": "Briefly explain AST.", "output_schema": "CodeExplanation"},
    )
    assert response.status_code == 200, response.text
    assert response.json()["structured_data"] == ANSWER
    assert response.json()["usage"]["total_tokens"] == 12 and len(model.messages) == 3
    bad_model = Model(AIMessage(content=""), AIMessage(content="{}"))
    monkeypatch.setattr(
        app_client.app.state.llm.manager, "get_chat_model", lambda _: bad_model
    )
    bad = app_client.post(
        LLM + "/structured",
        json={"text": "Explain AST.", "output_schema": "CodeExplanation"},
    )
    assert (
        bad.status_code == 502 and bad.json()["code"] == "LLM_INVALID_STRUCTURED_OUTPUT"
    )


def test_stream_usage_and_interruption(app_client, monkeypatch):
    llm = app_client.app.state.llm
    model = Model(
        AIMessageChunk(
            content="local ", additional_kwargs={"reasoning_content": "hidden trace"}
        ),
        AIMessageChunk(content="stream", usage_metadata=USAGE),
    )
    monkeypatch.setattr(llm.manager, "get_streaming_model", lambda _: model)
    response = app_client.post(LLM + "/chat/stream", json={"text": "Stream a message."})
    assert response.status_code == 200 and response.headers["content-type"].startswith(
        "text/event-stream"
    )
    assert "event: usage" in response.text and "event: done" in response.text
    assert "local stream" in response.text and "hidden trace" not in response.text
    model = Model(AIMessageChunk(content="partial"), TimeoutError())
    monkeypatch.setattr(llm.manager, "get_streaming_model", lambda _: model)
    response = app_client.post(
        LLM + "/chat/stream", json={"text": "Expect interruption."}
    )
    assert "event: error" in response.text and "LLM_TIMEOUT" in response.text
    assert "event: done" not in response.text
    tracker = UsageTracker()
    tracker.add(AIMessage(content="without usage"))
    assert tracker.report() is None and tracker.cost({}, "fixture-chat") is None
    message = AIMessage(
        content=[
            {"type": "reasoning", "reasoning": "hidden"},
            {"type": "text", "text": "shown"},
        ]
    )
    assert public_text(message) == "shown"


def new_call(name, arguments, key="call_1"):
    return AIMessage(
        content="", tool_calls=[{"name": name, "args": arguments, "id": key}]
    )


def test_tools_project_scope_logs_and_history(app_client, tmp_path, monkeypatch):
    client = app_client
    fixture = build(tmp_path / "repo")
    project = client.post(
        API + "/projects",
        json={
            "name": "Synthetic project",
            "repository_path": fixture["root"],
        },
    ).json()["id"]
    comparison = client.post(
        f"{API}/projects/{project}/comparisons",
        json={
            "compare_mode": "parent",
            "target_commit": fixture["target"],
        },
    ).json()["comparison_id"]
    structure = client.post(
        f"{API}/comparisons/{comparison}/structure-analyses"
    ).json()["id"]
    dependency = client.post(
        f"{API}/structure-analyses/{structure}/dependency-analyses"
    ).json()["id"]
    service = client.app.state.llm
    reply = new_call("get_project_info", {"project_id": project})
    model = Model(reply, AIMessage(content="Synthetic project.", usage_metadata=USAGE))
    monkeypatch.setattr(service.manager, "get_tool_model", lambda *_: model)
    request = {
        "text": "Get the synthetic project.",
        "tools": ["get_project_info"],
        "scope": {
            "project_id": project,
            "dependency_analysis_id": dependency,
            "commit_sha": fixture["target"],
        },
        "include_context": True,
        "allow_external_context": True,
    }
    resource = LLM + "/tool-calling/run"
    response = client.post(resource, json=request)
    assert response.status_code == 200, response.text
    assert response.json()["tool_calls"][0]["status"] == "completed"
    assert any(
        isinstance(e, HumanMessage) and "changed_files" in e.content
        for e in model.messages[0]
    )
    assert isinstance(model.messages[1][-1], ToolMessage)
    assert model.messages[1][-1].tool_call_id == "call_1"
    log = client.get(LLM + "/calls").json()["items"][0]
    assert log["tool_count"] == 1
    assert (
        client.get(f"{LLM}/calls/{log['id']}").json()["tools"][0]["name"]
        == "get_project_info"
    )
    model = Model(
        new_call("get_project_info", {"project_id": project + 10}),
        AIMessage(content="Unavailable."),
    )
    monkeypatch.setattr(service.manager, "get_tool_model", lambda *_: model)
    refused = client.post(resource, json=request).json()
    assert refused["tool_calls"][0]["code"] == "LLM_SCOPE_DENIED"
    assert (
        client.post(
            resource, json={**request, "allow_external_context": False}
        ).status_code
        == 422
    )
    bad_commit = {**request, "scope": {**request["scope"], "commit_sha": "c" * 40}}
    assert client.post(resource, json=bad_commit).status_code == 403
    model = Model(
        reply, new_call("get_project_info", {"project_id": project}, "call_2")
    )
    monkeypatch.setattr(service.manager, "get_tool_model", lambda *_: model)
    assert client.post(resource, json=request).json()["code"] == "LLM_TOOL_REPEAT"

    monkeypatch.setattr(service.settings, "agentguard_llm_max_tool_calls", 1)
    model = Model(
        AIMessage(
            content="",
            tool_calls=[
                *reply.tool_calls,
                *new_call(
                    "get_project_info", {"project_id": project}, "call_2"
                ).tool_calls,
            ],
        ),
    )
    monkeypatch.setattr(service.manager, "get_tool_model", lambda *_: model)
    assert client.post(resource, json=request).json()["code"] == "LLM_TOOL_LIMIT"
    assert snapshot(Path(fixture["root"])) == fixture["snapshot"]


def test_registry_never_executes_unregistered_or_invalid_paths():
    registry = ToolRegistry()
    scope = Scope(project_id=7)
    for name in ("shell", "python"):
        with pytest.raises(AppError):
            registry.validate(name, {"project_id": 7, "command": "ignored"}, scope)
    with pytest.raises(AppError):
        registry.validate("get_project_info", {"project_id": "7"}, scope)
    disabled = ToolRegistry(disabled=["get_project_info"])
    with pytest.raises(AppError):
        disabled.validate("get_project_info", {"project_id": 7}, scope)
    for path in ("../outside.py", ".env", "secrets/token.txt"):
        with pytest.raises(AppError) as denied:
            require_path(path)
        assert denied.value.code == "LLM_PATH_DENIED"


def test_cancelled_generator_marks_audit(app_client):
    service = app_client.app.state.llm
    from app.schemas.llm import ChatRequest

    async def cancel():
        events = service.events(
            ChatRequest(text="Stop before calling the upstream."), stream=True
        )
        assert (await anext(events))[0] == "start"
        await events.aclose()

    asyncio.run(cancel())
    assert app_client.get(LLM + "/calls").json()["items"][0]["status"] == "cancelled"
