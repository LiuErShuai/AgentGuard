# AgentGuard V1.0 — Phase 07 RAG 项目知识库开发任务书

## 1. 项目基本信息

| 项目 | 内容 |
|---|---|
| 项目名称 | AgentGuard |
| 开发阶段 | Phase 07 |
| 阶段名称 | RAG 项目知识库建设 |
| 前置阶段 | Phase 01～06 |
| 核心技术 | ChromaDB、Embedding、RAG |
| 后端 | Python 3.11+、FastAPI |
| 数据库 | SQLite、SQLAlchemy |
| 前端 | Vue 3、JavaScript |
| 核心任务 | 项目知识索引与向量检索 |
| 开发环境 | Windows |

本期必须复用前六期已经完成的工程能力。

开发前阅读：

- AGENTS.md
- README.md
- docs/development/Phase-01.md 至 Phase-06.md
- docs/acceptance/Phase-01-summary.md 至 Phase-06-summary.md
- docs/architecture/database-design.md
- docs/architecture/static-analysis-design.md
- docs/architecture/dependency-analysis-design.md

重点检查：

- Project 数据模型。
- Git Commit 数据模型。
- AST 分析结果。
- CodeSymbol 数据结构。
- DependencyAnalysis 数据结构。
- 已有任务管理机制。
- 数据库迁移机制。
- FastAPI 路由规范。
- 前端 API 和 Pinia 规范。

实际开发以已有工程为准。

不得重复开发已有的 Git、AST、依赖分析能力。

所有外部配置通过 Windows 系统环境变量提供。

禁止创建或使用 .env、.env.example 文件。

本期只完成 Phase 07，不提前开发 LangChain、LangGraph 和 Agent。

## 2. 本期开发目标

建设 AgentGuard 项目级 RAG 知识库。

实现：

1. 项目知识库管理。
2. 文档加载器。
3. Python 源代码加载。
4. Markdown 文档加载。
5. README 文档加载。
6. 项目架构文档加载。
7. 历史开发总结加载。
8. 文档过滤。
9. 文档内容清洗。
10. 代码语义切分。
11. 文档语义切分。
12. Metadata 提取。
13. Embedding 模型统一接口。
14. 批量文本向量化。
15. ChromaDB 本地持久化。
16. 文档向量索引。
17. 增量索引。
18. 删除文档索引。
19. Git Commit 版本隔离。
20. Top-K 向量检索。
21. Metadata Filtering。
22. 相似度阈值过滤。
23. 检索结果排序。
24. 检索结果来源追踪。
25. RAG Retriever。
26. RAG 查询 API。
27. 知识库管理 API。
28. 前端知识库管理页面。
29. 前端检索测试页面。
30. 自动化测试。

本期的 RAG 重点是可靠的知识检索和上下文组装。

不要求本期调用大模型生成最终答案。

## 3. 技术选型

### 向量数据库

ChromaDB：

- PersistentClient。
- Collection。
- add。
- update。
- upsert。
- delete。
- query。
- get。
- Metadata Filtering。

使用本地持久化模式。

禁止每次启动服务都创建临时内存数据库。

### Embedding

设计统一 Embedding Provider 接口。

支持：

- OpenAI 兼容 Embedding API。
- 本地 Embedding 模型适配接口。

具体模型由系统环境变量配置。

注意：

DeepSeek Chat API 不应被默认视为 Embedding 服务。

Embedding Provider 必须独立于未来的 DeepSeek Chat Provider。

必须记录：

- provider。
- model_name。
- vector_dimension。
- model_version。
- normalization 配置。

不同模型产生的向量不能混在同一个 Collection 中。

切换 Embedding 模型时应使用新的索引版本或 Collection。

### 文档处理

优先复用已有 Python AST 数据和 Git 历史文件读取工具。

本期不强制引入完整 LangChain 文档处理链路。

Document Loader、Text Splitter 和 Retriever 应设计成独立模块，为 Phase 08 LangChain 接入预留适配能力。

## 4. 工程目录规划

建议新增：

backend/app/knowledge/

```text
knowledge/
├── __init__.py
├── types.py
├── registry.py
├── loaders/
│   ├── __init__.py
│   ├── base.py
│   ├── python_loader.py
│   ├── markdown_loader.py
│   ├── text_loader.py
│   └── repository_loader.py
├── splitters/
│   ├── __init__.py
│   ├── base.py
│   ├── code_splitter.py
│   ├── markdown_splitter.py
│   └── recursive_splitter.py
├── embeddings/
│   ├── __init__.py
│   ├── base.py
│   ├── registry.py
│   ├── openai_compatible.py
│   └── local_provider.py
├── vector_store/
│   ├── __init__.py
│   ├── base.py
│   ├── chroma_store.py
│   └── collection_manager.py
├── indexing/
│   ├── __init__.py
│   ├── index_service.py
│   ├── incremental.py
│   └── fingerprint.py
├── retrieval/
│   ├── __init__.py
│   ├── retriever.py
│   ├── filters.py
│   ├── reranker.py
│   └── context_builder.py
├── exceptions.py
└── utils.py
```

