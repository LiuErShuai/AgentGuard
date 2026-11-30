# AgentGuard Phase 08 验收总结

验收日期为 2026-11-30。范围为 DeepSeek 与 LangChain 1.x 大模型基础设施。前七期的 FastAPI、Vue、SQLite、Git、AST、依赖和 RAG 服务均已检查并纳入回归。Phase 07 的 Chroma 索引、状态与检索接口与本期模型工具实际联调。

## 实际环境与模型

- Windows 环境已有的 `OPENAI_BASE_URL` 指向 `https://api.deepseek.com/`。检测到 `DEEPSEEK_API_KEY` 和 `OPENAI_API_KEY`，读取过程仅显示配置状态。真实模型目录包含 `deepseek-flash` 与 `deepseek-v4-pro`。本期用 `deepseek-flash` 联调。现有环境未设置对话模型，验收进程临时指定了 `DEEPSEEK_MODEL`。用户级及系统级环境变量未改动。 [模型目录接口](https://api-docs.deepseek.com/api/list-models/)
- Embedding 已有 `EMBEDDING_BASE_URL=https://api.siliconflow.cn/v1`、`EMBEDDING_MODEL=BAAI/bge-large-zh-v1.5` 和凭据，本期识别这些现有变量。用一条合成文本请求 SiliconFlow，HTTP 200，实际返回 1024 维。现有环境缺少显式远程 Provider、维度和版本。完整工作台 RAG 联调使用临时 Chroma 和现有本地向量模式。
- 新增直接依赖 `langchain-core==1.8.5` 和 `langchain-openai==1.8.5`。实测环境使用 Python 3.11、OpenAI SDK 3.60.0 与 LangSmith 0.16.3。LangChain 采用核心和模型集成包，避免引入顶层包的 LangGraph 依赖。真实调用禁用 LangSmith 追踪。

## 交付内容

| 文件或目录 | 实际改动 |
| --- | --- |
| `backend/app/llm/` | Model Manager、模板版本与渲染、只读工具注册与执行、统一上下文、模型往返及审计 |
| `backend/app/schemas/llm.py`、`backend/app/api/llm.py` | Pydantic 输入输出及 FastAPI 路由 |
| `backend/app/core/config.py`、`backend/app/knowledge/embeddings.py`、`backend/app/application.py`、`backend/app/api/router.py` | Windows 环境变量兼容、保留本地 Embedding 配置、应用生命周期与路由集成 |
| `backend/app/models/llm.py`、`backend/app/models/__init__.py`、`backend/alembic/versions/0006_llm_infrastructure_persist_model_calls_and_prompt_versions.py` | SQLite 审计、提示模板及 Alembic 迁移 |
| `backend/tests/test_llm.py`，既有迁移测试 | 新功能、安全边界及迁移版本回归 |
| `frontend/src/api/llm.js`、`frontend/src/stores/llm.js`、`frontend/src/views/llm/LLMPlayground.vue`、`frontend/src/assets/styles/llm.css` | 模型试验台、提示模板、调用历史、SSE 与停止生成 |
| 前端路由、导航与仪表板，`frontend/tests/llm.test.js`、`frontend/tests/llm-browser.mjs` | 工作台入口、前端单测和 Edge 实机流程 |
| `backend/requirements.txt`、`README.md`、`docs/development/Phase-08.md`、`docs/architecture/` | 依赖、启动说明、归档任务书和架构 |

已实现 `CodeExplanation`、`ChangeSummary`、`EvidenceBasedAnswer` 和 `ToolSelectionResult` 四种结构化结果，支持 JSON Mode 和函数调用。应用按请求组合角色、模板版本和授权证据，通过统一模型服务处理重试、SSE、用量和调用日志。模型凭据、提示正文和工具原始参数不落审计库。SSE 和实际连接可通过模型工作台验证。 [大模型架构与 API 清单](../architecture/llm-infrastructure-design.md)

内置 19 个注册工具。

- Git 和源码工具为 `get_project_info`、`get_commit_info`、`get_changed_files`、`get_git_diff`、`get_source_snippet`、`get_file_metadata`。
- AST 工具为 `get_file_symbols`、`get_function_definition`、`get_class_definition`、`get_import_references`、`get_call_references`。
- 依赖工具为 `get_dependency_summary`、`get_direct_dependents`、`get_transitive_impact`、`find_dependency_path`、`get_circular_dependencies`。
- 知识工具为 `search_project_knowledge`、`get_related_code_chunks`、`get_knowledge_document`。

## 实际验证

| 命令或流程 | 结果 |
| --- | --- |
| 虚拟环境 `python -m pip install -r requirements.txt` 与 `python -m pip check` | 依赖安装完成，无损坏依赖 |
| `python -m alembic upgrade head`、`python -m alembic current`、`python -m alembic check` | 当前默认 SQLite 和联调库位于 `0006_llm_infrastructure`，模型与数据库无迁移漂移 |
| 独立库 Alembic `upgrade 0005_project_knowledge`、`upgrade head`、`downgrade 0005_project_knowledge`、`upgrade head` | 测试旧记录保留、五个模板版本重建和外键完整性 |
| `python -m pytest -q` | 128 项通过 |
| `python -m ruff check .`、`python -m ruff format --check .` | 通过，101 个文件符合格式 |
| 前端 `npm.cmd test`、`npm.cmd run build` | 47 项通过，生产构建通过 |
| 真实 API 与 `node tests/llm-browser.mjs` | Edge 通过 Vite 代理访问真实后端。连接、模板版本预览、普通对话、JSON、SSE、RAG 工具和审计历史通过 |
| HTTP 断开真实 SSE、无效密钥、模型目录缺项、非法工具路径 | 取消落库、上游拒绝或本地应用拒绝均已核对 |
| 默认配置下实际启动并查询项目、数据库和模型健康 | 基础服务正常，缺少对话模型时模型健康接口返回明确状态 |
| `git -c core.safecrlf=false diff --check`、dotenv 文件扫描、临时 Git 快照对比及日志凭据扫描 | 通过。合成仓库的工作区、暂存区与引用未变，执行与导入标记均未出现 |

真实 Azure、OpenAI 官方服务或其他独立兼容代理组合未执行。真实 DeepSeek 鉴权失败使用独立占位值检查。真实上游网络中断与超时未主动制造，自动化覆盖超时、限流和异常工具处理。完整硅基流动索引和对话组合未执行，已验证现有地址、模型、密钥与维度。未配置模型定价，费用保持为空。真实远程联调只发送合成问题与临时仓库中所授权的证据。本期未提交或推送 Git，也未使用 dotenv。

## 逐项验收

| 编号 | 验收项 | 结果 | 证据 |
| --- | --- | --- | --- |
| AC-01 | 前七期工程检查 | PASS | 回读工程和验收记录，128 项后端回归覆盖启动、数据库、Git、AST、依赖和知识库。 |
| AC-02 | DeepSeek Provider | PASS | 使用现有凭据连接 DeepSeek 官方地址，探测和实际推理均成功。 |
| AC-03 | OpenAI 兼容接口 | PASS | 通过 LangChain Chat Completions 实际访问 DeepSeek 的兼容 API。独立兼容网关未联调。 |
| AC-04 | 环境变量配置 | PASS | 读取现有命名及前缀别名，验收模型仅设于临时进程。当前 `DEBUG=release` 可正常启动。 |
| AC-05 | API Key 安全 | PASS | 代码使用 SecretStr，接口和审计只输出公开状态或元数据，敏感内容拒绝测试通过。 |
| AC-06 | Model Manager | PASS | 模型就绪检查、客户端复用、能力开关、温度和输出上限经测试。 |
| AC-07 | LLM Service | PASS | 统一 API 调用、工具和结构化处理的单测及真实 HTTP 已通过。 |
| AC-08 | Messages 管理 | PASS | 覆盖 LangChain 消息、顺序校验与非法角色拒绝。 |
| AC-09 | 多轮消息管理 | PASS | 测试用户与助手历史回传、顺序和长度上限。 |
| AC-10 | Prompt Registry | PASS | 模板列表、详情、版本及渲染测试通过。 |
| AC-11 | Prompt 模板 | PASS | 四类模板覆盖解释、变更摘要、证据回答、工具选择。 |
| AC-12 | Prompt 版本管理 | PASS | 迁移发布五个版本，真实 Edge 可以选择和预览历史版本。 |
| AC-13 | Prompt 变量校验 | PASS | 覆盖必要变量及额外变量校验。 |
| AC-14 | Tool Calling | PASS | 真实 DeepSeek 返回登记工具调用，后端执行并把证据返回给模型。 |
| AC-15 | Tool Registry | PASS | 实际登记 19 个只读或分析工具，支持列举、详情、禁用和参数校验。 |
| AC-16 | Tool 参数校验 | PASS | 校验参数模式、未知字段和不安全路径，真实 HTTP 拒绝越界路径。 |
| AC-17 | Tool 权限管理 | PASS | 登记工具、请求白名单、项目/快照授权和外部发送授权。跨项目与跨提交测试通过。 |
| AC-18 | Tool Executor | PASS | 执行器对工具设独立超时和结果上限，失败与拒绝可追踪。 |
| AC-19 | 内置 Git 工具 | PASS | 合成 Git 仓库验证项目/提交快照及比对记录读取，真实模型调用项目元信息工具成功。 |
| AC-20 | 内置 AST 工具 | PASS | 复用符号、签名、导入及调用引用仓储，真实上下文包含已保存 AST 摘要。 |
| AC-21 | 内置 Dependency 工具 | PASS | 依赖图和分析摘要复用 Phase 06，真实上下文包含依赖证据。 |
| AC-22 | 内置 Knowledge 工具 | PASS | 真实 Chroma 查得历史提交的分块和文件出处。 |
| AC-23 | 有界多轮工具调用 | PASS | 真实模型往返完成，自动测试覆盖重复调用、未知工具和超限行为。 |
| AC-24 | Structured Output | PASS | 真实远程调用验证 JSON Mode 和 Function Calling。 |
| AC-25 | Pydantic 校验 | PASS | 四个 Schema 禁止额外字段，解析后验证类型。 |
| AC-26 | JSON Mode | PASS | 真实 DeepSeek 生成 JSON，后端返回校验后的结构化结果。 |
| AC-27 | 非法输出处理 | PASS | 测试覆盖非法 JSON、有界修复与明确的结构化失败。 |
| AC-28 | Streaming | PASS | 真实流式请求收到模型文本分片和提供商用量。 |
| AC-29 | SSE | PASS | HTTP 验证事件序列，真实 Edge 显示流式输出和完成统计。 |
| AC-30 | 请求取消 | PASS | 单测验证取消，真实 HTTP 断开 SSE 后 SQLite 中记录为 `cancelled`。 |
| AC-31 | Token Usage | PASS | 真实 DeepSeek 返回正值用量，服务汇总，未配置单价时费用为空。 |
| AC-32 | 调用日志 | PASS | SQLite 通过请求 ID 查询实际模型、状态、模板版本和用量。 |
| AC-33 | 工具执行日志 | PASS | 真实查询工具调用明细，核对工具名、状态、耗时及请求关联。 |
| AC-34 | 异常处理 | PASS | 真实探测拒绝无效密钥、识别模型不存在，参数校验与失败响应由自动化覆盖。 |
| AC-35 | 重试机制 | PASS | 用模拟限流验证有界重试，错误信息经过统一转换。 |
| AC-36 | UnifiedAnalysisContext | PASS | 真实调用合并四类授权证据，带固定提交及来源。 |
| AC-37 | Git 数据适配 | PASS | 使用已保存比较与 Git 历史 Blob，临时仓库快照复核通过。 |
| AC-38 | AST 数据适配 | PASS | 由比较关联已存结构分析和符号摘要，限定版本侧。 |
| AC-39 | Dependency 数据适配 | PASS | 由依赖记录复用保存的图、统计和路径。 |
| AC-40 | RAG 数据适配 | PASS | 按知识库与提交过滤，返回 Chroma 检索结果和来源。 |
| AC-41 | FastAPI 接口 | PASS | OpenAPI 验证 16 条模型相关路径，前后端请求通过真实代理。 |
| AC-42 | 前端 LLM Playground | PASS | 真实 Edge 验证健康、聊天、结构化、SSE 和工具调用。 |
| AC-43 | 前端 Prompt 管理 | PASS | 真实 Edge 选择模板版本、填写变量并预览。 |
| AC-44 | 前端调用历史 | PASS | 真实 Edge 查看 DeepSeek 记录与对应 RAG 工具明细。 |
| AC-45 | 数据库迁移 | PASS | 当前默认 SQLite 升至 0006，校验无漂移。独立库升降级往返保留旧数据。 |
| AC-46 | 后端自动化测试 | PASS | pytest 128 项通过。 |
| AC-47 | Ruff 检查 | PASS | Ruff lint 通过，101 个文件满足格式检查。 |
| AC-48 | 前端自动化测试 | PASS | Vitest 47 项通过。 |
| AC-49 | 前端构建 | PASS | Vite 生产构建通过。 |
| AC-50 | 真实 DeepSeek API 联调 | PASS | 当前配置的 DeepSeek 模型列表和 `deepseek-flash` 实际对话通过。 |
| AC-51 | Tool Calling 真实联调 | PASS | DeepSeek 实际请求项目读取及 RAG 工具，执行与审计通过。 |
| AC-52 | Structured Output 真实联调 | PASS | 真实结构化 API 分别返回 JSON Mode 和函数式 Pydantic 结果。 |
| AC-53 | SSE 真实联调 | PASS | 验证 Token、usage、done，真实 Edge 收到回复。 |
| AC-54 | RAG 真实联调 | PASS | DeepSeek 读取临时 Chroma 的合成历史证据，回答引用 `order.py`。 |
| AC-55 | 安全检查 | PASS | 检查凭据、跨范围、路径、执行标记、Git 快照、无 dotenv 和无 diff 空白错误。 |
| AC-56 | 文档更新 | PASS | 任务书归档，README、数据库和大模型架构文档已更新。 |
| AC-57 | Phase 08 总结生成 | PASS | 本文件逐项记录实际验收并注明未执行的组合。 |

## 运行事项与 Phase 09 接口

正常启动前应显式提供一个对话模型，已验证的 ID 为 `deepseek-flash`。现有环境变量足够用于凭据和地址，启动进程仅需补齐模型。若采用独立的远程 Embedding 模式，应同时配置 Provider、维度和版本，并针对该配置使用对应知识库。已记录后续工作流可复用的服务、证据范围及审计关联方式，本期开发于模型基础设施交付后结束。 [Phase 09 适配建议](../architecture/llm-infrastructure-design.md#phase-09-接口建议)
