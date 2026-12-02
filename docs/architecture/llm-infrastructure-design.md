# Phase 08 大模型基础设施

## 服务与配置

Vue 模型工作台通过 FastAPI 访问 `LLMService`。应用生命周期创建并关闭服务、模型客户端、数据库和工具线程池。`ModelManager` 复用 LangChain 1.x 的异步 `ChatOpenAI` 客户端，把 DeepSeek 和其他 OpenAI 兼容接口统一为 Chat Completions。DeepSeek Provider 支持官方域名与回环开发端点。自有兼容网关使用 `AGENTGUARD_LLM_PROVIDER=openai` 和运行环境指定的 HTTPS 地址。回环允许 HTTP。认证、模型名和地址都由后端处理。 [DeepSeek Chat Completions](https://api-docs.deepseek.com/api/create-chat-completion/)

| 作用 | Windows 环境变量与优先级 |
| --- | --- |
| Provider | `AGENTGUARD_LLM_PROVIDER`，默认 `deepseek` |
| 地址 | `AGENTGUARD_LLM_BASE_URL` → `DEEPSEEK_BASE_URL` → `OPENAI_BASE_URL`。默认 DeepSeek 官方地址 |
| DeepSeek 凭据 | `AGENTGUARD_LLM_API_KEY` → `DEEPSEEK_API_KEY`。官方地址也支持回退到 `OPENAI_API_KEY` |
| 兼容网关凭据 | `AGENTGUARD_LLM_API_KEY` → `OPENAI_API_KEY` |
| 对话模型 | `AGENTGUARD_LLM_MODEL` → `DEEPSEEK_MODEL` → `OPENAI_MODEL`。缺少模型或密钥时，基础服务仍可启动 |
| 请求限制 | `AGENTGUARD_LLM_TIMEOUT`、`AGENTGUARD_LLM_MAX_RETRIES`、`AGENTGUARD_LLM_MAX_CONCURRENT`、`AGENTGUARD_LLM_MAX_MESSAGES`、`AGENTGUARD_LLM_MAX_CONTEXT_CHARS`、`AGENTGUARD_LLM_MAX_OUTPUT_CHARS` |
| 生成与工具 | `AGENTGUARD_LLM_TEMPERATURE`、`AGENTGUARD_LLM_MAX_TOKENS`、`AGENTGUARD_LLM_STREAM_ENABLED`、`AGENTGUARD_LLM_JSON_ENABLED`、`AGENTGUARD_LLM_THINKING_MODE`、`AGENTGUARD_LLM_TOOL_ENABLED`、`AGENTGUARD_LLM_DISABLED_TOOLS`（JSON 数组）、`AGENTGUARD_LLM_MAX_TOOL_ROUNDS`、`AGENTGUARD_LLM_MAX_TOOL_CALLS`、`AGENTGUARD_LLM_TOOL_TIMEOUT` |
| 用量 | `AGENTGUARD_LLM_PRICE_TABLE` 可按模型配置每百万输入和输出 Token 的单价 |

外部调用包括显式健康探测、模型请求和经授权的远程向量查询。常规状态查询只读取本地配置。已有 `EMBEDDING_API_KEY`、`EMBEDDING_BASE_URL`、`EMBEDDING_MODEL` 与 `EMBEDDING_PROVIDER` 分别作为 Phase 07 对应变量的别名。远程向量模式还需要维度和版本，按现有知识库配置校验。 [项目知识库设计](rag-knowledge-base-design.md)

## 消息、模板与输出

`LLMService` 用 LangChain 的 `SystemMessage`、`HumanMessage`、`AIMessage` 和 `ToolMessage` 组装有界对话。API 历史只接受用户和助手角色，服务生成系统与工具消息。模板用 `ChatPromptTemplate` 和 `MessagesPlaceholder` 渲染，`PromptRegistry` 校验必填和额外变量。SQLite 以模板标识和版本保存模板、变量声明、推荐参数和内容哈希。预览与真实调用可以固定版本。内置版本由开发者随迁移发布。

`CodeExplanation`、`ChangeSummary`、`EvidenceBasedAnswer`、`ToolSelectionResult` 由 Pydantic 校验。函数方式用 `with_structured_output`，JSON Mode 显式要求 JSON 并用 Pydantic 解析，非法输出最多请求一次修复。JSON Mode 能力取决于配置的模型提供商。 [DeepSeek JSON Mode](https://api-docs.deepseek.com/guides/json_mode/) · [DeepSeek Tool Calls](https://api-docs.deepseek.com/guides/tool_calls/)

## 只读工具和分析上下文

请求以 `Scope` 绑定项目、比较、AST 分析、依赖分析、知识库和完整 Commit SHA。服务核对记录所属项目及同一比较链，需要快照时选择比较的基准或目标提交。`UnifiedAnalysisContext` 聚合选中的 Git、AST、依赖与检索摘要，并保留项目、分析、SHA、路径等来源。历史代码来自 Git Blob，依赖读取 Phase 06 保存的图，RAG 读取 Phase 07 已发布索引。

`ToolRegistry` 按名称处理注册、禁用、列表、详情和 Pydantic 参数校验。`ToolExecutor` 只执行服务器注册并由请求选择的 `read` 或 `analyze` 工具。请求需要授权向对话模型发送其范围内的证据。远程向量模型另有查询授权。执行前重新校验项目、快照、分析记录和路径。证据用数据标记传递，限制结果大小并检查敏感路径和凭据模式。DeepSeek 默认关闭思考模式以供工具往返使用。启用思考模式时只提供兼容的调用，服务不暴露隐藏推理。 [DeepSeek 思考模式](https://api-docs.deepseek.com/guides/thinking_mode/)

仅有界模型与工具往返。默认最多三轮、五次工具调用、单工具 15 秒及三条并行模型请求。重复调用会被识别。模型无任意文件读取、命令执行、代码执行或持久化写入权限。工具超时后后台线程可能短时收尾，且只能继续已授权的只读操作。

## 流式响应、用量与审计

SSE 以 `start`、`token`、`tool_start`、`tool_result`、`usage`、`done` 或 `error` 表示生命周期，事件包含请求标识或可与启动事件关联。分片收到后会检查凭据模式。浏览器通过 AbortController 取消，后端记录中断状态。重试适用于超时、限流、连接中断和部分服务端错误，受次数及延时上限约束。已发送分片的流不会重新播放。

用量采用模型服务实际回传的数据，可汇总多次模型往返和缓存 Token。缺少统计时保留空值。仅配置单价时估算费用。SQLite 保留状态、请求 ID、模型、模板版本、用量、耗时和工具结果状态等元数据。提示正文、项目源码、完整工具参数及模型回复不进入调用审计表。 [数据库设计](database-design.md)

## API 和前端

以下路径相对于 `/api/v1/llm`。

| 方法 | 路径 | 用途 |
| --- | --- | --- |
| GET | `/health`、`/models` | 配置、能力及显式连接探测 |
| POST | `/chat`、`/structured`、`/tool-calling/run`、`/chat/stream` | 对话、Pydantic 输出、有界工具调用、SSE |
| GET | `/tools`、`/tools/{name}` | 查看配置后的工具及参数 Schema |
| POST | `/tools/{name}/validate` | 校验参数，不执行工具 |
| GET | `/prompts`、`/prompts/{slug}`、`/prompts/{slug}/versions` | 模板及版本浏览 |
| POST | `/prompts/{slug}/preview` | 校验变量并渲染预览 |
| GET | `/calls`、`/calls/{call_id}`、`/usage` | 查询与汇总元数据 |

浏览器的 `/llm` 页面提供模型试验台、模板管理和调用历史。模板管理支持只读浏览、选择版本与预览。工作台状态区显示连接、耗时和用量，响应区展示正文、结构化结果、工具状态与限长证据。

## Phase 09 接入

Phase 09 图节点接收已验证的 `Scope`，复用 `ToolRegistry` 和 `ToolExecutor` 收集各角色证据，使用 `PromptRegistry` 渲染版本化模板。内部调用可向 `LLMService` 提供可信的 Pydantic 输出类。公开 LLM API 的输出 Schema 仍由 Phase 08 的枚举控制。模型请求 ID 关联调用元数据与角色尝试。 [工作流与 Checkpoint](multi-agent-architecture.md)