数据库：

- knowledge_base.py
- knowledge_document.py
- knowledge_index_job.py

API：

- knowledge_bases.py
- knowledge_search.py
- knowledge_indexing.py

业务服务：

- knowledge_service.py
- indexing_service.py
- retrieval_service.py

前端：

```text
frontend/src/
├── api/
│   └── knowledge.js
├── stores/
│   └── knowledge.js
├── views/
│   └── knowledge/
│       ├── KnowledgeBase.vue
│       ├── KnowledgeDocuments.vue
│       ├── KnowledgeSearch.vue
│       └── KnowledgeDetail.vue
└── components/
    └── knowledge/
        ├── KnowledgeStatistics.vue
        ├── IndexingProgress.vue
        ├── DocumentList.vue
        ├── SearchInput.vue
        ├── SearchResultList.vue
        ├── SearchResultItem.vue
        └── MetadataDetail.vue
```

以上目录允许适配已有工程。

不得为了符合目录结构创建无实际用途的空文件。

## 5. 任务 07.01：知识库数据模型

设计 KnowledgeBase。

至少包含：

- id。
- project_id。
- name。
- description。
- status。
- vector_store_type。
- embedding_provider。
- embedding_model。
- embedding_dimension。
- collection_name。
- index_version。
- created_at。
- updated_at。

设计 KnowledgeDocument。

至少包含：

- id。
- knowledge_base_id。
- project_id。
- commit_sha。
- file_path。
- document_type。
- language。
- content_hash。
- file_size。
- chunk_count。
- index_status。
- last_indexed_at。
- metadata_json。

设计 KnowledgeIndexJob。

至少包含：

- id。
- knowledge_base_id。
- project_id。
- commit_sha。
- status。
- total_documents。
- processed_documents。
- successful_documents。
- skipped_documents。
- failed_documents。
- total_chunks。
- embedded_chunks。
- progress。
- error_message。
- created_at。
- started_at。
- completed_at。

索引状态：

- pending。
- running。
- completed。
- partial。
- failed。
- cancelled。

支持一个项目存在多个 Commit 版本的知识索引。

同一个项目不同 Commit 的知识不能被错误覆盖。

## 6. 任务 07.02：文档加载器

实现统一 DocumentLoader 接口。

建议：

```python
class BaseDocumentLoader:
    def supports(self, file_path):
        raise NotImplementedError

    def load(self, source):
        raise NotImplementedError
```

本期至少支持：

### Python 源代码

- .py
- .pyi

### 项目文档

- .md
- .mdx
- .txt
- .rst

### 配置文档

- .json
- .yaml
- .yml
- .toml

对于不支持的文件格式，返回明确状态。

不得将二进制文件当作文本处理。

不得执行被加载的源代码。

## 7. 任务 07.03：知识来源管理

知识来源包括：

1. 指定 Git Commit 的源代码。
2. README.md。
3. docs/ 下的技术文档。
4. 架构设计文档。
5. API 说明文档。
6. Phase 01～06 开发总结。
7. AST 结构分析结果。
8. 依赖分析结果。

历史分析数据必须通过已有数据库读取。

不得将数据库文件直接作为普通文本文档加载。

Git 源代码必须从指定 Commit 对应的 Git Blob 读取。

不得使用当前工作区文件替代历史版本。

支持按知识来源类型过滤。

## 8. 任务 07.04：文档过滤与安全检查

实现统一过滤机制。

默认排除：

- .git/
- .venv/
- venv/
- node_modules/
- __pycache__/
- dist/
- build/
- coverage/
- 临时文件。
- 日志文件。
- 数据库文件。
- 二进制文件。
- 图片和媒体文件。
- 大型生成文件。
- 密钥文件。
- 个人凭证。
- .env 及类似敏感配置文件。

额外检查：

- API Key。
- Token。
- Password。
- 私钥。
- 数据库连接凭证。
- 其他明显敏感信息。

过滤策略必须同时应用于文档加载和向量索引。

对包含敏感内容的文件应跳过或执行可靠脱敏，不能把原始密钥写入 ChromaDB。

