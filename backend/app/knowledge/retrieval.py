from collections.abc import Iterable

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.exceptions import AppError
from app.knowledge.chroma_store import ChromaStore, conditions
from app.knowledge.code_context import (
    build_code_context,
    query_names,
    query_targets,
    symbol_match,
)
from app.knowledge.embeddings import Provider, terms
from app.knowledge.loaders import PRIVATE_CONTENT, digest, safe_path
from app.models.knowledge import KnowledgeBase, KnowledgeDocument
from app.models.structure import CodeSymbolRecord


def rerank(query: str, candidates: Iterable[dict]) -> list[dict]:
    words = set(terms(query))
    names = set(query_names(query))
    denominator = max(1, len(words))
    output = []
    seen = set()
    for row in sorted(
        candidates, key=lambda item: (-item["similarity"], item["evidence_id"])
    ):
        metadata = row["metadata"]
        content = (
            metadata["file_path"],
            metadata.get("symbol_key"),
            digest(" ".join(row["content"].split())),
        )
        if content in seen:
            continue
        seen.add(content)
        content_match = len(words.intersection(terms(row["content"]))) / denominator
        location = f"{metadata.get('symbol_name', '')} {metadata['file_path']}"
        location_match = len(words.intersection(terms(location))) / denominator
        boost = 0.02 if metadata["document_type"] == "source_code" else 0
        score = (
            0.8 * row["similarity"]
            + 0.12 * content_match
            + 0.06 * location_match
            + boost
            + 0.45 * symbol_match(metadata, names)
            + (0.25 if metadata["file_path"] in query else 0)
            - (0.09 if metadata.get("source_type") == "analysis" else 0)
        )
        output.append({**row, "score": round(score, 6)})
    return sorted(
        output,
        key=lambda item: (
            not symbol_match(item["metadata"], names),
            -item["score"],
            item["evidence_id"],
        ),
    )


def build_context(
    rows: Iterable[dict], sha: str, max_chars: int, coverage=None
) -> dict:
    items, used, seen = [], 0, set()
    truncated = False
    required_lost = False
    for row in rows:
        metadata = row["metadata"]
        text_hash = (
            metadata["source_path"],
            metadata["start_line"],
            digest(row["content"]),
        )
        if metadata["commit_sha"] != sha or text_hash in seen:
            continue
        label = (
            f"{metadata['source_path']}:{metadata['start_line']}"
            f"-{metadata['end_line']}@{sha}"
        )
        remaining = max_chars - used - len(label)
        if remaining <= 0:
            truncated = True
            required_lost |= row.get("context_role") in {
                "definition",
                "dependency",
                "import",
            }
            continue
        text = row["content"][:remaining]
        partial = len(text) != len(row["content"])
        required_lost |= partial and row.get("context_role") in {
            "definition",
            "dependency",
            "import",
        }
        truncated |= partial
        items.append(
            {
                "content": text,
                "source_path": metadata["source_path"],
                "commit_sha": sha,
                "start_line": metadata["start_line"],
                "end_line": (
                    min(metadata["end_line"], metadata["start_line"] + text.count("\n"))
                    if partial
                    else metadata["end_line"]
                ),
                "symbol_name": metadata.get("symbol_name"),
                "chunk_type": metadata["chunk_type"],
                "relevance_score": row["score"],
                "evidence_id": row["evidence_id"],
                **({"document_id": row["document_id"]} if "document_id" in row else {}),
                **(
                    {"context_role": row["context_role"]}
                    if "context_role" in row
                    else {}
                ),
                "partial": partial
                or metadata.get("partial_symbol", False)
                or metadata.get("incomplete", False),
            }
        )
        seen.add(text_hash)
        used += len(text) + len(label)
    context = {
        "items": items,
        "used_chars": used,
        "truncated": truncated,
        "trust": "untrusted_evidence",
    }
    if coverage is not None:
        context["code_coverage"] = {
            **coverage,
            "status": "UNKNOWN" if required_lost else coverage["status"],
            "budget_limited": required_lost,
        }
    return context


def published_rows(session, scope, rows, kb, sha):
    document = KnowledgeDocument
    rows = list(rows)
    paths = {metadata["file_path"] for _, _, metadata, _ in rows}
    manifests = {
        path: (doc_id, set(chunk_ids))
        for doc_id, path, chunk_ids in session.execute(
            select(document.id, document.file_path, document.chunk_ids).where(
                *scope, document.file_path.in_(paths)
            )
        )
    }
    for evidence, content, metadata, distance in rows:
        path = metadata["file_path"]
        document_id, ids = manifests.get(path, (None, set()))
        if (
            evidence not in ids
            or metadata.get("project_id") != kb.project_id
            or metadata.get("commit_sha") != sha
            or (metadata.get("source_type") == "git" and not safe_path(path))
            or (
                metadata.get("content_hash") is not None
                and metadata["content_hash"] != digest(content)
            )
            or PRIVATE_CONTENT.search(content)
        ):
            continue
        yield {
            "content": content,
            "document_id": document_id,
            "file_path": path,
            "start_line": metadata["start_line"],
            "end_line": metadata["end_line"],
            "symbol_name": metadata.get("symbol_name"),
            "commit_sha": sha,
            "similarity": max(-1, min(1, 1 - distance))
            if distance is not None
            else None,
            "distance": distance,
            "evidence_id": evidence,
            "metadata": metadata,
        }


