import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from threading import Event, RLock
from time import monotonic

from sqlalchemy import func, inspect, select, update
from sqlalchemy.orm import Session

from app.analyzer.isolation import run_isolated
from app.analyzer.types import ANALYZER_VERSION, PARSER_VERSION, AnalysisError
from app.core.config import Settings
from app.core.database import Database
from app.core.exceptions import AppError
from app.git.commits import resolve_commit
from app.git.reader import GitReader, GitReadError
from app.knowledge.chroma_store import ChromaStore
from app.knowledge.history import analysis_sources
from app.knowledge.loaders import (
    Document,
    DocumentIssue,
    DocumentParseError,
    GitDocumentLoader,
    clean,
    digest,
    files_at,
    read_blob,
)
from app.knowledge.retrieval import compatible_provider
from app.knowledge.splitters import chunks
from app.models.knowledge import KnowledgeBase, KnowledgeDocument, KnowledgeIndexJob
from app.models.project import Project, utc_now
from app.models.structure import CodeSymbolRecord

ACTIVE = ("pending", "running")
INDEX_VERSION = "1"
MAX_ISSUES = 100


class Cancelled(Exception):
    pass


def active_job(session: Session, kb_id: int) -> bool:
    return (
        session.scalar(
            select(KnowledgeIndexJob.id)
            .where(
                KnowledgeIndexJob.knowledge_base_id == kb_id,
                KnowledgeIndexJob.status.in_(ACTIVE),
            )
            .limit(1)
        )
        is not None
    )


def documents_for(kb_id: int, sha: str):
    return select(KnowledgeDocument).where(
        KnowledgeDocument.knowledge_base_id == kb_id,
        KnowledgeDocument.commit_sha == sha,
    )


def collect_symbols(
    session: Session, kb: KnowledgeBase, document: Document, seconds: float
):
    if document.language != "python":
        return []
    symbol = CodeSymbolRecord
    saved = session.scalars(
        select(symbol.payload)
        .where(
            symbol.project_id == kb.project_id,
            symbol.commit_sha == document.commit_sha,
            symbol.file_path == document.file_path,
            symbol.analyzer_version == ANALYZER_VERSION,
            symbol.parser_version == PARSER_VERSION,
        )
        .order_by(symbol.id)
        .limit(2500)
    ).all()
    if saved:
        return saved
    try:
        result, _ = run_isolated(
            {
                "base": {},
                "target": {"source": document.content, "path": document.file_path},
                "limits": {"max_file_bytes": max(document.file_size, 1)},
            },
            min(seconds, 10),
        )
        return result["target_symbols"]
    except AnalysisError:
        return []


@dataclass(frozen=True)
class VectorChunk:
    id: str
    text: str
    input_text: str
    metadata: dict