不得将项目路径中的文件名简单视为安全依据。

所有文件读取必须限制在授权 Git 仓库内。

## 9. 任务 07.05：文档结构化数据

定义 Document。

至少包含：

- document_id。
- content。
- source_type。
- source_path。
- file_path。
- commit_sha。
- language。
- metadata。

定义 DocumentChunk。

至少包含：

- chunk_id。
- document_id。
- content。
- chunk_index。
- start_line。
- end_line。
- symbol_key。
- symbol_name。
- chunk_type。
- metadata。

每个 Chunk 必须保留完整来源信息。

禁止只保存文本而丢失文件路径和版本信息。

## 10. 任务 07.06：Python 代码语义切分

实现 code_splitter.py。

优先复用 Phase 05 的 CodeSymbol 数据。

切分粒度优先级：

1. 模块级。
2. 类级。
3. 函数级。
4. 方法级。
5. 必要时对超长函数二次切分。

每个代码 Chunk 尽量保持语义完整。

例如：

```python
class OrderService:

    def create_order(self, data):
        ...

    def cancel_order(self, order_id):
        ...
```

优先切分为：

- OrderService 类结构。
- create_order 方法。
- cancel_order 方法。

必须保留必要的上下文：

- 模块名称。
- 类名称。
- 函数限定名称。
- 方法签名。
- 导入上下文（按需）。

不能把一个完整函数随意从中间截断。

对于超长函数：

- 尽量按 AST 语句块切分。
- 保留父函数签名。
- 保留行号。
- 明确标记 partial_symbol。

如果无法可靠切分，应保留完整符号或明确跳过，不能生成错误行号。

## 11. 任务 07.07：Markdown 文档语义切分

实现 markdown_splitter.py。

优先根据标题层级切分：

- H1。
- H2。
- H3。
- H4。

每个 Chunk 保留所属标题路径。

例如：

```text
AgentGuard
  └── Architecture
       └── Dependency Analysis
```

Metadata 中保存：

- heading_path。
- heading_level。
- document_title。
- source_path。
- start_line。
- end_line。

单个章节过长时，再进行二次切分。

不得把标题和正文随意分离。

## 12. 任务 07.08：通用文本切分

实现 recursive_splitter.py。

用于无法使用 AST 或 Markdown 语义切分的文本。

支持：

- 最大 Chunk Token 或字符限制。
- Chunk Overlap。
- 分隔符优先级。
- 保持句子完整。
- 保留原始行号映射。

分块大小和重叠范围通过系统环境变量配置。

不得对所有文件使用相同的固定切分策略。

## 13. 任务 07.09：Metadata 设计

每个 Chunk 至少保存：

```json
{
  "project_id": 1,
  "commit_sha": "abc123",
  "file_path": "backend/app/services/order.py",
  "document_type": "source_code",
  "language": "python",
  "chunk_type": "method",
  "symbol_name": "create_order",
  "symbol_key": "OrderService.create_order",
  "start_line": 15,
  "end_line": 42,
  "chunk_index": 0,
  "content_hash": "sha256...",
  "index_version": "1"
}
```

以上为字段示例。

实际数据必须使用真实项目和 Commit 信息。

Metadata 必须使用 ChromaDB 支持的数据类型。

复杂结构应序列化为 JSON 字符串或保存在 SQLite。

不得直接把任意嵌套 Python 对象传给 ChromaDB。

## 14. 任务 07.10：Embedding Provider

实现统一接口：

```python
class BaseEmbeddingProvider:

    def embed_documents(self, texts):
        raise NotImplementedError

    def embed_query(self, text):
        raise NotImplementedError

    def get_model_info(self):
        raise NotImplementedError
```

要求：

- 支持批量 Embedding。
- 支持 Query Embedding。
- 校验向量维度。
- 处理 API 限流。
- 处理超时。
- 处理重试。
- 处理空文本。
- 处理超长文本。
- 记录模型版本。
- 不记录 API Key。
- 不打印敏感请求头。

Query Embedding 与 Document Embedding 必须使用兼容的模型和向量空间。

如果模型支持不同的 query/document 指令，应在 Provider 内处理。

切换模型时必须防止旧向量与新向量混合。

## 15. 任务 07.11：Embedding 配置

通过 Windows 系统环境变量配置。

建议：

