# AgentGuard V1.0 · Phase 07 开发与验收总结

验收日期为 2026-11-30。本期交付按 Git 历史提交隔离的项目知识库、后台索引、Chroma 持久化、带来源证据的检索和上下文组装。

## 前六期检查

| 阶段 | 复用与检查结果 |
| --- | --- |
| 01 | 复用 FastAPI、SQLite 生命周期、异常处理与 Pydantic 环境配置。 |
| 02 | 复用 Vue 工作台、Vite 代理、Axios、Pinia 和 Element Plus。 |
| 03 | 使用已有项目注册、主键、仓库路径校验和 Alembic。 |
| 04 | 使用只读 Git 执行器、提交解析和提交选择组件。 |
| 05 | 复用历史符号和隔离 AST 解析，新增可选的语句起止行信息供长函数分块。 |
| 06 | 按项目和提交读取已有依赖分析、关系、循环与静态影响记录。 |

前置基线为后端 79 项测试、前端 41 项测试。旧库升级测试保留项目、Git 比较、AST 和依赖分析记录。

## 交付与技术实现

| 文件或目录 | 功能 |
| --- | --- |
| `backend/app/knowledge/loaders.py`、`splitters.py` | Git Blob、安全检查、格式加载与多策略切分。 |
| `backend/app/knowledge/embeddings.py`、`chroma_store.py` | 本地特征哈希、ONNX、OpenAI 兼容接口和本地向量存储。 |
| `backend/app/knowledge/history.py`、`retrieval.py` | 历史分析来源、过滤、去重、重排、来源追踪和上下文组装。 |
| `backend/app/services/knowledge_indexer.py`、`knowledge_service.py` | 持久化任务、增量与重建、向量校验、回收和管理。 |
| `backend/app/models/knowledge.py`、`schemas/knowledge.py`、`api/knowledge.py`、`alembic/versions/0005_project_knowledge_persist_project_knowledge.py` | 数据模型、迁移和 REST API。 |
| `backend/app/analyzer/{types,python_ast}.py` | 现有 AST 符号补充语句行范围。 |
| `backend/app/core/config.py`、`application.py`、`api/{router,projects}.py`、`models/__init__.py` | 配置、任务生命周期、应用集成和项目删除清理。 |
| `frontend/src/views/knowledge/`、`components/knowledge/`、`api/knowledge.js`、`stores/knowledge.js`、`assets/styles/knowledge.css` | 知识库、版本选择、真实进度、筛选、检索和证据。 |
| `frontend/src/router/`、`assets/styles/global.css`、`views/dashboard/Dashboard.vue` | 工作台入口、路由和样式整合。 |
| `backend/tests/{test_knowledge,knowledge_fixture}.py`、`frontend/tests/{knowledge.test.js,knowledge-browser.mjs}` | 格式与安全、恢复、SQLite/Chroma、前端单元和真实联调测试。 |
| `backend/tests/{test_projects,test_git_analysis,test_structure_analysis}.py` | 更新既有迁移回归的 head 和表清单。 |
| `README.md`、`docs/development/Phase-07.md`、`docs/architecture/{database-design,rag-knowledge-base-design}.md` | 使用、任务书、数据及架构说明。 |

新增 ChromaDB **1.5.9** 和 pypdf **6.21.4**。浏览器实际使用 ONNX 本地 **all-MiniLM-L6-v2**、384 维、L2 归一化。默认本地模式是无模型下载的特征哈希，适合词面检索。OpenAI 兼容适配器使用合成数据测试超时、限流、重试及维度校验。真实外部 Embedding 服务联调未执行。

历史文件从已注册仓库的 Git Blob 读取。文件类型、路径、大小和内容经过过滤，历史分析只使用筛查通过的来源。Python 使用符号范围与语句边界，保留签名和行号。Markdown 保留标题路径。普通文本保留可配置重叠。PDF 支持文本提取和页码。每块存储提交、路径、类型、行、哈希及可用的符号和分析关联。

同一集合绑定项目和模型指纹，并使用提交元数据严格隔离版本。增量索引复用相同嵌入输入的向量，历史提交有独立分块 ID。召回同时支持 Top-K、元数据条件和相似度阈值，后续按关键词、路径、符号和文档类型重新排序并去重。上下文按限额拼接证据，保留来源 ID 和不完整标识。 [知识库架构](../architecture/rag-knowledge-base-design.md)

## 迁移及 API

