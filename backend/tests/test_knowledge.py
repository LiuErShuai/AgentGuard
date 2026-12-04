from dataclasses import asdict
from io import BytesIO
from pathlib import Path
from threading import Event
from time import monotonic, sleep

import httpx
import pytest
from alembic.config import Config
from chromadb.api.models.Collection import Collection
from chromadb.errors import InternalError
from fastapi.testclient import TestClient
from pypdf import PdfWriter

from alembic import command
from app.analyzer.registry import analyze_source
from app.application import create_app
from app.core.database import Database
from app.core.exceptions import AppError
from app.knowledge.embeddings import Provider
from app.knowledge.loaders import (
    DocumentIssue,
    GitDocumentLoader,
    Source,
    clean,
    safe_path,
)
from app.knowledge.retrieval import build_context, rerank
from app.knowledge.splitters import chunks, split_text
from app.models.knowledge import KnowledgeBase
from tests.git_fixture import git
from tests.knowledge_fixture import ORDER, ORDER_PATH, build, snapshot
from tests.test_projects import migrate

PREFIX = "/api/v1"


@pytest.mark.parametrize(
    ("path", "language", "content"),
    [
        ("README.md", "markdown", b"# Overview\r\nContent"),
        ("docs/next.mdx", "markdown", b"# MDX"),
        ("app/service.py", "python", b"# coding: latin-1\n# caf\xe9"),
        ("app/service.pyi", "python", b"def f(): ..."),
        ("settings.json", "json", b'{"enabled":true}'),
        ("settings.yaml", "yaml", b"enabled: true"),
        ("config.toml", "toml", b"enabled = true"),
        ("docs/info.txt", "text", b""),
        ("docs/api.rst", "rst", b"API documentation"),
    ],
)
def test_loader_formats(path, language, content):
    loader = GitDocumentLoader()
    assert loader.supports(path)
    doc = loader.load(Source(path, "a" * 40, len(content)), content, "b" * 40)
    assert doc.language == language
    assert doc.file_path == path and doc.source_path == path
    assert "\r" not in doc.content


def test_pdf_loader():
    writer = PdfWriter()
    writer.add_blank_page(200, 200)
    file = BytesIO()
    writer.write(file)
    data = file.getvalue()
    doc = GitDocumentLoader().load(
        Source("guide.pdf", "a" * 40, len(data)), data, "b" * 40
    )
    assert doc.language == "pdf" and doc.metadata["pages"] == [1]


@pytest.mark.parametrize(
    "path",
    [
        ".git/HEAD",
        ".venv/run.py",
        "node_modules/x/README.md",
        "dist/x.py",
        "build/README.md",
        "db.sqlite",
        ".env",
        "../x.py",
        "app\\x.py",
        "credentials.yaml",
        "id_rsa",
        "file.pem",
        "/etc/README.md",
        "log.txt/../x.txt",
    ],
)
def test_rejected_paths(path):
    assert not safe_path(path)


@pytest.mark.parametrize(
    "payload",
    [
        'api_key = "DEMO_POLICY_TEST_VALUE"',
        "-----BEGIN RSA PRIVATE KEY-----",
        "https://example_user:fake_demo_value@example.invalid/db",
        "access_token: DEMO_POLICY_TEST_VALUE",
        "\0config stuff",
    ],
)
def test_rejected_content(payload):
    with pytest.raises(DocumentIssue):
        clean(payload)
    assert (
        clean("Read the configured environment variable.")
        == "Read the configured environment variable."
    )


def test_unsupported_or_binary_loader():
    loader = GitDocumentLoader()
    for filename, body in [
        ("asset.png", b"ABC"),
        ("doc.txt", b"abc\0"),
        ("a.py", b"\xff"),
    ]:
        with pytest.raises(DocumentIssue):
            loader.load(Source(filename, "a" * 40, len(body)), body, "b" * 40)