| 环境变量 | 用途 |
|---|---|
| AGENTGUARD_EMBEDDING_PROVIDER | Embedding Provider |
| AGENTGUARD_EMBEDDING_MODEL | 模型名称 |
| AGENTGUARD_EMBEDDING_BASE_URL | Embedding API 地址 |
| AGENTGUARD_EMBEDDING_API_KEY | API Key |
| AGENTGUARD_EMBEDDING_BATCH_SIZE | 批量大小 |
| AGENTGUARD_EMBEDDING_TIMEOUT | 请求超时 |
| AGENTGUARD_EMBEDDING_MAX_RETRIES | 重试次数 |

建议初始默认：

- Batch Size：32。
- Timeout：60 秒。
- Max Retries：3。

具体 Provider 和模型必须根据真实 API 能力确定。

不得假设 DeepSeek Chat API 提供 Embedding 能力。

本期不强制用户配置 DeepSeek API。

## 16. 任务 07.12：ChromaDB 向量数据库

实现 chroma_store.py。

要求：

- 使用 PersistentClient。
- 支持创建 Collection。
- 支持获取 Collection。
- 支持插入向量。
- 支持更新向量。
- 支持 upsert。
- 支持删除向量。
- 支持向量检索。
- 支持 Metadata Filtering。
- 支持统计向量数量。
- 支持 Collection 重建。
- 支持持久化恢复。

Collection 必须绑定：

- project_id。
- commit_sha 或版本范围。
- embedding_model。
- embedding_dimension。
- index_version。

不同 Embedding 模型的向量不能写入不兼容的 Collection。

禁止直接依赖 ChromaDB 内部 SQLite 表结构。

必须通过 ChromaDB 官方客户端接口操作。

## 17. 任务 07.13：向量索引 ID

设计稳定的 Chunk ID。

建议由以下内容组合生成：

- project_id。
- commit_sha。
- file_path。
- chunk_type。
- symbol_key 或 heading_path。
- chunk_index。
- content_hash。
- embedding/index version。

使用 SHA-256 生成稳定 ID。

要求：

- 同一版本相同内容可以复用。
- 内容变化后能够重新索引。
- 不同 Commit 不得错误覆盖。
- 不同 Embedding 模型隔离。
- 同一个 Chunk 不重复创建。

## 18. 任务 07.14：知识库索引服务

实现 index_service.py。

完整流程：

```text
选择项目
    ↓
选择 Git Commit
    ↓
读取指定版本文件
    ↓
执行安全过滤
    ↓
Document Loader
    ↓
提取文档 Metadata
    ↓
语义切分
    ↓
计算 Chunk Hash
    ↓
查询已有索引
    ↓
筛选需要更新的 Chunk
    ↓
Embedding 批量向量化
    ↓
写入 ChromaDB
    ↓
更新 SQLite 索引记录
    ↓
生成索引统计
```

要求：

- 支持首次完整索引。
- 支持增量索引。
- 支持指定文件重新索引。
- 支持删除文件索引。
- 支持失败重试。
- 支持索引任务取消。
- 支持部分索引成功。
- 支持历史 Commit。
- 支持索引状态查询。

增量索引原则：

1. 未变化 Chunk 不重新向量化。
2. 已变化 Chunk 更新向量。
3. 已删除文件清理对应 Chunk。
4. Commit 版本变化不破坏历史索引。
5. Embedding 模型变化触发新索引版本。

## 19. 任务 07.15：历史分析数据索引

复用 Phase 05、Phase 06 的结果。

将以下信息纳入知识库：

- AST 代码符号信息。
- 函数签名。
- 类结构。
- 模块导入关系。
- 函数调用关系。
- 依赖关系。
- 循环依赖分析。
- 代码变更影响范围。
- 历史分析报告。

历史分析数据必须带有：

- project_id。
- comparison_id。
- structure_analysis_id。
- dependency_analysis_id。
- commit_sha。
- source_type。

仅索引真实存在且状态有效的分析结果。

不得将失败或不完整的分析结果伪装成完整事实。

## 20. 任务 07.16：Retriever 检索器

实现 retriever.py。

提供：

```python
retrieve(
    query,
    project_id,
    commit_sha=None,
    top_k=5,
    filters=None
)
```

支持：

- 向量相似度检索。
- Top-K。
- Metadata Filtering。
- 项目隔离。
- Commit 过滤。
- 文件路径过滤。
- 文档类型过滤。
- 语言过滤。
- 符号类型过滤。
- 相似度阈值。
- 重复结果去重。

默认仅返回与指定项目有关的结果。

如果用户指定 Commit，必须严格按 Commit 过滤。

如果不指定 Commit，应使用明确的默认版本策略，例如指定的知识库基准版本。

不得默默将多个历史 Commit 的相似代码片段混合成一个无版本区分的结果集。

## 21. 任务 07.17：检索结果重排

实现 reranker.py。

