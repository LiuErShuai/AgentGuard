from collections.abc import Iterable
from pathlib import Path
from threading import Lock

from app.core.exceptions import AppError
from app.models.knowledge import KnowledgeBase


def conditions(**values):
    fields = [{key: value} for key, value in values.items() if value is not None]
    return {"$and": fields} if len(fields) > 1 else fields[0] if fields else None


class ChromaStore:
    def __init__(self, path: Path):
        self.path = path
        self._client = None
        self._lock = Lock()

    def client(self):
        with self._lock:
            if self._client is None:
                import chromadb
                from chromadb.config import Settings

                self.path.mkdir(mode=0o700, exist_ok=True, parents=True)
                self._client = chromadb.PersistentClient(
                    path=str(self.path),
                    settings=Settings(anonymized_telemetry=False),
                )
            return self._client

    @staticmethod
    def metadata(kb: KnowledgeBase) -> dict:
        return {
            "project_id": kb.project_id,
            "knowledge_base_id": kb.id,
            "profile_key": kb.profile_key,
            "model_name": kb.embedding_model,
            "vector_dimension": kb.embedding_dimension,
            "model_version": kb.embedding_model_version,
            "normalization": kb.normalization,
            "index_version": kb.index_version,
            "version_scope": "commit_sha metadata",
        }

    def collection(self, kb: KnowledgeBase, *, create=False):
        from chromadb.errors import NotFoundError

        expected = self.metadata(kb)
        try:
            collection = self.client().get_collection(
                kb.collection_name, embedding_function=None
            )
        except NotFoundError:
            if not create:
                raise AppError(
                    "KNOWLEDGE_VECTOR_MISSING", "向量集合缺失，请重建此版本索引。", 409
                ) from None
            collection = self.client().get_or_create_collection(
                kb.collection_name,
                metadata=expected,
                embedding_function=None,
                configuration={"hnsw": {"space": "cosine"}},
            )
        if collection.metadata != expected:
            raise AppError(
                "KNOWLEDGE_VECTOR_PROFILE_MISMATCH", "向量集合与知识库模型不匹配。", 409
            )
        return collection

    def drop(self, name: str) -> None:
        from chromadb.errors import NotFoundError

        try:
            self.client().delete_collection(name)
        except NotFoundError:
            pass

    @staticmethod
    def present(collection, ids: list[str]) -> set[str]:
        return {
            item
            for start in range(0, len(ids), 256)
            for item in collection.get(ids=ids[start : start + 256], include=[])["ids"]
        }

    @staticmethod
    def delete(collection, ids: list[str]) -> None:
        for start in range(0, len(ids), 256):
            collection.delete(ids=ids[start : start + 256])

    @staticmethod
    def save(
        collection, rows: Iterable[tuple[str, str, dict, list[float]]], dimension: int
    ):
        from chromadb.errors import ChromaError

        items = list(rows)
        if not items:
            return
        ids, docs, metadata, embeddings = map(list, zip(*items, strict=True))
        if any(len(vector) != dimension for vector in embeddings):
            raise AppError(
                "EMBEDDING_INVALID_VECTOR", "向量维度与目标集合不匹配。", 502
            )
        try:
            collection.upsert(
                ids=ids, documents=docs, metadatas=metadata, embeddings=embeddings
            )
        except (ChromaError, ValueError) as error:
            raise AppError(
                "KNOWLEDGE_VECTOR_WRITE_FAILED", "ChromaDB 无法写入向量或元数据。", 503
            ) from error