def test_semantic_chunks_and_line_numbers():
    loader = GitDocumentLoader()
    code = ORDER + "\nasync def a():\n    def nested(): return 1\n    return nested()\n"
    source = Source(ORDER_PATH, "a" * 40, len(code))
    doc = loader.load(source, code.encode(), "a" * 40)
    symbols = [asdict(item) for item in analyze_source(code, ORDER_PATH)]
    rows = list(chunks(doc, symbols, 100, 20))
    assert {row.chunk_type for row in rows} >= {
        "class",
        "method",
        "async_function",
        "nested_function",
    }
    method = [row for row in rows if row.chunk_type == "method"]
    assert method[0].start_line == 3
    assert method[-1].end_line == 7
    assert all(item.metadata["partial_symbol"] for item in method)
    assert all(
        item.metadata["signature"].startswith("def create_order") for item in method
    )
    large = (
        "# 订单\n\n## 设计\n\n" + "标题下的内容。\n" * 60 + "\n```txt\n# code\n```\n"
    )
    doc = loader.load(
        Source("README.md", "a" * 40, len(large.encode())), large.encode(), "b" * 40
    )
    output = list(chunks(doc, [], 90, 15))
    design = [row for row in output if row.metadata["heading_level"] == 2]
    assert design[0].start_line == 3 and all(
        row.metadata["heading_path"] == "订单 / 设计" for row in design
    )
    assert max(row.end_line for row in design) == len(large.splitlines())
    overlap = list(split_text("A" * 50 + "\n" + "B" * 60, 45, 12))
    assert overlap[0][0][-12:] == overlap[1][0][:12]


def test_local_embedding_and_compatible_http_validation(settings, monkeypatch):
    basic = Provider(settings)
    examples = basic.embed_documents(["order service", "network adapter"])
    assert basic.embed_query("order service") == examples[0]
    assert len(examples[0]) == settings.agentguard_embedding_dimension
    with pytest.raises(AppError):
        basic.embed_query("  ")
    settings.agentguard_embedding_provider = "openai"
    settings.agentguard_embedding_model = "local-test-model"
    settings.agentguard_embedding_model_version = "v1"
    settings.agentguard_embedding_dimension = 16
    from pydantic import SecretStr

    settings.agentguard_embedding_base_url = SecretStr("http://127.0.0.1:9900/v1")
    settings.agentguard_embedding_api_key = SecretStr("synthetic-only")
    requests = []

    def handle(request):
        requests.append(request)
        if len(requests) == 1:
            raise httpx.ReadTimeout("timeout", request=request)
        if len(requests) == 2:
            return httpx.Response(429)
        vector = [1.0] * (16 if len(requests) == 3 else 15)
        return httpx.Response(200, json={"data": [{"index": 0, "embedding": vector}]})

    client = httpx.Client
    monkeypatch.setattr(
        "app.knowledge.embeddings.httpx.Client",
        lambda **kwargs: client(transport=httpx.MockTransport(handle), **kwargs),
    )
    monkeypatch.setattr("app.knowledge.embeddings.sleep", lambda _: None)
    remote = Provider(settings)
    assert len(remote.embed_query("test document")) == 16 and len(requests) == 3
    assert str(requests[-1].url).endswith("/v1/embeddings")
    with pytest.raises(AppError) as failed:
        remote.embed_query("bad vector")
    assert failed.value.code == "EMBEDDING_INVALID_VECTOR"


def test_rerank_deduplicates_and_boosts_symbol_match():
    base = {
        "similarity": 0.65,
        "metadata": {"file_path": "app/order.py", "document_type": "source_code"},
    }
    rows = rerank(
        "create_order",
        [
            {**base, "evidence_id": "a", "content": "def create_order(): pass"},
            {**base, "evidence_id": "b", "content": "def  create_order(): pass"},
            {**base, "evidence_id": "c", "content": "def remove_item(): pass"},
        ],
    )
    assert [item["evidence_id"] for item in rows] == ["a", "c"]
    assert rows[0]["score"] > rows[1]["score"]