本期先实现轻量级结果重排：

- 向量相似度。
- 关键词匹配。
- 文件路径相关性。
- 符号名称匹配。
- 文档类型优先级。
- 重复内容惩罚。

可以采用可解释的加权评分。

不得声称已经实现 Cross-Encoder 或大模型重排，除非实际接入并测试。

保留后续模型重排接口。

## 22. 任务 07.18：RAG Context Builder

实现 context_builder.py。

将检索结果组装为后续 Agent 可以使用的上下文。

每条知识必须包含：

- content。
- source_path。
- start_line。
- end_line。
- commit_sha。
- symbol_name。
- chunk_type。
- relevance_score。
- evidence_id。

要求：

- 控制总上下文长度。
- 去除重复片段。
- 优先保留高相关内容。
- 保留必要的代码上下文。
- 保留来源引用。
- 不拼接不同 Commit 的内容。
- 对不完整证据明确标记。

本期只构建检索上下文。

不调用 DeepSeek 生成自然语言答案。

## 23. 任务 07.19：知识库管理 API

建议接口：

| 方法 | 路径 | 用途 |
|---|---|---|
| POST | /knowledge-bases | 创建知识库 |
| GET | /knowledge-bases | 查询知识库列表 |
| GET | /knowledge-bases/{id} | 知识库详情 |
| PATCH | /knowledge-bases/{id} | 更新知识库 |
| DELETE | /knowledge-bases/{id} | 删除知识库 |
| GET | /knowledge-bases/{id}/statistics | 查询知识统计 |
| GET | /knowledge-bases/{id}/documents | 文档列表 |
| GET | /knowledge-bases/{id}/documents/{doc_id} | 文档详情 |

复用现有 API 前缀、响应格式和异常处理机制。

## 24. 任务 07.20：索引任务 API

建议接口：

| 方法 | 路径 | 用途 |
|---|---|---|
| POST | /knowledge-bases/{id}/index | 创建索引任务 |
| GET | /knowledge-index-jobs/{id} | 查询任务状态 |
| POST | /knowledge-index-jobs/{id}/cancel | 取消任务 |
| POST | /knowledge-index-jobs/{id}/retry | 重试失败任务 |
| GET | /knowledge-index-jobs/{id}/statistics | 查询索引统计 |
| POST | /knowledge-bases/{id}/rebuild | 重建索引 |

复用已有任务管理能力。

不要重新建立一套与已有任务系统冲突的任务调度机制。

索引任务应支持：

- pending。
- running。
- completed。
- partial。
- failed。
- cancelled。

进度通过已有 SSE 机制或现有任务状态轮询机制展示。

## 25. 任务 07.21：知识检索 API

建议：

POST /knowledge-bases/{id}/search

请求：

```json
{
  "query": "OrderService 的订单创建逻辑在哪里？",
  "commit_sha": "abc123",
  "top_k": 5,
  "filters": {
    "document_type": "source_code",
    "language": "python"
  }
}
```

响应：

```json
{
  "query": "OrderService 的订单创建逻辑在哪里？",
  "results": [
    {
      "content": "...",
      "file_path": "backend/app/services/order.py",
      "symbol_name": "OrderService.create_order",
      "start_line": 15,
      "end_line": 42,
      "commit_sha": "abc123",
      "score": 0.86,
      "evidence_id": "..."
    }
  ],
  "total": 1,
  "warnings": []
}
```

以上仅为数据格式示例。

分数必须遵循统一定义。

如果底层返回距离值，应转换或明确返回 distance，不能将距离误当作相似度。

## 26. 任务 07.22：前端知识库管理页面

实现 KnowledgeBase.vue。

展示：

- 知识库名称。
- 关联项目。
- 当前索引 Commit。
- Embedding 模型。
- Collection 名称。
- 文档数量。
- Chunk 数量。
- 向量数量。
- 最近索引时间。
- 当前索引状态。

支持：

- 创建知识库。
- 查看知识库。
- 选择 Commit。
- 开始索引。
- 增量索引。
- 重建索引。
- 删除知识库。
- 查看索引任务。
- 查看失败文件。

## 27. 任务 07.23：索引进度组件

实现 IndexingProgress.vue。

展示：

- 总文档数量。
- 已处理文档。
- 成功文档。
- 跳过文档。
- 失败文档。
- 已生成 Chunk。
- 已生成向量。
- 当前进度。
- 任务状态。

进度必须来自真实后端任务状态。

不得通过前端计时器模拟进度。

## 28. 任务 07.24：知识检索页面

实现 KnowledgeSearch.vue。

支持输入自然语言查询。