class KnowledgeRuntime:
    def __init__(self, database: Database, settings: Settings):
        self.database = database
        self.settings = settings
        self.store = ChromaStore(settings.agentguard_chroma_dir)
        self.executor = ThreadPoolExecutor(
            max_workers=settings.agentguard_kb_max_concurrent,
            thread_name_prefix="knowledge",
        )
        self.guard = RLock()
        self.stopping = Event()

    def recover(self) -> None:
        with self.database.session() as session:
            if not inspect(session.connection()).has_table("knowledge_index_jobs"):
                return
            session.execute(
                update(KnowledgeIndexJob)
                .where(KnowledgeIndexJob.status.in_(ACTIVE))
                .values(
                    status="failed",
                    completed_at=utc_now(),
                    error_message="进程结束导致任务中断，可重试恢复。",
                )
            )
            session.commit()

    def stop(self) -> None:
        self.stopping.set()
        self.executor.shutdown(wait=True)

    def submit(self, job_id: int):
        self.executor.submit(self.run, job_id)

    def check(self, session: Session, job: KnowledgeIndexJob, deadline: float) -> None:
        flag = session.scalar(
            select(KnowledgeIndexJob.cancel_requested).where(
                KnowledgeIndexJob.id == job.id
            )
        )
        if flag is None or flag or self.stopping.is_set():
            raise Cancelled()
        if monotonic() >= deadline:
            raise AppError("KNOWLEDGE_JOB_TIMEOUT", "索引任务达到整体时限。", 504)

    def reconcile(self, session: Session, kb: KnowledgeBase, collection, current: int):
        jobs = session.scalars(
            select(KnowledgeIndexJob)
            .where(
                KnowledgeIndexJob.knowledge_base_id == kb.id,
                KnowledgeIndexJob.id != current,
                KnowledgeIndexJob.status.not_in(ACTIVE),
                func.json_array_length(KnowledgeIndexJob.journal) > 0,
            )
            .order_by(KnowledgeIndexJob.id)
        ).all()
        for previous in jobs:
            self.discard_unpublished(session, previous, collection, previous.journal)
        deleting = session.scalars(
            select(KnowledgeDocument).where(
                KnowledgeDocument.knowledge_base_id == kb.id,
                KnowledgeDocument.index_status == "deleting",
            )
        ).all()
        for doc in deleting:
            self.store.delete(collection, doc.chunk_ids)
            session.delete(doc)
            session.commit()

    def discard_unpublished(self, session, job, collection, entries):
        for entry in entries:
            doc = session.scalar(
                documents_for(job.knowledge_base_id, entry["sha"]).where(
                    KnowledgeDocument.file_path == entry["path"],
                    KnowledgeDocument.index_status == "completed",
                )
            )
            published = set(doc.chunk_ids) if doc else set()
            self.store.delete(collection, sorted(set(entry["ids"]) - published))
        job.journal = [entry for entry in job.journal if entry not in entries]
        session.commit()

    def run(self, job_id: int):
        from chromadb.errors import ChromaError

        with self.database.session() as session:
            job = session.get(KnowledgeIndexJob, job_id)
            if not job or job.status != "pending":
                return
            job.status, job.started_at = "running", utc_now()
            session.commit()
            terminal, error_message = "failed", None
            try:
                terminal = self.index(session, job)
            except Cancelled:
                terminal = "cancelled"
            except (AppError, GitReadError) as error:
                error_message = str(error)
            except ChromaError:
                error_message = "ChromaDB 无法访问或校验，索引任务未完成。"
            except Exception:
                error_message = "索引保存失败，可检查向量存储后重试。"
            session.rollback()
            survivor = session.get(KnowledgeIndexJob, job_id)
            if survivor:
                if survivor.cancel_requested and terminal in {"completed", "partial"}:
                    terminal = "cancelled"
                survivor.status, survivor.completed_at = terminal, utc_now()
                survivor.error_message = error_message
                if terminal in {"completed", "partial"}:
                    survivor.progress = 100
                session.commit()

    def index(self, session: Session, job: KnowledgeIndexJob) -> str:
        from chromadb.errors import ChromaError

        kb = session.get(KnowledgeBase, job.knowledge_base_id)
        project = session.get(Project, job.project_id)
        deadline = monotonic() + self.settings.agentguard_kb_timeout_seconds
        self.check(session, job, deadline)
        provider = compatible_provider(self.settings, kb)
        if kb.embedding_provider == "openai" and not job.options["allow_external"]:
            raise AppError(
                "KNOWLEDGE_EXTERNAL_CONSENT_REQUIRED", "本次索引没有外部发送授权。", 403
            )
        collection = self.store.collection(kb, create=True)
        self.reconcile(session, kb, collection, job.id)
        path = project.repository_path
        reader = GitReader(path, self.settings.agentguard_git_timeout_seconds)
        sha = resolve_commit(reader, job.commit_sha)
        if sha != job.commit_sha:
            raise AppError("KNOWLEDGE_COMMIT_INVALID", "指定提交不可用。", 404)
        sources, clipped = files_at(reader, sha)
        selection = set(job.options["files"])
        if selection:
            sources = [item for item in sources if item.path in selection]
        available = {item.path for item in sources}
        reports = (
            list(analysis_sources(session, kb.project_id, sha))
            if job.options["include_analysis"] and not selection
            else []
        )
        reports = [(f":{path}", meta, content) for path, meta, content in reports]
        max_files = self.settings.agentguard_kb_max_files
        unresolved_paths = sorted(selection - available)
        items = (
            [(item.path, item, None) for item in sources]
            + [(name, None, (meta, content)) for name, meta, content in reports]
            + [(name, None, None) for name in unresolved_paths]
        )
        partial = clipped or len(items) > max_files
        if partial:
            job.issues = [
                {"path": "", "reason": "文件清单达到上限，仅处理已读取范围。"}
            ]
        job.total_documents = min(len(items), max_files)
        session.commit()
        existing = {
            item.file_path: item for item in session.scalars(documents_for(kb.id, sha))
        }
        screened_paths: set[str] = set()
        if not partial and not selection:
            active_paths = available | {name for name, *_ in reports}
            for name, old in list(existing.items()):
                if name not in active_paths:
                    self.check(session, job, deadline)
                    self.remove_document(session, collection, old)
                    existing.pop(name)
        blocked = False
        loader = GitDocumentLoader()
        for name, source, report in items[:max_files]:
            self.check(session, job, deadline)
            doc = existing.get(name)
            try:
                if source:
                    if monotonic() >= reader.deadline:
                        reader = GitReader(
                            path,
                            min(
                                self.settings.agentguard_git_timeout_seconds,
                                deadline - monotonic(),
                            ),
                        )
                    raw = read_blob(
                        reader, source, self.settings.agentguard_kb_max_file_bytes
                    )
                    document = loader.load(source, raw, sha)
                    screened_paths.add(name)
                elif report:
                    meta, content = report
                    original_paths = set(meta.get("_source_paths", []))
                    if original_paths - screened_paths:
                        raise DocumentIssue(
                            "历史分析引用未通过本次安全检查的文件，已跳过。"
                        )
                    document = Document(
                        digest(f"{sha}\0{name}"),
                        clean(content),
                        "analysis",
                        name[1:],
                        name,
                        sha,
                        "text",
                        len(content.encode()),
                        "analysis",
                        {
                            key: value
                            for key, value in meta.items()
                            if key != "_source_paths"
                        },
                    )
                else:
                    if doc:
                        self.remove_document(session, collection, doc)
                    raise DocumentIssue(
                        "文件类型不支持。"
                        if not loader.supports(name)
                        else "该版本无此文件，或文件不符合索引规则。"
                    )
                if (
                    not selection
                    and source
                    and document.language != "pdf"
                    and not document.content.strip()
                ):
                    job.skipped_documents += 1
                    self.issue(job, name, "空白文本，无需索引。", code="EMPTY_DOCUMENT")
                else:
                    self.publish(
                        session, job, kb, collection, provider, document, doc, deadline
                    )
            except DocumentParseError as error:
                job.failed_documents += 1
                self.issue(job, name, str(error), code="DOCUMENT_PARSE_FAILED")
            except DocumentIssue as error:
                if doc and doc in session and "敏感" in str(error):
                    self.remove_document(session, collection, doc)
                job.skipped_documents += 1
                blocked = True
                self.issue(job, name, str(error))
            except (AppError, GitReadError, ChromaError) as error:
                if getattr(error, "code", None) == "KNOWLEDGE_JOB_TIMEOUT":
                    raise
                job.failed_documents += 1
                if isinstance(error, ChromaError):
                    self.issue(
                        job,
                        name,
                        "ChromaDB 查询或校验失败。",
                        code="KNOWLEDGE_VECTOR_ACCESS_FAILED",
                    )
                else:
                    self.issue(job, name, str(error), code=getattr(error, "code", None))
                entries = [entry for entry in job.journal if entry["path"] == name]
                if entries:
                    try:
                        self.discard_unpublished(session, job, collection, entries)
                    except ChromaError:
                        self.issue(job, name, "未发布向量将在下次索引时清理。")
            job.processed_documents += 1
            job.progress = min(
                99, int(job.processed_documents * 100 / max(1, job.total_documents))
            )
            session.commit()
        self.check(session, job, deadline)
        if job.successful_documents == 0 and (job.failed_documents or blocked):
            return "failed"
        if job.successful_documents:
            kb.default_commit, kb.status = sha, "ready"
            kb.updated_at = utc_now()
            session.commit()
        return (
            "partial"
            if partial or job.failed_documents or blocked or job.journal
            else "completed"
        )

    @staticmethod
    def issue(job, name, reason, *, code=None):
        if len(job.issues) < MAX_ISSUES:
            issue = {"path": name, "reason": reason}
            if code:
                issue["code"] = code
            job.issues = [*job.issues, issue]

    def vector_chunks(self, kb, document, symbols, budget):
        settings = self.settings
        for index, chunk in enumerate(
            chunks(
                document,
                symbols,
                settings.agentguard_kb_chunk_size,
                settings.agentguard_kb_chunk_overlap,
            )
        ):
            if index >= budget:
                raise DocumentIssue("索引达到 Chunk 数量上限。")
            metadata = {
                **document.metadata,
                **chunk.metadata,
                "project_id": kb.project_id,
                "commit_sha": document.commit_sha,
                "file_path": document.file_path,
                "source_type": document.source_type,
                "source_path": document.source_path,
                "document_type": document.document_type,
                "language": document.language,
                "chunk_type": chunk.chunk_type,
                "start_line": chunk.start_line,
                "end_line": chunk.end_line,
                "chunk_index": index,
                "index_version": kb.index_version,
            }
            metadata = {
                key: value
                for key, value in metadata.items()
                if isinstance(value, (str, bool, int, float))
            }
            context = "\n".join(
                filter(
                    None,
                    (
                        metadata.get("heading_path"),
                        metadata.get("symbol_name"),
                        metadata.get("signature"),
                        chunk.content,
                    ),
                )
            )[:5000]
            clean(context)
            metadata["content_hash"] = digest(chunk.content)
            metadata["embedding_hash"] = digest(context)
            stable = [
                kb.project_id,
                kb.id,
                document.commit_sha,
                document.file_path,
                chunk.chunk_type,
                metadata.get("symbol_key") or metadata.get("heading_path"),
                index,
                metadata["embedding_hash"],
                kb.profile_key,
                kb.index_version,
            ]
            yield VectorChunk(
                digest(json.dumps(stable, ensure_ascii=True)),
                chunk.content,
                context,
                metadata,
            )

    def publish(self, session, job, kb, collection, provider, document, old, deadline):
        from chromadb.errors import ChromaError

        if not document.content.strip():
            raise DocumentIssue("文件为空或没有可提取文本。")
        symbols = collect_symbols(session, kb, document, deadline - monotonic())
        rows = list(
            self.vector_chunks(
                kb,
                document,
                symbols,
                self.settings.agentguard_kb_max_chunks - job.total_chunks,
            )
        )
        if not rows:
            raise DocumentIssue("没有有效 Chunk。")
        ids = [row.id for row in rows]
        present = self.store.present(collection, ids)
        previous = set(old.chunk_ids if old else [])
        journal_entry = {
            "sha": document.commit_sha,
            "path": document.file_path,
            "ids": sorted(set(ids) | previous),
        }
        job.journal = [*job.journal, journal_entry]
        session.commit()
        embedded = 0
        reused = len(present) if not job.options["force"] else 0
        batch = [row for row in rows if row.id not in present or job.options["force"]]
        for start in range(
            0, len(batch), self.settings.agentguard_kb_embedding_batch_size
        ):
            self.check(session, job, deadline)
            current = batch[
                start : start + self.settings.agentguard_kb_embedding_batch_size
            ]
            vectors = (
                {} if job.options["force"] else self.cached_vectors(collection, current)
            )
            missing = {
                row.metadata["embedding_hash"]: row.input_text
                for row in current
                if row.metadata["embedding_hash"] not in vectors
            }
            if missing:
                values = provider.embed_documents(list(missing.values()))
                vectors.update(zip(missing, values, strict=True))
                embedded += len(missing)
            reused += len(current) - len(missing)
            self.check(session, job, deadline)
            self.store.save(
                collection,
                (
                    (
                        row.id,
                        row.text,
                        row.metadata,
                        vectors[row.metadata["embedding_hash"]],
                    )
                    for row in current
                ),
                kb.embedding_dimension,
            )
        if self.store.present(collection, ids) != set(ids):
            raise AppError("KNOWLEDGE_VECTOR_INCOMPLETE", "向量写入校验失败。", 503)
        if not old:
            old = KnowledgeDocument(
                knowledge_base_id=kb.id,
                project_id=kb.project_id,
                commit_sha=document.commit_sha,
                file_path=document.file_path,
            )
            session.add(old)
        old.document_type, old.language = document.document_type, document.language
        old.content_hash, old.file_size = digest(document.content), document.file_size
        old.chunk_count, old.chunk_ids = len(ids), ids
        old.index_status, old.last_indexed_at = "completed", utc_now()
        old.metadata_json = {
            "source_type": document.source_type,
            "source_path": document.source_path,
            **document.metadata,
        }
        job.total_chunks += len(ids)
        job.embedded_chunks += embedded
        job.reused_chunks += reused
        job.successful_documents += 1
        session.commit()
        try:
            self.store.delete(collection, sorted(previous - set(ids)))
        except ChromaError:
            self.issue(job, document.file_path, "旧向量将在下次索引时清理。")
            return
        job.journal = [entry for entry in job.journal if entry != journal_entry]
        session.commit()

    @staticmethod
    def cached_vectors(collection, rows):
        hashes = {row.metadata["embedding_hash"] for row in rows}
        result = collection.get(
            where={"embedding_hash": {"$in": sorted(hashes)}},
            include=["embeddings", "metadatas"],
            limit=len(hashes) * 4,
        )
        if not result["ids"]:
            return {}
        return {
            metadata["embedding_hash"]: vector.tolist()
            for metadata, vector in zip(
                result["metadatas"], result["embeddings"], strict=True
            )
        }

    def remove_document(self, session, collection, doc):
        ids = doc.chunk_ids
        doc.index_status = "deleting"
        session.commit()
        self.store.delete(collection, ids)
        session.delete(doc)
        session.commit()