`0005_project_knowledge` 增加知识库、文档和任务三张表，使用集合名和按版本的文档唯一键，以及活动任务部分唯一索引。SQLite 先持久化写入日志，Chroma 写入并核验后再发布分块清单。检索与来源查看都验证清单归属。异常写入可由下一次任务对账，重建可修复缺失向量，删除会清理 Chroma 与关联业务记录。 [数据库设计](../architecture/database-design.md)

| 相对 `/api/v1` 的路径 | 功能 |
| --- | --- |
| `POST/GET /knowledge-bases` | 创建、分页列表，可按项目筛选。 |
| `GET/PATCH/DELETE /knowledge-bases/{id}` | 详情、更新、删除。 |
| `GET /knowledge-bases/{id}/statistics` | 版本、文档数、分块数、实际向量数和一致性。 |
| `GET /knowledge-bases/{id}/documents`、`GET/DELETE /knowledge-bases/{id}/documents/{doc_id}` | 分页文档、详情、删除索引。 |
| `GET /knowledge-bases/{id}/documents/{doc_id}/chunks/{chunk_id}` | 从已发布清单读取证据正文与出处。 |
| `POST /knowledge-bases/{id}/index`、`/rebuild`，`GET /knowledge-bases/{id}/index-jobs` | 索引、重建、任务历史。 |
| `/knowledge-index-jobs/{id}`、`/statistics`、`/cancel`、`/retry` | 查看任务、统计、请求取消及重试。 |
| `POST /knowledge-bases/{id}/search` | 检索、相似度与重排分数、证据及上下文。 |

## 实际验证

- 后端 pytest **116 项通过**，前端 Vitest **44 项通过**，失败与跳过均为 0。Ruff 代码检查和 92 个文件的格式检查通过，Vite 生产构建通过。既有 Edge 回归验证了健康状态、超时恢复、路由和窄屏。
- 隔离 SQLite 从 0004 升到 0005。执行 `alembic current`、`alembic check` 和 `pip check`，确认 head、模型一致及依赖完整。
- Edge 通过真实 FastAPI、Git、ONNX 和 Chroma 检索到 `app/services/order.py` 第 3–7 行的 `OrderService.create_order`，并打开原提交证据。README/Markdown 搜索带标题路径。
- 同一 SQLite 和向量目录重启后仍可检索旧提交。新提交搜索显示变更后的方法，旧提交保留原内容。联调验证了增量复用、重建与删除。临时仓库的 HEAD、暂存区与工作区哈希前后一致，执行哨兵和导入缓存均未出现。
- 短样本计时基于真实任务的开始及完成时间。首轮扫描 7 个候选文件，处理 6 个有效文档、生成 9 个新向量，约 4.56 秒。目标提交处理 6 个候选文件，生成 1 个新向量、复用 7 个向量，约 1.84 秒。两轮均跳过 1 个含合成凭证的文件。该样本不代表大仓库吞吐。
- 模型预热后，同一 Top-K=1 请求重复 5 次，端到端 API 耗时约 26–39 毫秒。

使用 `python -m pip install` 安装新增依赖。在 `backend/` 执行 `python -m alembic upgrade 0004_dependency_analysis`、`python -m alembic upgrade head`、`python -m pytest -v`、`python -m ruff check .`、`python -m ruff format --check .`。在 `frontend/` 执行 `npm.cmd test`、`npm.cmd run build`、`node tests/knowledge-browser.mjs create` 与 `node tests/knowledge-browser.mjs after-restart`。迁移及联调使用隔离数据。

## 逐项验收