展示：

- 查询文本。
- Top-K。
- 检索结果。
- 文件路径。
- 函数或类名称。
- Commit SHA。
- 起止行号。
- 检索评分。
- 文本片段。
- 相关 Metadata。

支持：

- 点击查看源文件位置。
- 按文档类型过滤。
- 按语言过滤。
- 按 Commit 过滤。
- 调整 Top-K。
- 查看完整 Metadata。

本期不要求对检索结果进行 AI 总结。

## 29. 任务 07.25：知识库安全

重点检查：

- 敏感文件过滤。
- API Key 过滤。
- Token 过滤。
- 私钥过滤。
- 路径穿越。
- 未授权项目访问。
- 不同项目向量隔离。
- 不同 Commit 版本隔离。
- Embedding API Key 保护。
- ChromaDB 本地目录访问权限。
- 检索 API 参数校验。

禁止：

- 执行被索引代码。
- import 被索引项目模块。
- 将密钥写入向量数据库。
- 将一个项目的检索结果返回给另一个项目。
- 将不同 Embedding 模型的向量混用。
- 在日志中记录 API Key。

## 30. 任务 07.26：资源限制

建议配置：

| 环境变量 | 建议默认值 |
|---|---|
| AGENTGUARD_KB_MAX_FILE_BYTES | 1048576 |
| AGENTGUARD_KB_MAX_FILES | 2000 |
| AGENTGUARD_KB_CHUNK_SIZE | 1200 |
| AGENTGUARD_KB_CHUNK_OVERLAP | 150 |
| AGENTGUARD_KB_MAX_CHUNKS | 50000 |
| AGENTGUARD_KB_TOP_K | 5 |
| AGENTGUARD_KB_MAX_TOP_K | 20 |
| AGENTGUARD_KB_MAX_CONTEXT_CHARS | 20000 |
| AGENTGUARD_KB_EMBEDDING_BATCH_SIZE | 32 |

具体值应通过实际 Embedding 模型和测试调整。

另外配置：

- ChromaDB 持久化路径。
- 索引并发数。
- Embedding 请求超时。
- Embedding 重试次数。

所有配置使用 Windows 系统环境变量。

禁止创建 .env 文件。

## 31. 任务 07.27：后端自动化测试

至少覆盖：

### 文档加载

- Python 文件。
- Markdown 文件。
- README。
- JSON。
- YAML。
- TOML。
- 空文件。
- 编码异常。
- 不支持文件。
- 二进制文件。

### 文件过滤

- .git。
- .venv。
- node_modules。
- dist。
- build。
- 数据库文件。
- .env。
- API Key。
- 私钥。
- 大文件。
- 路径穿越。

### 文档切分

- 普通 Python 函数。
- 异步函数。
- 类。
- 方法。
- 嵌套函数。
- 超长函数。
- Markdown 标题。
- 长章节。
- 中文文档。
- 行号映射。
- Chunk Overlap。

### Embedding

- 批量向量化。
- Query Embedding。
- 空文本。
- 维度错误。
- API 超时。
- API 限流。
- 重试。
- 模型切换。
- 不兼容向量拒绝写入。

### ChromaDB

- Collection 创建。
- Collection 获取。
- 向量插入。
- Upsert。
- 删除。
- Metadata Filtering。
- Top-K。
- 持久化恢复。
- 不同项目隔离。
- 不同 Commit 隔离。

### 增量索引

- 首次索引。
- 内容不变。
- 内容变化。
- 新增文件。
- 删除文件。
- 指定文件重新索引。
- 失败重试。
- 索引取消。
- 历史版本查询。

### RAG 检索

- 普通查询。
- Top-K。
- Metadata Filtering。
- 相似度阈值。
- 重复结果去重。
- 来源追踪。
- Commit 过滤。
- Context Builder。
- 上下文长度限制。

执行：

```powershell
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
```

## 32. 任务 07.28：前端自动化测试

覆盖：

- 知识库创建。
- 知识库列表。
- 知识库详情。
- Commit 选择。
- 开始索引。
- 索引进度。
- 索引失败展示。
- 增量索引。
- 重建索引。
- 文档列表。
- 知识检索。
- Top-K 调整。
- Metadata 筛选。
- 搜索结果详情。
- 来源文件跳转。
- API 错误处理。

执行：

```powershell
npm run test
npm run build
```

## 33. 任务 07.29：真实端到端联调

准备临时测试 Git 项目。

文件：

```text
demo-project/
├── README.md
├── docs/
│   └── architecture.md
└── app/
    ├── services/
    │   └── order.py
    └── models/
        └── user.py
```