def wait_task(client, job_id):
    start = monotonic()
    while monotonic() < start + 30:
        result = client.get(f"{PREFIX}/knowledge-index-jobs/{job_id}")
        assert result.status_code == 200, result.text
        job = result.json()
        if job["status"] not in ("pending", "running"):
            return job
        sleep(0.075)
    pytest.fail("Index task did not terminate")


@pytest.fixture()
def kb_environment(settings, tmp_path):
    settings.agentguard_chroma_dir = tmp_path / "chroma"
    fixture = build(tmp_path / "fixture")
    database = Database(settings)
    try:
        database.init_database()
        migrate(database, compare=True)
        with TestClient(create_app(settings)) as client:
            response = client.post(
                PREFIX + "/projects",
                json={
                    "name": "Knowledge fixture",
                    "repository_path": fixture["root"],
                },
            )
            assert response.status_code == 201, response.text
            yield client, database, settings, fixture, response.json()["id"]
    finally:
        database.close_database()


def create_kb(client, project, name="Demo knowledge"):
    response = client.post(
        PREFIX + "/knowledge-bases", json={"name": name, "project_id": project}
    )
    assert response.status_code == 201, response.text
    return response.json()


def index(client, resource, sha, verb="index", **payload):
    result = client.post(resource + "/" + verb, json={"commit_sha": sha, **payload})
    assert result.status_code == 202, result.text
    return wait_task(client, result.json()["id"])


def search(client, resource, sha=None, **params):
    result = client.post(
        resource + "/search",
        json={
            "query": "Where does OrderService create_order handle amount?",
            "commit_sha": sha,
            **params,
        },
    )
    assert result.status_code == 200, result.text
    return result.json()