def compatible_provider(settings: Settings, kb: KnowledgeBase) -> Provider:
    provider = Provider(settings)
    if provider.get_model_info().key != kb.profile_key:
        raise AppError(
            "EMBEDDING_MODEL_CHANGED",
            "当前模型与知识库不兼容。请为当前模型创建新知识库。",
            409,
        )
    return provider


def retrieve(
    session: Session, store: ChromaStore, settings: Settings, kb: KnowledgeBase, request
) -> dict:
    sha = request.commit_sha or kb.default_commit
    top = request.top_k or min(
        settings.agentguard_kb_top_k, settings.agentguard_kb_max_top_k
    )
    if top > settings.agentguard_kb_max_top_k:
        raise AppError("KNOWLEDGE_TOP_K_LIMIT", "Top-K 超过服务上限。", 422)
    if PRIVATE_CONTENT.search(request.query):
        raise AppError("KNOWLEDGE_SENSITIVE_QUERY", "查询中包含疑似敏感内容。", 422)
    targets = query_targets(request.query)
    empty_coverage = (
        {
            "status": "UNKNOWN",
            "missing_symbols": targets,
            "ambiguous_symbols": [],
            "incomplete_symbols": [],
        }
        if targets and request.filters.document_type in {None, "source_code"}
        else None
    )
    empty = {
        "query": request.query,
        "commit_sha": sha,
        "results": [],
        "total": 0,
        "warnings": [],
        "context": build_context([], sha, 0, empty_coverage),
    }
    if not sha:
        return {**empty, "warnings": ["知识库尚无默认索引版本。"]}
    document = KnowledgeDocument
    scope = [
        document.knowledge_base_id == kb.id,
        document.project_id == kb.project_id,
        document.commit_sha == sha,
        document.index_status == "completed",
    ]
    if session.scalar(select(document.id).where(*scope).limit(1)) is None:
        return {**empty, "warnings": ["所选提交没有已发布索引。"]}
    provider = compatible_provider(settings, kb)
    if kb.embedding_provider == "openai" and not request.allow_external:
        raise AppError(
            "KNOWLEDGE_EXTERNAL_CONSENT_REQUIRED",
            "请授权发送本次查询文本到配置的 Embedding 服务。",
            403,
        )
    collection = store.collection(kb)
    where = conditions(
        project_id=kb.project_id, commit_sha=sha, **request.filters.model_dump()
    )
    version_scope = conditions(project_id=kb.project_id, commit_sha=sha)
    if not collection.get(where=version_scope, limit=1, include=[])["ids"]:
        raise AppError(
            "KNOWLEDGE_VECTOR_MISSING", "找不到已发布的向量，请重建此版本。", 409
        )
    embedding = provider.embed_query(request.query)
    size = min(max(20, top * 6), 200)

    def nearest(filter_):
        match = collection.query(
            query_embeddings=[embedding],
            n_results=size,
            where=filter_,
            include=["documents", "metadatas", "distances"],
        )
        return zip(
            *(match[key][0] for key in ("ids", "documents", "metadatas", "distances")),
            strict=True,
        )

    raw = {row[0]: row for row in nearest(where)}
    names = query_names(request.query)
    if names and request.filters.document_type in {None, "source_code"}:
        short = {name.rsplit(".", 1)[-1] for name in names}
        symbol = CodeSymbolRecord
        legacy = session.scalars(
            select(symbol.qualified_name)
            .where(
                symbol.project_id == kb.project_id,
                symbol.commit_sha == sha,
                func.json_extract(symbol.payload, "$.name").in_(short),
            )
            .distinct()
            .order_by(symbol.qualified_name)
            .limit(64)
        )
        exact = sorted(short | set(names) | set(legacy))
        symbols = {
            "$or": [
                {"symbol_name": {"$in": exact}},
                {"symbol_short_name": {"$in": exact}},
            ]
        }
        raw.update((row[0], row) for row in nearest({"$and": [where, symbols]}))
    published = list(published_rows(session, scope, raw.values(), kb, sha))
    warnings = ["已忽略未发布或已移除的候选向量。"] if len(published) < len(raw) else []
    ranked = rerank(
        request.query,
        (row for row in published if row["similarity"] >= request.min_similarity),
    )
    results = ranked[:top]

    def fetch(**fields):
        extra = conditions(**fields)
        found = collection.get(
            where={"$and": [where, extra, {"document_type": "source_code"}]},
            limit=17,
            include=["documents", "metadatas"],
        )
        return [
            {**row, "score": None}
            for row in published_rows(
                session,
                scope,
                zip(
                    found["ids"],
                    found["documents"],
                    found["metadatas"],
                    [None] * len(found["ids"]),
                    strict=True,
                ),
                kb,
                sha,
            )
        ]

    rows, coverage = (
        build_code_context(
            request.query,
            results,
            ranked,
            fetch,
            explicit_path=request.filters.file_path,
        )
        if request.filters.document_type in {None, "source_code"}
        else (results, None)
    )
    context = build_context(
        rows, sha, settings.agentguard_kb_max_context_chars, coverage
    )
    if context.get("code_coverage", {}).get("status") == "UNKNOWN":
        warnings.append("目标代码证据不完整或存在歧义，缺失事实应标为 UNKNOWN。")
    return {
        **empty,
        "results": results,
        "total": len(results),
        "warnings": warnings,
        "context": context,
    }