order.py：

```python
class OrderService:

    def create_order(self, user_id, amount):
        return {
            "user_id": user_id,
            "amount": amount
        }
```

README.md：

```markdown
# Demo Project

This project provides order management functionality.

## Architecture

OrderService handles order creation.
```

实际联调：

1. 注册测试项目。
2. 创建 Git Commit。
3. 创建知识库。
4. 选择指定 Commit。
5. 开始完整索引。
6. 检查 Document Loader。
7. 检查 Python 代码语义切分。
8. 检查 Markdown 语义切分。
9. 检查 Embedding 生成。
10. 检查 ChromaDB 向量写入。
11. 通过前端输入自然语言问题。
12. 检索 OrderService.create_order。
13. 检查返回文件路径。
14. 检查行号。
15. 检查 Commit SHA。
16. 重启后端。
17. 验证 ChromaDB 持久化。
18. 修改 order.py。
19. 创建新 Commit。
20. 执行增量索引。
21. 验证新旧 Commit 数据隔离。
22. 验证旧版本仍可检索。
23. 验证新版本检索结果。
24. 验证删除文件后的索引清理。

不得使用 Mock 结果冒充真实联调。

## 34. 数据库与持久化要求

SQLite 保存：

- 知识库配置。
- 文档元数据。
- 索引任务。
- 索引状态。
- 版本信息。
- 索引统计。

ChromaDB 保存：

- Chunk 文本。
- Embedding 向量。
- Chunk Metadata。

明确两个存储系统的一致性策略。

由于 SQLite 和 ChromaDB 不支持统一事务，需要实现：

- 索引任务状态管理。
- 写入失败处理。
- 幂等写入。
- 失败恢复。
- 清理残留记录。
- 必要时执行索引对账。

不得出现 SQLite 显示索引成功，但 ChromaDB 实际没有向量的情况。

## 35. 开发文档

新增：

docs/architecture/rag-knowledge-base-design.md

必须记录：

- RAG 总体架构。
- Document Loader 设计。
- 文档过滤规则。
- Python 代码语义切分。
- Markdown 语义切分。
- Chunk Metadata。
- Embedding Provider。
- Embedding 模型隔离。
- ChromaDB Collection 设计。
- 向量索引 ID。
- 增量索引。
- 历史 Commit 隔离。
- Retriever。
- Top-K 检索。
- Metadata Filtering。
- Reranker。
- Context Builder。
- API 设计。
- 性能限制。
- 安全策略。
- LangChain 后续适配方案。

更新：

- README.md
- docs/architecture/database-design.md

## 36. 验收标准

| 编号 | 验收项目 |
|---|---|
| AC-01 | 检查前六期实际成果 |
| AC-02 | 知识库模型建立 |
| AC-03 | 文档加载器完成 |
| AC-04 | Python 代码加载 |
| AC-05 | Markdown 加载 |
| AC-06 | README 加载 |
| AC-07 | 历史分析数据加载 |
| AC-08 | 敏感文件过滤 |
| AC-09 | 文档安全过滤 |
| AC-10 | Python 语义切分 |
| AC-11 | Markdown 语义切分 |
| AC-12 | 通用文本切分 |
| AC-13 | Chunk 行号准确 |
| AC-14 | Metadata 完整 |
| AC-15 | Embedding Provider 完成 |
| AC-16 | 批量向量化成功 |
| AC-17 | Query Embedding 成功 |
| AC-18 | 向量维度校验 |
| AC-19 | ChromaDB 持久化 |
| AC-20 | Collection 管理 |
| AC-21 | 向量写入成功 |
| AC-22 | 向量更新成功 |
| AC-23 | 向量删除成功 |
| AC-24 | 项目隔离 |
| AC-25 | Commit 隔离 |
| AC-26 | Embedding 模型隔离 |
| AC-27 | 首次完整索引 |
| AC-28 | 增量索引 |
| AC-29 | 内容变化重新索引 |
| AC-30 | 删除文件索引清理 |
| AC-31 | 失败任务恢复 |
| AC-32 | 索引任务取消 |
| AC-33 | Top-K 检索 |
| AC-34 | Metadata Filtering |
| AC-35 | 相似度阈值 |
| AC-36 | 结果去重 |
| AC-37 | 检索结果重排 |
| AC-38 | 来源追踪 |
| AC-39 | Commit 追踪 |
| AC-40 | RAG Context Builder |
| AC-41 | 知识库管理 API |
| AC-42 | 索引任务 API |
| AC-43 | 检索 API |
| AC-44 | 前端知识库页面 |
| AC-45 | 前端索引进度 |
| AC-46 | 前端检索页面 |
| AC-47 | ChromaDB 重启恢复 |
| AC-48 | SQLite 与 ChromaDB 一致性 |
| AC-49 | 后端自动化测试 |
| AC-50 | Ruff 检查 |
| AC-51 | 前端自动化测试 |
| AC-52 | 前端构建 |
| AC-53 | 真实端到端联调 |
| AC-54 | 开发文档和阶段总结 |

