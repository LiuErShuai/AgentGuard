from collections.abc import Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.exceptions import AppError
from app.knowledge.chroma_store import ChromaStore, conditions
from app.knowledge.embeddings import Provider, terms
from app.knowledge.loaders import PRIVATE_CONTENT, digest
from app.models.knowledge import KnowledgeBase, KnowledgeDocument


def rerank(query: str, candidates: Iterable[dict]) -> list[dict]:
    words = set(terms(query))
    denominator = max(1, len(words))
    output = []
    seen = set()
    for row in sorted(
        candidates, key=lambda item: (-item["similarity"], item["evidence_id"])
    ):
        metadata = row["metadata"]
        content = digest(" ".join(row["content"].split()))
        if content in seen:
            continue
        seen.add(content)
        content_match = len(words.intersection(terms(row["content"]))) / denominator
        names = f"{metadata.get('symbol_name', '')} {metadata['file_path']}"
        location_match = len(words.intersection(terms(names))) / denominator
        boost = 0.02 if metadata["document_type"] == "source_code" else 0
        score = (
            0.8 * row["similarity"]
            + 0.12 * content_match
            + 0.06 * location_match
            + boost
        )
        output.append({**row, "score": round(score, 6)})
    return sorted(output, key=lambda item: (-item["score"], item["evidence_id"]))


def build_context(rows: Iterable[dict], sha: str, max_chars: int) -> dict:
    items, used, seen = [], 0, set()
    truncated = False
    for row in rows:
        metadata = row["metadata"]
        text_hash = digest(row["content"])
        if metadata["commit_sha"] != sha or text_hash in seen:
            continue
        label = (
            f"{metadata['source_path']}:{metadata['start_line']}"
            f"-{metadata['end_line']}@{sha}"
        )
        remaining = max_chars - used - len(label)
        if remaining <= 0:
            truncated = True
            break
        text = row["content"][:remaining]
        partial = len(text) != len(row["content"])
        truncated |= partial
        items.append(
            {
                "content": text,
                "source_path": metadata["source_path"],
                "commit_sha": sha,
                "start_line": metadata["start_line"],
                "end_line": metadata["end_line"],
                "symbol_name": metadata.get("symbol_name"),
                "chunk_type": metadata["chunk_type"],
                "relevance_score": row["score"],
                "evidence_id": row["evidence_id"],
                "partial": partial
                or metadata.get("partial_symbol", False)
                or metadata.get("incomplete", False),
            }
        )
        seen.add(text_hash)
        used += len(text) + len(label)
    return {
        "items": items,
        "used_chars": used,
        "truncated": truncated,
        "trust": "untrusted_evidence",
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
    empty = {
        "query": request.query,
        "commit_sha": sha,
        "results": [],
        "total": 0,
        "warnings": [],
        "context": build_context([], sha, 0),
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
    raw = collection.query(
        query_embeddings=[provider.embed_query(request.query)],
        n_results=min(max(20, top * 6), 200),
        where=where,
        include=["documents", "metadatas", "distances"],
    )
    metadata_list = raw["metadatas"][0]
    paths = {item["file_path"] for item in metadata_list}
    manifests = {
        path: (doc_id, set(chunk_ids))
        for doc_id, path, chunk_ids in session.execute(
            select(document.id, document.file_path, document.chunk_ids).where(
                *scope, document.file_path.in_(paths)
            )
        )
    }
    warnings = []
    candidates = []
    for evidence, content, metadata, distance in zip(
        raw["ids"][0],
        raw["documents"][0],
        metadata_list,
        raw["distances"][0],
        strict=True,
    ):
        path = metadata["file_path"]
        document_id, ids = manifests.get(path, (None, set()))
        if evidence not in ids:
            if not warnings:
                warnings.append("已忽略未发布或已移除的候选向量。")
            continue
        similarity = max(-1, min(1, 1 - distance))
        if similarity < request.min_similarity:
            continue
        candidates.append(
            {
                "content": content,
                "document_id": document_id,
                "file_path": path,
                "start_line": metadata["start_line"],
                "end_line": metadata["end_line"],
                "symbol_name": metadata.get("symbol_name"),
                "commit_sha": sha,
                "similarity": similarity,
                "distance": distance,
                "evidence_id": evidence,
                "metadata": metadata,
            }
        )
    results = rerank(request.query, candidates)[:top]
    return {
        **empty,
        "results": results,
        "total": len(results),
        "warnings": warnings,
        "context": build_context(
            results, sha, settings.agentguard_kb_max_context_chars
        ),
    }