def test_mixed_code_retrieval_quality_and_historical_symbols(kb_environment, tmp_path):
    client, _, _, _, _ = kb_environment
    root = tmp_path / "retrieval"
    root.mkdir()
    (root / "services").mkdir()
    git(root, "init", "--template=", "-b", "main")
    order = "services/order_service.py"
    payment = "services/payment_service.py"
    refund = "services/refund_service.py"
    paths = {
        "app.py": "from services.order_service import process_order\n\n"
        "def order_total(total):\n    return process_order(total)\n",
        "services/__init__.py": "",
        order: "from services.payment_service import settle as charge\n\n"
        "def process_order(total):\n    return charge(total)\n",
        payment: "def settle(amount):\n    return amount * 2\n",
        refund: "def settle(amount):\n    return amount - 1\n",
        "README.md": "# Historical order_total process_order settle notes\n\n"
        + "process_order order_total settle calculation import dependency.\n" * 22,
    }
    for name, content in paths.items():
        (root / name).write_text(content, encoding="utf-8")
    git(root, "add", "--all")
    git(root, "commit", "-m", "Baseline synthetic source")
    base = git(root, "rev-parse", "HEAD")
    (root / payment).write_text(
        "def settle(amount):\n    return amount * 3\n", encoding="utf-8"
    )
    long_source = (
        "def extended_total(total):\n"
        + "".join(
            f"    total += {value}  # step in the synthetic total\n"
            for value in range(65)
        )
        + "    return total\n"
    )
    (root / order).write_text(paths[order] + "\n" + long_source, encoding="utf-8")
    git(root, "add", "--all")
    git(root, "commit", "-m", "Change synthetic multiplier and add long function")
    target = git(root, "rev-parse", "HEAD")
    pid = client.post(
        PREFIX + "/projects",
        json={"name": "Retrieval QA", "repository_path": str(root)},
    ).json()["id"]
    for sha in (base, target):
        comparison = client.post(
            f"{PREFIX}/projects/{pid}/comparisons",
            json={"compare_mode": "parent", "target_commit": sha},
        ).json()["comparison_id"]
        structure = client.post(
            f"{PREFIX}/comparisons/{comparison}/structure-analyses"
        ).json()["id"]
        assert (
            client.post(
                f"{PREFIX}/structure-analyses/{structure}/dependency-analyses"
            ).status_code
            == 201
        )
    kb = create_kb(client, pid, "Mixed code quality")
    resource = f"{PREFIX}/knowledge-bases/{kb['id']}"
    for sha in (base, target):
        assert index(client, resource, sha)["status"] == "completed"
    assert any(
        item["file_path"].startswith(":analysis/")
        for item in client.get(resource + "/documents").json()["items"]
    )
    benchmark = [
        ("order_total()", target, {("app.py", "order_total")}),
        ("process_order(7)", target, {(order, "process_order")}),
        ("services.payment_service.settle(7)", target, {(payment, "settle")}),
        (
            "How does process_order() call its payment dependency?",
            target,
            {(order, "process_order")},
        ),
        (
            "What does process_order() import from services.payment_service?",
            target,
            {(order, "process_order")},
        ),
        (
            "Historical implementation of services.payment_service.settle()",
            base,
            {(payment, "settle")},
        ),
        (
            "Explain order_total() and process_order() using code and analysis",
            target,
            {("app.py", "order_total"), (order, "process_order")},
        ),
        ("services.refund_service.settle()", target, {(refund, "settle")}),
        ("extended_total()", target, {(order, "extended_total")}),
    ]
    metrics = []
    listed = set()
    for question, sha, expected in benchmark:
        result = search(client, resource, sha, query=question, top_k=3)
        actual = [(row["file_path"], row["symbol_name"]) for row in result["results"]]
        matches = set(actual) & expected
        first = next((n for n, row in enumerate(actual, 1) if row in expected), 0)
        metrics.append(
            (len(matches) / len(expected), len(matches) / 3, 1 / first if first else 0)
        )
        assert matches == expected, (question, actual)
        items = result["context"]["items"]
        for item in items:
            if (sha, item["evidence_id"]) in listed:
                continue
            listed.add((sha, item["evidence_id"]))
            assert item["commit_sha"] == sha
            proof = client.get(
                resource
                + f"/documents/{item['document_id']}/chunks/{item['evidence_id']}"
            )
            assert proof.status_code == 200
            raw = proof.json()
            assert raw["metadata"]["project_id"] == pid
            assert raw["metadata"]["commit_sha"] == sha
            assert raw["metadata"]["source_path"] == item["source_path"]
            assert raw["metadata"]["start_line"] == item["start_line"]
            assert raw["content"].startswith(item["content"])
    print(
        "RAG Recall@3, Precision@3, MRR",
        [sum(column) / len(metrics) for column in zip(*metrics, strict=True)],
    )

    one = search(client, resource, target, query="process_order(7)", top_k=1)
    contents = {row["context_role"]: row["content"] for row in one["context"]["items"]}
    assert "return charge(total)" in contents["definition"]
    assert "from services.payment_service import settle as charge" in contents["import"]
    assert "return amount * 3" in contents["dependency"]
    assert one["context"]["code_coverage"]["status"] == "AVAILABLE"
    assert (
        "return amount * 2"
        in search(
            client, resource, base, query="services.payment_service.settle()", top_k=1
        )["context"]["items"][0]["content"]
    )
    ambiguous = search(client, resource, target, query="settle()", top_k=1)["context"]
    assert ambiguous["code_coverage"]["ambiguous_symbols"] == ["settle"]
    assert not any(row["context_role"] == "definition" for row in ambiguous["items"])
    unknown = search(
        client, resource, target, query="Explain nonexistent_total()", top_k=3
    )["context"]
    assert unknown["code_coverage"]["status"] == "UNKNOWN"
    assert unknown["code_coverage"]["missing_symbols"] == ["nonexistent_total"]
    long = search(client, resource, target, query="extended_total()", top_k=1)[
        "context"
    ]
    parts = [row for row in long["items"] if row["context_role"] == "definition"]
    assert len(parts) > 1 and long["code_coverage"]["status"] == "AVAILABLE"
    assert "\n".join(row["content"] for row in parts) == long_source.rstrip()