验收状态：

- PASS。
- FAIL。
- BLOCKED。
- NOT RUN。

必须为每项记录实际验证依据。

## 37. 本期禁止事项

- 禁止创建 .env 文件。
- 禁止重复实现 Git、AST 和 NetworkX。
- 禁止默认使用 DeepSeek Chat 作为 Embedding 模型。
- 禁止不同模型向量混用。
- 禁止不同项目知识混用。
- 禁止不同 Commit 知识混用。
- 禁止索引密钥和敏感凭证。
- 禁止执行被索引代码。
- 禁止 import 被索引项目。
- 禁止丢失 Chunk 来源信息。
- 禁止伪造检索结果。
- 禁止伪造相似度。
- 禁止伪造测试结果。
- 禁止删除现有数据库。
- 禁止提前实现 LangChain Agent。
- 禁止提前实现 LangGraph。
- 禁止提前调用 DeepSeek 进行风险评估。
- 禁止擅自 Git Commit 或 Push。

## 38. 最终交付

生成：

docs/acceptance/Phase-07-summary.md

必须包含：

1. 前六期工程检查结果。
2. 知识库整体架构。
3. 文档加载器实现。
4. 文档过滤机制。
5. 代码语义切分机制。
6. Markdown 切分机制。
7. Chunk Metadata 设计。
8. Embedding Provider 实现。
9. 实际使用的 Embedding 模型。
10. ChromaDB Collection 设计。
11. 增量索引机制。
12. Commit 版本隔离机制。
13. Retriever 实现。
14. Top-K 检索。
15. Metadata Filtering。
16. Reranker 实现情况。
17. Context Builder。
18. 数据库迁移情况。
19. API 接口清单。
20. 前端页面功能。
21. 安全策略。
22. 性能测试结果。
23. 后端测试结果。
24. 前端测试结果。
25. Ruff 检查结果。
26. 前端构建结果。
27. 真实联调结果。
28. AC-01 至 AC-54 验收结果。
29. 已知问题。
30. Phase 08 后续建议。

必须区分已经完成、部分完成和未实现的功能。

完成 Phase 07 后停止开发，等待用户确认。

## 39. Codex 最终执行指令

请完整阅读 AGENTS.md 和本开发任务书。

首先检查前六期实际工程成果，特别是 Phase 05 AST 数据、Phase 06 依赖分析数据及现有数据库结构。

按照以下顺序执行：

1. 检查已有工程。
2. 设计知识库数据模型。
3. 实现 Document Loader。
4. 实现文档过滤。
5. 实现 Python 代码语义切分。
6. 实现 Markdown 语义切分。
7. 实现通用文本切分。
8. 实现 Chunk Metadata。
9. 实现 Embedding Provider。
10. 实现批量向量化。
11. 实现 ChromaDB 持久化。
12. 实现 Collection 管理。
13. 实现 Chunk ID。
14. 实现首次完整索引。
15. 实现增量索引。
16. 实现历史 Commit 隔离。
17. 实现历史分析数据索引。
18. 实现 Retriever。
19. 实现 Top-K。
20. 实现 Metadata Filtering。
21. 实现轻量级结果重排。
22. 实现 RAG Context Builder。
23. 实现知识库管理 API。
24. 实现索引任务 API。
25. 实现知识检索 API。
26. 实现前端知识库管理页面。
27. 实现索引进度展示。
28. 实现前端检索页面。
29. 完成数据库迁移。
30. 完成后端自动化测试。
31. 完成前端自动化测试。
32. 执行 Ruff 检查。
33. 执行前端构建。
34. 完成真实端到端联调。
35. 更新开发文档。
36. 完成 AC-01 至 AC-54 验收。
37. 生成 Phase-07-summary.md。

最终交付一个能够对指定 Git Commit 的项目源代码、技术文档和历史分析数据建立向量索引，并支持语义检索、Top-K、Metadata Filtering、增量索引和证据追踪的完整 RAG 知识库。

本期只建设知识检索基础设施，不调用 DeepSeek，不实现 Agent，不实现 LangGraph 工作流。

完成 Phase 07 后停止开发，等待用户确认。