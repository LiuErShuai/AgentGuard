from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.knowledge.embeddings import model_info
from app.models.knowledge import KnowledgeBase, KnowledgeDocument, KnowledgeIndexJob
from app.models.project import Project
from app.services.knowledge_indexer import (
    ACTIVE,
    INDEX_VERSION,
    KnowledgeRuntime,
    active_job,
)


def missing(kind: str, label: str) -> AppError:
    return AppError(f"KNOWLEDGE_{kind}_NOT_FOUND", f"找不到该{label}。", 404)


def page(session: Session, stmt, query) -> dict:
    total = (
        session.scalar(select(func.count()).select_from(stmt.order_by(None).subquery()))
        or 0
    )
    items = session.scalars(
        stmt.offset((query.page - 1) * query.page_size).limit(query.page_size)
    ).all()
    return {
        "items": items,
        "total": total,
        "page": query.page,
        "page_size": query.page_size,
    }


class KnowledgeService:
    def __init__(self, session: Session, runtime: KnowledgeRuntime):
        self.session = session
        self.runtime = runtime

    def get(self, kb_id: int, *, allow_deleting=False) -> KnowledgeBase:
        kb = self.session.get(KnowledgeBase, kb_id)
        if not kb:
            raise missing("BASE", "知识库")
        if kb.status == "deleting" and not allow_deleting:
            raise AppError("KNOWLEDGE_DELETING", "知识库正在清理。可重试删除。", 409)
        return kb

    def create(self, payload) -> KnowledgeBase:
        with self.runtime.guard:
            if not self.session.get(Project, payload.project_id):
                raise missing("PROJECT", "项目")
            info = model_info(self.runtime.settings)
            kb = KnowledgeBase(
                **payload.model_dump(),
                embedding_provider=info.provider,
                embedding_model=info.model,
                embedding_dimension=info.dimension,
                embedding_model_version=info.version,
                normalization=info.normalization,
                profile_key=info.key,
                collection_name=f"ag-kb-{payload.project_id}-{uuid4().hex[:24]}",
                index_version=INDEX_VERSION,
            )
            self.session.add(kb)
            self.session.commit()
            return kb

    def update(self, kb_id, payload):
        kb = self.get(kb_id)
        for key, value in payload.model_dump(exclude_unset=True).items():
            if key != "name" or value is not None:
                setattr(kb, key, value)
        self.session.commit()
        return kb

    def list(self, query) -> dict:
        stmt = select(KnowledgeBase).order_by(KnowledgeBase.id.desc())
        if query.project_id is not None:
            stmt = stmt.where(KnowledgeBase.project_id == query.project_id)
        return page(self.session, stmt, query)

    def ensure_idle(self, kb_id: int) -> None:
        if active_job(self.session, kb_id):
            raise AppError("KNOWLEDGE_JOB_ACTIVE", "该知识库有进行中的任务。", 409)

    def delete(self, kb_id: int):
        with self.runtime.guard:
            kb = self.get(kb_id, allow_deleting=True)
            self.ensure_idle(kb_id)
            self.delete_collection(kb)

    def delete_collection(self, kb: KnowledgeBase):
        kb.status = "deleting"
        self.session.commit()
        self.runtime.store.drop(kb.collection_name)
        self.session.delete(kb)
        self.session.commit()

    def clear_project(self, project_id: int):
        bases = self.session.scalars(
            select(KnowledgeBase).where(KnowledgeBase.project_id == project_id)
        ).all()
        for kb in bases:
            self.ensure_idle(kb.id)
        for kb in bases:
            self.delete_collection(kb)

    def stats(self, kb_id: int, commit: str | None) -> dict:
        kb = self.get(kb_id)
        doc = KnowledgeDocument
        sha = commit or kb.default_commit
        filters = [
            doc.knowledge_base_id == kb.id,
            doc.commit_sha == sha,
            doc.index_status == "completed",
        ]
        manifests = self.session.scalars(select(doc.chunk_ids).where(*filters)).all()
        chunks = sum(map(len, manifests))
        vector_count = 0
        if chunks:
            try:
                col = self.runtime.store.collection(kb)
            except AppError as error:
                if error.code != "KNOWLEDGE_VECTOR_MISSING":
                    raise
            else:
                batch = []
                for ids in manifests:
                    batch.extend(ids)
                    if len(batch) >= 256:
                        vector_count += len(self.runtime.store.present(col, batch))
                        batch.clear()
                vector_count += len(self.runtime.store.present(col, batch))
        versions = self.session.scalars(
            select(doc.commit_sha)
            .where(
                doc.knowledge_base_id == kb.id,
                doc.index_status == "completed",
            )
            .group_by(doc.commit_sha)
            .order_by(func.max(doc.last_indexed_at).desc())
            .limit(100)
        ).all()
        return {
            "commit_sha": sha,
            "documents": len(manifests),
            "chunks": chunks,
            "vectors": vector_count,
            "consistent": chunks == vector_count,
            "commits": versions,
            "last_indexed_at": self.session.scalar(
                select(func.max(doc.last_indexed_at)).where(*filters)
            ),
        }

    def documents(self, kb_id: int, query):
        kb = self.get(kb_id)
        doc = KnowledgeDocument
        filters = [doc.knowledge_base_id == kb.id, doc.index_status == "completed"]
        if query.commit_sha or kb.default_commit:
            filters.append(doc.commit_sha == (query.commit_sha or kb.default_commit))
        if query.document_type:
            filters.append(doc.document_type == query.document_type)
        if query.keyword:
            filters.append(doc.file_path.contains(query.keyword, autoescape=True))
        return page(
            self.session,
            select(doc).where(*filters).order_by(doc.file_path, doc.id),
            query,
        )

    def document(
        self, kb_id: int, doc_id: int, *, allow_deleting=False
    ) -> KnowledgeDocument:
        self.get(kb_id)
        doc = self.session.get(KnowledgeDocument, doc_id)
        if (
            not doc
            or doc.knowledge_base_id != kb_id
            or (not allow_deleting and doc.index_status != "completed")
        ):
            raise missing("DOCUMENT", "文档")
        return doc

    def delete_document(self, kb_id: int, doc_id: int):
        with self.runtime.guard:
            kb = self.get(kb_id)
            self.ensure_idle(kb_id)
            doc = self.document(kb_id, doc_id, allow_deleting=True)
            try:
                col = self.runtime.store.collection(kb)
            except AppError as error:
                if error.code != "KNOWLEDGE_VECTOR_MISSING":
                    raise
                self.session.delete(doc)
                self.session.commit()
            else:
                self.runtime.remove_document(self.session, col, doc)

    def evidence(self, kb_id: int, doc_id: int, chunk_id: str):
        doc = self.document(kb_id, doc_id)
        if chunk_id not in doc.chunk_ids:
            raise missing("EVIDENCE", "分块证据")
        col = self.runtime.store.collection(self.get(kb_id))
        result = col.get(ids=[chunk_id], include=["documents", "metadatas"])
        if not result["ids"]:
            raise AppError("KNOWLEDGE_VECTOR_MISSING", "分块缺失，请重建索引。", 409)
        return {
            "evidence_id": chunk_id,
            "content": result["documents"][0],
            "metadata": result["metadatas"][0],
        }

    def start(self, kb_id: int, options: dict):
        with self.runtime.guard:
            kb = self.get(kb_id)
            self.ensure_idle(kb_id)
            if kb.embedding_provider == "openai" and not options["allow_external"]:
                raise AppError(
                    "KNOWLEDGE_EXTERNAL_CONSENT_REQUIRED",
                    "请授权发送所选提交的筛选后文本及查询到配置的服务。",
                    403,
                )
            sha = options["commit_sha"]
            job = KnowledgeIndexJob(
                knowledge_base_id=kb.id,
                project_id=kb.project_id,
                commit_sha=sha,
                options=options,
            )
            self.session.add(job)
            try:
                self.session.commit()
            except IntegrityError as error:
                self.session.rollback()
                raise AppError(
                    "KNOWLEDGE_JOB_ACTIVE", "该知识库已有进行中的任务。", 409
                ) from error
            self.runtime.submit(job.id)
            return job

    def job(self, job_id: int):
        job = self.session.get(KnowledgeIndexJob, job_id)
        if not job:
            raise missing("JOB", "索引任务")
        return job

    def jobs(self, kb_id: int, query):
        self.get(kb_id)
        return page(
            self.session,
            select(KnowledgeIndexJob)
            .where(KnowledgeIndexJob.knowledge_base_id == kb_id)
            .order_by(KnowledgeIndexJob.id.desc()),
            query,
        )

    def cancel(self, job_id: int):
        job = self.job(job_id)
        if job.status in ACTIVE:
            job.cancel_requested = True
            if job.status == "pending":
                # The worker performs the terminal transition after seeing the request.
                job.error_message = "已请求取消。"
            self.session.commit()
        return job

    def retry(self, job_id: int, allow_external: bool):
        job = self.job(job_id)
        if job.status not in {"failed", "partial", "cancelled"}:
            raise AppError(
                "KNOWLEDGE_RETRY_INVALID", "只有失败、部分完成或取消的任务可重试。", 409
            )
        return self.start(
            job.knowledge_base_id, {**job.options, "allow_external": allow_external}
        )