def test_index_distinguishes_empty_text_unsupported_files_and_parse_failures(
    kb_environment, tmp_path
):
    client, _, _, _, _ = kb_environment
    root = tmp_path / "status"
    root.mkdir()
    git(root, "init", "--template=", "-b", "main")
    (root / "README.md").write_text("# Order notes\nOrder rules.\n", encoding="utf-8")
    (root / "__init__.py").touch()
    (root / "unsupported.bin").write_bytes(b"\x00\xff")
    git(root, "add", "--all")
    git(root, "commit", "-m", "Valid documents and routine exclusions")
    base = git(root, "rev-parse", "HEAD")
    (root / "bad.pdf").write_bytes(b"invalid pdf")
    git(root, "add", "--all")
    git(root, "commit", "-m", "One corrupted document")
    target = git(root, "rev-parse", "HEAD")
    response = client.post(
        PREFIX + "/projects",
        json={"name": "Status fixture", "repository_path": str(root)},
    )
    assert response.status_code == 201
    kb = create_kb(client, response.json()["id"])
    resource = f"{PREFIX}/knowledge-bases/{kb['id']}"

    completed = index(client, resource, base)
    assert completed["status"] == "completed" and completed["progress"] == 100
    assert completed["processed_documents"] == completed["total_documents"] == 2
    assert completed["successful_documents"] == completed["skipped_documents"] == 1
    assert completed["failed_documents"] == 0 and completed["total_chunks"] == 1
    assert [(issue["path"], issue["code"]) for issue in completed["issues"]] == [
        ("__init__.py", "EMPTY_DOCUMENT")
    ]
    repeat = index(client, resource, base)
    assert repeat["status"] == "completed" and repeat["total_chunks"] == 1
    assert repeat["embedded_chunks"] == 0 and repeat["reused_chunks"] == 1

    partial = index(client, resource, target)
    assert partial["status"] == "partial" and partial["progress"] == 100
    assert partial["processed_documents"] == 3
    assert partial["successful_documents"] == partial["failed_documents"] == 1
    assert any(
        item.get("code") == "DOCUMENT_PARSE_FAILED" and item["path"] == "bad.pdf"
        for item in partial["issues"]
    )
    hit = search(client, resource, target, min_similarity=-1, top_k=1)["results"][0]
    assert hit["file_path"] == "README.md" and hit["commit_sha"] == target
    assert hit["metadata"]["source_type"] == "git" and hit["start_line"] == 1
    assert hit["metadata"]["chunk_index"] == 0

    for filename, reason, failures in (
        ("bad.pdf", "PDF", 1),
        ("unsupported.bin", "不支持", 0),
        ("__init__.py", "为空", 0),
    ):
        failed = index(client, resource, target, files=[filename])
        assert failed["status"] == "failed" and failed["successful_documents"] == 0
        assert failed["failed_documents"] == failures
        assert failed["issues"][0]["path"] == filename
        assert reason in failed["issues"][0]["reason"]
    assert not git(root, "--no-optional-locks", "status", "--porcelain")