| 编号 | 状态 | 实际依据 |
| --- | --- | --- |
| AC-01 | PASS | 核对前六期验收、已有代码及全量回归。 |
| AC-02 | PASS | SQLite 三表迁移、约束及 API 测试。 |
| AC-03 | PASS | 文件格式、编码、空文件和不支持格式测试。 |
| AC-04 | PASS | Python 与 stub 加载，Edge 检索函数方法。 |
| AC-05 | PASS | Markdown、MDX 加载和标题层级测试。 |
| AC-06 | PASS | Edge 打开 README 文档并执行文档检索。 |
| AC-07 | PASS | 真实 AST 和依赖数据纳入索引，可通过分析 ID 核对。 |
| AC-08 | PASS | 目录、凭证文件名和路径穿越过滤。 |
| AC-09 | PASS | 测试拒绝私钥标记、凭证 URL、Token、二进制，Edge 显示跳过记录。 |
| AC-10 | PASS | 函数、类、方法、异步、嵌套与长符号切分。 |
| AC-11 | PASS | 中文标题、长章节和围栏代码测试。 |
| AC-12 | PASS | 通用文本重叠与编码测试。 |
| AC-13 | PASS | Edge 校验 Git 文件第 3–7 行。 |
| AC-14 | PASS | 来源、版本、符号、标题及行号元数据实际返回。 |
| AC-15 | PASS | 三类 Provider 适配，本地 ONNX 实测。 |
| AC-16 | PASS | 真实 ONNX 批量输出 384 维。 |
| AC-17 | PASS | 真实 ONNX 生成查询向量并召回证据。 |
| AC-18 | PASS | 模拟错误维度被拒绝，模型切换检查通过。 |
| AC-19 | PASS | PersistentClient 与本地目录实际使用。 |
| AC-20 | PASS | 创建、获取、校验、重建和删除集合。 |
| AC-21 | PASS | 初次索引的向量与分块清单一致。 |
| AC-22 | PASS | 强制重建及缺失向量修复通过测试。 |
| AC-23 | PASS | 文档删除后检查 Chroma 对应 ID 消失。 |
| AC-24 | PASS | 不同项目集合隔离，跨知识库证据返回 404。 |
| AC-25 | PASS | Edge 验证新旧提交的独立方法内容。 |
| AC-26 | PASS | 更换模型指纹拒绝旧库查询，新库拥有独立集合。 |
| AC-27 | PASS | Edge 从选定的历史提交完成首次索引。 |
| AC-28 | PASS | 同版本重跑复用全部，下一提交复用未变化向量。 |
| AC-29 | PASS | 修改方法生成新向量且证据 ID 独立。 |
| AC-30 | PASS | 新版排除已删除文件，显式删除旧版索引后清理向量。 |
| AC-31 | PASS | 中断和失败任务重试，补偿清理未发布向量。 |
| AC-32 | PASS | 用真实后台任务验证取消及活动任务冲突。 |
| AC-33 | PASS | Edge 使用 Top-K 为 1 定位方法。 |
| AC-34 | PASS | 文档、语言、路径、符号等元数据条件验证。 |
| AC-35 | PASS | 阈值 1 可滤除低相似度结果。 |
| AC-36 | PASS | 搜索结果内容去重，上下文测试拒绝重复证据。 |
| AC-37 | PASS | 向量与词项规则共同排序，独立返回两个分数。 |
| AC-38 | PASS | Edge 打开分块证据且确认来源路径、行号。 |
| AC-39 | PASS | Edge 核对历史及目标提交的完整 SHA。 |
| AC-40 | PASS | 上下文长度、去重及引用测试。 |
| AC-41 | PASS | 知识库创建、详情、更新、列表和删除。 |
| AC-42 | PASS | 真实任务创建、轮询、重建，自动化验证取消和重试。 |
| AC-43 | PASS | 检索 API 通过真实数据库及浏览器测试。 |
| AC-44 | PASS | Edge 创建知识库、查看文档及索引详情。 |
| AC-45 | PASS | Edge 从实际任务响应读取状态、计数和跳过原因。 |
| AC-46 | PASS | Edge 使用自然语言输入、筛选、证据位置。 |
| AC-47 | PASS | 重启后旧提交结果从原 Chroma 目录恢复。 |
| AC-48 | PASS | 模拟向量写入与发布间失败，重试对账及向量缺失修复。 |
| AC-49 | PASS | 后端 116 项自动化测试通过。 |
| AC-50 | PASS | Ruff 检查和格式验证。 |
| AC-51 | PASS | 44 项 Vitest 测试通过。 |
| AC-52 | PASS | Vite 生产构建成功。 |
| AC-53 | PASS | 真实 Edge、FastAPI、SQLite、ONNX、Chroma 和 Git 联调。 |
| AC-54 | PASS | 技术文档、README、数据库设计和本总结已保存。 |

## 已知限制与后续

- 正式数据库仍待在所选运行配置中单独迁移。压力测试和外部服务联调未执行。
- 默认特征哈希检索主要依赖词面匹配。ONNX 的语义效果受语言和输入长度限制。
- PDF 支持可抽取文本，无 OCR。敏感内容规则覆盖常见凭证格式。索引范围、时限和批次均有上限，取消在安全检查点完成。
- 下一阶段可复用统一 Provider 和 Retriever 接口，保留来源、版本与证据可信范围。