@pytest.mark.parametrize(
    ("stage", "code"),
    [
        ("embedding", "EMBEDDING_UNAVAILABLE"),
        ("chroma", "KNOWLEDGE_VECTOR_WRITE_FAILED"),
    ],
)
def test_index_operational_failure_keeps_successful_documents(
    kb_environment, monkeypatch, stage, code
):
    client, _, _, fixture, project = kb_environment
    kb = create_kb(client, project)
    resource = f"{PREFIX}/knowledge-bases/{kb['id']}"
    embed = Provider.embed_documents
    upsert = Collection.upsert

    def broken_embedding(provider, texts):
        if any("create_order" in text for text in texts):
            raise AppError(
                "EMBEDDING_UNAVAILABLE", "Synthetic embedding unavailable.", 503
            )
        return embed(provider, texts)

    def broken_upsert(collection, **kwargs):
        upsert(collection, **kwargs)
        if kwargs["metadatas"][0]["file_path"] == ORDER_PATH:
            raise InternalError("Synthetic storage failure after writing")

    if stage == "embedding":
        monkeypatch.setattr(Provider, "embed_documents", broken_embedding)
    else:
        monkeypatch.setattr(Collection, "upsert", broken_upsert)
    failed = index(client, resource, fixture["base"], files=[ORDER_PATH])
    assert failed["status"] == "failed" and failed["failed_documents"] == 1
    assert failed["issues"][0]["code"] == code
    partial = index(client, resource, fixture["base"], files=[ORDER_PATH, "README.md"])
    assert partial["status"] == "partial" and partial["successful_documents"] == 1
    assert partial["failed_documents"] == 1 and partial["skipped_documents"] == 0
    assert (
        partial["issues"][0]["path"] == ORDER_PATH
        and partial["issues"][0]["code"] == code
    )
    stats = client.get(resource + "/statistics").json()
    assert (
        stats["consistent"]
        and stats["chunks"] == stats["vectors"] == partial["total_chunks"]
    )
    response = search(
        client, resource, fixture["base"], query="architecture", min_similarity=-1
    )
    assert {row["file_path"] for row in response["results"]} == {"README.md"}


def test_real_index_query_incremental_history_and_cleanup(kb_environment):
    client, database, settings, fixture, project = kb_environment
    comparison = client.post(
        f"{PREFIX}/projects/{project}/comparisons",
        json={
            "compare_mode": "parent",
            "target_commit": fixture["base"],
        },
    ).json()
    structure = client.post(
        f"{PREFIX}/comparisons/{comparison['comparison_id']}/structure-analyses"
    ).json()
    dep = client.post(
        f"{PREFIX}/structure-analyses/{structure['id']}/dependency-analyses"
    )
    assert dep.status_code == 201
    kb = create_kb(client, project)
    resource = f"{PREFIX}/knowledge-bases/{kb['id']}"
    result = index(client, resource, fixture["base"])
    assert result["status"] == "partial" and result["embedded_chunks"] > 0, result
    assert any(item["path"] == "docs/unsafe.md" for item in result["issues"])
    stats = client.get(resource + "/statistics").json()
    assert (
        stats["consistent"]
        and stats["chunks"] == stats["vectors"] == result["total_chunks"]
    )
    docs = client.get(resource + "/documents").json()["items"]
    assert any(
        item["metadata_json"].get("dependency_analysis_id") == dep.json()["id"]
        for item in docs
    )
    assert all(item["file_path"] != "docs/unsafe.md" for item in docs)
    scope = {
        "document_type": "source_code",
        "language": "python",
        "symbol_type": "method",
    }
    first = search(client, resource, fixture["base"], top_k=1, filters=scope)
    evidence = first["results"][0]
    assert evidence["file_path"] == ORDER_PATH and evidence["start_line"] == 3
    assert evidence["symbol_name"] == "OrderService.create_order"
    assert first["context"]["items"][0]["evidence_id"] == evidence["evidence_id"]
    assert first["context"]["used_chars"] <= settings.agentguard_kb_max_context_chars
    assert (
        search(client, resource, fixture["base"], min_similarity=1, filters=scope)[
            "total"
        ]
        == 0
    )
    assert search(
        client, resource, fixture["base"], filters={"file_path": "README.md"}
    )["total"]
    path = f"/documents/{evidence['document_id']}/chunks/{evidence['evidence_id']}"
    assert (
        client.get(resource + path).json()["metadata"]["commit_sha"] == fixture["base"]
    )
    assert index(client, resource, fixture["base"])["embedded_chunks"] == 0
    job = index(client, resource, fixture["target"])
    assert job["embedded_chunks"] > 0 and job["reused_chunks"] > 0
    second = search(client, resource, top_k=1, filters=scope)["results"][0]
    assert (
        "amount * 2" in second["content"] and second["commit_sha"] == fixture["target"]
    )
    assert evidence["evidence_id"] != second["evidence_id"]
    assert (
        "amount * 2"
        not in search(client, resource, fixture["base"], top_k=1, filters=scope)[
            "results"
        ][0]["content"]
    )
    retired = {"file_path": "docs/retired.txt"}
    assert (
        search(client, resource, fixture["target"], filters=retired, min_similarity=-1)[
            "total"
        ]
        == 0
    )
    assert (
        search(client, resource, fixture["base"], filters=retired, min_similarity=-1)[
            "total"
        ]
        == 1
    )
    assert (
        client.post(
            resource + "/index",
            json={"commit_sha": fixture["target"], "files": ["../x.py"]},
        ).status_code
        == 422
    )
    other_root = build(Path(fixture["root"]).with_name("other"))
    other_project = client.post(
        PREFIX + "/projects",
        json={"name": "Other", "repository_path": other_root["root"]},
    ).json()
    other = create_kb(client, other_project["id"], "Other")
    other_resource = f"{PREFIX}/knowledge-bases/{other['id']}"
    assert other["collection_name"] != kb["collection_name"]
    assert search(client, other_resource, fixture["base"])["total"] == 0
    assert client.get(other_resource + path).status_code == 404
    runtime = client.app.state.knowledge
    with database.session() as session:
        collection = runtime.store.collection(session.get(KnowledgeBase, kb["id"]))
        collection.delete(ids=[evidence["evidence_id"]])
    assert not client.get(
        resource + "/statistics", params={"commit_sha": fixture["base"]}
    ).json()["consistent"]
    fixed = index(client, resource, fixture["base"], "rebuild", files=[ORDER_PATH])
    assert fixed["status"] == "completed" and fixed["embedded_chunks"] > 0
    assert client.get(resource + path).status_code == 200
    assert (
        client.delete(resource + f"/documents/{evidence['document_id']}").status_code
        == 204
    )
    assert client.get(resource + path).status_code == 404
    assert collection.get(ids=[evidence["evidence_id"]], include=[])["ids"] == []
    assert client.get(
        resource + "/statistics", params={"commit_sha": fixture["base"]}
    ).json()["consistent"]
    settings.agentguard_embedding_model_version = "2"
    assert (
        client.post(
            resource + "/search",
            json={"query": "OrderService", "commit_sha": fixture["target"]},
        ).status_code
        == 409
    )
    replacement = create_kb(client, project, "New embedding profile")
    assert replacement["collection_name"] != kb["collection_name"]
    assert client.delete(f"{PREFIX}/projects/{project}").status_code == 204
    assert client.get(resource).status_code == 404
    assert kb["collection_name"] not in [
        item.name for item in runtime.store.client().list_collections()
    ]
    root = Path(fixture["root"])
    assert fixture["snapshot"] == snapshot(root)
    assert not (root / "EXECUTED").exists()


def test_index_cancellation_retry_and_context(kb_environment, monkeypatch):
    client, _, _, fixture, project = kb_environment
    kb = create_kb(client, project, "Cancellation")
    resource = f"{PREFIX}/knowledge-bases/{kb['id']}"
    entered, release = Event(), Event()
    embed = Provider.embed_documents

    def pause(self, batch):
        entered.set()
        assert release.wait(8)
        return embed(self, batch)

    with monkeypatch.context() as context:
        context.setattr(Provider, "embed_documents", pause)
        started = client.post(
            resource + "/index",
            json={"commit_sha": fixture["base"], "files": [ORDER_PATH]},
        )
        assert started.status_code == 202
        job_id = started.json()["id"]
        try:
            assert entered.wait(8)
            assert (
                client.post(
                    resource + "/index", json={"commit_sha": fixture["base"]}
                ).status_code
                == 409
            )
            assert (
                client.post(
                    f"{PREFIX}/knowledge-index-jobs/{job_id}/cancel"
                ).status_code
                == 200
            )
        finally:
            release.set()
        assert wait_task(client, job_id)["status"] == "cancelled"
    retry = client.post(f"{PREFIX}/knowledge-index-jobs/{job_id}/retry")
    assert retry.status_code == 202
    assert wait_task(client, retry.json()["id"])["status"] == "completed"
    failed = index(client, resource, "a" * 40)
    assert failed["status"] == "failed" and failed["error_message"]
    row = search(client, resource, fixture["base"], filters={"symbol_type": "method"})[
        "results"
    ][0]
    limited = build_context([row, row], fixture["base"], 80)
    assert limited["used_chars"] == 80 and limited["truncated"]
    assert len(limited["items"]) == 1


def test_reconcile_after_vector_write_interruption(kb_environment, monkeypatch):
    client, database, _, fixture, project = kb_environment
    kb = create_kb(client, project, "Interrupted publish")
    resource = f"{PREFIX}/knowledge-bases/{kb['id']}"
    store = client.app.state.knowledge.store
    save = store.save

    def interrupted(*args):
        save(*args)
        raise RuntimeError("simulated interruption after Chroma write")

    with monkeypatch.context() as context:
        context.setattr(store, "save", interrupted)
        failed = index(client, resource, fixture["base"], files=[ORDER_PATH])
    assert failed["status"] == "failed"
    assert client.get(resource + "/documents").json()["total"] == 0
    with database.session() as session:
        col = store.collection(session.get(KnowledgeBase, kb["id"]))
        assert col.count() > 0
    assert search(client, resource, fixture["base"])["total"] == 0
    response = client.post(f"{PREFIX}/knowledge-index-jobs/{failed['id']}/retry")
    assert response.status_code == 202, response.text
    repaired = wait_task(client, response.json()["id"])
    assert repaired["status"] == "completed"
    stats = client.get(resource + "/statistics").json()
    assert stats["consistent"] and stats["chunks"] == col.count()


def test_upgrade_preserves_dependency_history(settings, tmp_path):
    settings.agentguard_chroma_dir = tmp_path / "chroma"
    fixture = build(tmp_path / "migration-repo")
    database = Database(settings)
    try:
        database.init_database()
        with database.engine.begin() as connection:
            config = Config(Path(__file__).resolve().parents[1] / "alembic.ini")
            config.attributes["connection"] = connection
            command.upgrade(config, "0004_dependency_analysis")
        with TestClient(create_app(settings)) as client:
            project = client.post(
                PREFIX + "/projects",
                json={
                    "name": "Upgrade preservation",
                    "repository_path": fixture["root"],
                },
            ).json()
            comparison = client.post(
                f"{PREFIX}/projects/{project['id']}/comparisons",
                json={
                    "compare_mode": "parent",
                    "target_commit": fixture["target"],
                },
            ).json()
            structure = client.post(
                f"{PREFIX}/comparisons/{comparison['comparison_id']}/structure-analyses"
            ).json()
            response = client.post(
                f"{PREFIX}/structure-analyses/{structure['id']}/dependency-analyses"
            )
            assert response.status_code == 201, response.text
            previous = response.json()
            assert client.get(PREFIX + "/knowledge-bases").status_code == 503
            migrate(database, compare=True)
            current = client.get(f"{PREFIX}/dependency-analyses/{previous['id']}")
            assert current.status_code == 200 and current.json() == previous
            assert create_kb(client, project["id"])["project_id"] == project["id"]
    finally:
        database.close_database()
