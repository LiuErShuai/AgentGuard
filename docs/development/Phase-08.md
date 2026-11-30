# AgentGuard V1.0 — Phase 08 DeepSeek + LangChain 1.x 大模型基础设施开发任务书

## 1. 项目基本信息

| 项目 | 内容 |
|---|---|
| 项目名称 | AgentGuard |
| 开发阶段 | Phase 08 |
| 阶段名称 | DeepSeek + LangChain 大模型基础设施 |
| 前置阶段 | Phase 01～07 |
| 核心技术 | DeepSeek API、LangChain 1.x |
| 后端 | Python 3.11+、FastAPI |
| 数据校验 | Pydantic 2.x |
| 数据库 | SQLite、SQLAlchemy |
| 异步处理 | asyncio |
| 实时通信 | SSE |
| 前端 | Vue 3、JavaScript |
| 测试 | pytest、unittest.mock、Ruff |

本期重点是建立 AgentGuard 的统一大模型调用基础设施。

本期不开发完整多 Agent 系统。

所有配置通过 Windows 系统环境变量管理。

禁止创建或使用：

- .env
- .env.example
- 其他用于保存 API Key 的本地配置文件

开发前必须完整阅读：

- AGENTS.md
- README.md
- docs/development/Phase-01.md 至 Phase-07.md
- docs/acceptance/Phase-01-summary.md 至 Phase-07-summary.md
- docs/architecture/database-design.md
- docs/architecture/dependency-analysis-design.md
- docs/architecture/rag-knowledge-base-design.md

特别检查 Phase 07 的实际完成情况。

如果 Phase 07 尚未完成：
- 允许独立开发 LLM 基础设施。
- 可以使用 Mock 验证接口。
- RAG 真实集成标记为 BLOCKED。
- 不得伪造 RAG 集成测试通过。

本期所有开发必须适配已有工程，不得推翻前七期架构。

---

# 2. 本期总体开发目标

建设一套可供未来多个 Agent 共同使用的大模型基础设施。

必须实现：

1. DeepSeek API 接入。
2. OpenAI 兼容接口适配。
3. LangChain 1.x 集成。
4. 统一 Chat Model 管理。
5. 模型配置管理。
6. Messages 消息管理。
7. Prompt Engineering。
8. Prompt Template 模板管理。
9. Prompt 版本管理。
10. Tool Calling。
11. LangChain Tool 定义。
12. Tool Registry 工具注册中心。
13. Tool 参数校验。
14. Tool 权限管理。
15. Tool 执行管理。
16. 有限制的多轮 Tool Calling。
17. Structured Output。
18. Pydantic 结构化输出。
19. JSON Mode。
20. 模型流式输出。
21. SSE 实时推送。
22. Token 使用统计。
23. 模型调用日志。
24. API 异常处理。
25. 超时和重试机制。
26. 模型调用成本统计。
27. 统一 LLM Service。
28. Git、AST、Dependency、RAG 数据适配。
29. 前后端模型测试页面。
30. 自动化测试。

本期结束后，AgentGuard 应拥有一套稳定的大模型调用层，Phase 09 的 LangGraph 工作流可以直接调用这些服务。

---

# 3. 技术架构

## 3.1 技术选型

### DeepSeek

使用 DeepSeek Chat Completions API。

要求：

- OpenAI 兼容接口。
- Chat Completion。
- Messages。
- Tool Calling。
- JSON 输出。
- Streaming。
- Token Usage。
- 错误处理。

API 地址、模型名称必须通过环境变量配置。

不得把具体模型 ID 硬编码到业务逻辑。

### LangChain 1.x

使用：

- langchain
- langchain-core
- langchain-openai
- ChatOpenAI
- ChatPromptTemplate
- PromptTemplate
- MessagesPlaceholder
- SystemMessage
- HumanMessage
- AIMessage
- ToolMessage
- @tool
- bind_tools()
- with_structured_output()
- Runnable 接口
- RunnableConfig

版本要求：

- 使用 LangChain 1.x。
- 使用与其兼容的 langchain-openai。
- 使用现有 Pydantic 2.x。
- 禁止使用已经废弃的旧版 AgentExecutor 架构。
- 禁止使用旧版 initialize_agent。
- 不要为了本期开发提前引入 LangGraph。

## 3.2 整体架构

```text
Vue 3 Frontend
       |
       v
FastAPI LLM API
       |
       v
LLM Service
       |
       +----------------------+
       |                      |
       v                      v
Model Manager          Prompt Manager
       |                      |
       v                      v
DeepSeek Provider      Prompt Templates
       |
       v
LangChain 1.x
       |
       +----------------------+
       |                      |
       v                      v
Tool Registry       Structured Output
       |
       v
Tool Execution Service
       |
       +----------------------+
       |          |           |
       v          v           v
    Git API    AST API     Dependency API
                              |
                              v
                         RAG Retriever
```

所有业务模块必须通过统一服务调用模型。

禁止各个业务模块直接创建 DeepSeek 客户端。

---

# 4. 工程目录规划

建议新增：

```text
backend/app/llm/
├── __init__.py
├── config.py
├── types.py
├── exceptions.py
├── factory.py
├── model_manager.py
├── service.py
├── message_builder.py
├── usage_tracker.py
├── callbacks.py
│
├── providers/
│   ├── __init__.py
│   ├── base.py
│   ├── deepseek.py
│   └── openai_compatible.py
│
├── prompts/
│   ├── __init__.py
│   ├── registry.py
│   ├── loader.py
│   ├── versioning.py
│   └── templates/
│       ├── code_explanation.py
│       ├── change_summary.py
│       ├── evidence_answer.py
│       └── tool_selection.py
│
├── tools/
│   ├── __init__.py
│   ├── base.py
│   ├── registry.py
│   ├── executor.py
│   ├── schemas.py
│   ├── permissions.py
│   ├── audit.py
│   └── builtin/
│       ├── git_tools.py
│       ├── ast_tools.py
│       ├── dependency_tools.py
│       ├── knowledge_tools.py
│       └── source_tools.py
│
├── structured/
│   ├── __init__.py
│   ├── base.py
│   ├── schemas.py
│   ├── parser.py
│   └── validator.py
│
├── streaming/
│   ├── __init__.py
│   ├── manager.py
│   ├── events.py
│   └── sse.py
│
└── context/
    ├── __init__.py
    ├── models.py
    ├── builder.py
    └── adapters.py
```

数据库模型：

- llm_call_log.py
- prompt_template.py
- tool_execution_log.py

API：

- llm.py
- prompts.py
- tools.py

业务服务：

- llm_service.py
- prompt_service.py
- tool_service.py

前端：

```text
frontend/src/
├── api/
│   └── llm.js
├── stores/
│   └── llm.js
├── views/
│   └── llm/
│       ├── LLMPlayground.vue
│       ├── PromptManagement.vue
│       ├── ModelSettings.vue
│       └── LLMCallHistory.vue
└── components/
    └── llm/
        ├── ChatPanel.vue
        ├── StreamingOutput.vue
        ├── ModelSelector.vue
        ├── PromptEditor.vue
        ├── ToolCallPanel.vue
        ├── StructuredOutputViewer.vue
        ├── TokenUsage.vue
        └── LLMCallDetail.vue
```

以上目录允许根据现有项目结构调整。

禁止重复创建已有服务。

---

# 5. 任务 08.01：前七期工程检查

开发前先检查：

1. FastAPI 服务结构。
2. SQLAlchemy 数据库结构。
3. Pydantic Schema 规范。
4. 现有 API 响应格式。
5. SSE 实现方式。
6. 异步任务管理。
7. 日志管理。
8. 异常处理机制。
9. Phase 04 Git Diff 数据。
10. Phase 05 AST 数据。
11. Phase 06 Dependency 数据。
12. Phase 07 Knowledge Base 数据。

重点确认：

- Git comparison_id。
- structure_analysis_id。
- dependency_analysis_id。
- knowledge_base_id。
- commit_sha。
- ChromaDB 检索接口。

必须输出一份工程兼容性检查结果。

不得猜测已有数据模型。

---

# 6. 任务 08.02：DeepSeek Provider

实现 DeepSeek Provider。

建议：

```python
class BaseLLMProvider:

    def get_chat_model(self, **kwargs):
        raise NotImplementedError

    def get_model_info(self):
        raise NotImplementedError

    async def health_check(self):
        raise NotImplementedError
```

实现：

DeepSeekProvider。

使用 LangChain 的 ChatOpenAI 适配 OpenAI 兼容接口。

要求：

- API Key。
- Base URL。
- Model。
- Timeout。
- Max Retries。
- Temperature。
- Max Tokens。
- Streaming。
- Tool Calling。
- Structured Output。

API Key 只能从系统环境变量读取。

模型初始化统一由 Factory 或 Model Manager 管理。

禁止在各个业务模块中重复初始化模型。

必须支持未来增加其他 OpenAI 兼容模型提供商。

---

# 7. 任务 08.03：模型配置管理

使用 Windows 系统环境变量。

建议：

| 环境变量 | 用途 | 默认值 |
|---|---|---|
| AGENTGUARD_LLM_PROVIDER | 模型提供商 | deepseek |
| AGENTGUARD_LLM_BASE_URL | API 地址 | https://api.deepseek.com |
| AGENTGUARD_LLM_API_KEY | API Key | 无 |
| AGENTGUARD_LLM_MODEL | 模型名称 | 无，需显式配置 |
| AGENTGUARD_LLM_TIMEOUT | 请求超时 | 60 |
| AGENTGUARD_LLM_MAX_RETRIES | 重试次数 | 2 |
| AGENTGUARD_LLM_TEMPERATURE | 温度 | 0.2 |
| AGENTGUARD_LLM_MAX_TOKENS | 输出 Token 限制 | 4096 |
| AGENTGUARD_LLM_STREAM_ENABLED | 是否支持流式输出 | true |
| AGENTGUARD_LLM_THINKING_MODE | 思考模式 | disabled |
| AGENTGUARD_LLM_MAX_TOOL_ROUNDS | 工具调用轮数 | 3 |
| AGENTGUARD_LLM_MAX_TOOL_CALLS | 单次最大工具调用次数 | 5 |
| AGENTGUARD_LLM_TOOL_TIMEOUT | 工具执行超时 | 15 |
| AGENTGUARD_LLM_MAX_CONTEXT_CHARS | 最大上下文字符数 | 20000 |
| AGENTGUARD_LLM_LOG_CONTENT | 调用日志内容策略 | metadata |

具体模型 ID 以用户配置和实际 API 支持情况为准。

要求：

- 启动时校验配置。
- 缺少 API Key 时返回明确错误。
- 缺少模型名称时返回明确错误。
- 不得打印 API Key。
- 不得将 API Key 写入数据库。
- 不得将 API Key 返回前端。
- 支持超时配置。
- 支持模型调用并发限制。
- 支持模型健康检查。

配置读取沿用现有项目设置机制。

禁止创建 .env 文件。

---

# 8. 任务 08.04：Model Manager

实现统一 Model Manager。

提供：

```python
get_chat_model()
get_streaming_model()
get_tool_calling_model()
get_structured_model()
get_model_metadata()
```

要求：

- 模型实例统一管理。
- 避免重复创建客户端。
- 支持普通调用。
- 支持流式调用。
- 支持工具调用。
- 支持结构化输出。
- 支持模型参数覆盖。
- 支持模型能力检查。

不同调用任务可以采用不同的模型参数。

例如：

- 普通代码解释。
- 代码变更总结。
- 结构化结果生成。
- Tool Calling。

不得将模型参数写死在业务代码中。

如果模型不支持某项能力，必须返回明确的能力错误。

---

# 9. 任务 08.05：统一 LLM Service

实现 LLMService。

提供统一方法：

```python
async def generate(
    messages,
    model_config=None,
    metadata=None
):
    pass

async def generate_stream(
    messages,
    model_config=None,
    metadata=None
):
    pass

async def generate_structured(
    messages,
    output_schema,
    model_config=None
):
    pass

async def generate_with_tools(
    messages,
    tools,
    model_config=None
):
    pass
```

实际签名可以根据已有异步架构调整。

所有调用统一经过 LLMService。

LLMService 负责：

1. 参数校验。
2. 模型选择。
3. 消息构建。
4. Prompt 组装。
5. 模型调用。
6. 输出解析。
7. 异常处理。
8. Token 统计。
9. 调用日志。
10. 结果返回。

统一返回：

- request_id。
- model。
- content。
- structured_data。
- tool_calls。
- usage。
- latency_ms。
- finish_reason。
- status。

不适用的字段允许为空。

---

# 10. 任务 08.06：Messages 消息管理

使用 LangChain 标准消息类型。

支持：

- SystemMessage。
- HumanMessage。
- AIMessage。
- ToolMessage。

实现 MessageBuilder。

要求：

- 统一消息转换。
- 支持历史对话。
- 支持系统提示词。
- 支持用户输入。
- 支持工具调用结果。
- 支持多轮对话。
- 限制消息数量。
- 限制上下文长度。
- 处理空消息。
- 处理异常消息。
- 保持 Tool Call ID 与 ToolMessage 对应。

对话历史需要明确项目和任务归属。

本期不实现完整长期记忆系统。

不提前开发 LangGraph Checkpoint。

---

# 11. 任务 08.07：Prompt Engineering

建立统一 Prompt 管理机制。

Prompt 必须与业务代码分离。

每个 Prompt 至少包含：

- prompt_id。
- name。
- description。
- version。
- system_template。
- user_template。
- input_variables。
- output_schema。
- model_parameters。
- created_at。

实现 PromptRegistry。

提供：

- register。
- get。
- list。
- validate。
- render。
- get_version。
- compare_versions。

要求：

- Prompt 模板可复用。
- Prompt 版本可追踪。
- 支持变量校验。
- 支持缺失变量检测。
- 支持模板渲染测试。
- 支持模板变更记录。
- 每次调用记录 Prompt ID 和版本。
- 禁止把 API Key 放入 Prompt。
- 不得将不可信代码内容拼入系统指令。

Prompt 设计应明确：

1. 模型角色。
2. 任务目标。
3. 输入数据。
4. 输出格式。
5. 约束条件。
6. 不确定性处理。
7. 证据引用要求。

本期先建立以下基础 Prompt：

- code_explanation。
- change_summary。
- evidence_answer。
- tool_selection。

不得提前创建最终 AI 风险评分 Prompt。

---

# 12. 任务 08.08：Structured Output

实现统一结构化输出机制。

优先使用 Pydantic 2.x。

定义基础 Schema：

### CodeExplanation

字段：

- summary。
- explanation。
- related_symbols。
- evidence。
- limitations。

### ChangeSummary

字段：

- change_type。
- changed_files。
- changed_symbols。
- summary。
- evidence。
- limitations。

### EvidenceBasedAnswer

字段：

- answer。
- evidence_items。
- confidence_level。
- limitations。

其中 confidence_level 表示证据充分程度，不代表经过校准的统计置信度。

### ToolSelectionResult

字段：

- selected_tools。
- reasoning_summary。
- parameters。
- limitations。

不需要在本期生成风险等级和风险评分。

实现：

```python
class StructuredOutputService:

    async def generate(
        self,
        messages,
        schema
    ):
        pass

    def validate(self, data, schema):
        pass

    def parse_json(self, content):
        pass
```

优先使用 LangChain 的 with_structured_output。

但必须先验证 DeepSeek 当前模型和接口对对应输出模式的实际支持。

提供两种适配路径：

1. Function Calling / Structured Tool Output。
2. JSON Mode + Pydantic 校验。

JSON Mode 必须在 Prompt 中明确要求输出 JSON。

必须处理：

- 非法 JSON。
- 空字符串。
- 缺失字段。
- 字段类型错误。
- 超出枚举范围。
- 输出截断。
- Schema 不兼容。
- 模型返回额外字段。

校验失败时允许有限次数修复重试。

不得无限请求模型。

必须保留原始错误信息和解析状态。

---

# 13. 任务 08.09：Tool Calling 基础

实现 LangChain Tool Calling。

使用：

- @tool。
- Pydantic 参数 Schema。
- bind_tools。
- AIMessage.tool_calls。
- ToolMessage。

要求：

- Tool 名称唯一。
- Tool 描述明确。
- 参数类型明确。
- 必填参数校验。
- 参数范围校验。
- 工具权限检查。
- 执行超时。
- 返回结果大小限制。
- 执行日志。
- 错误处理。

工具调用不能直接执行模型生成的任意 Python 代码。

不能将模型返回的字符串直接作为 Shell 命令。

不得允许模型任意访问本地文件系统。

所有 Tool 都必须经过 Tool Registry。

---

# 14. 任务 08.10：Tool Registry

实现工具注册中心。

统一工具定义：

- tool_name。
- description。
- args_schema。
- permission。
- enabled。
- timeout。
- max_result_size。
- handler。

提供：

```python
register_tool()
unregister_tool()
get_tool()
list_tools()
get_enabled_tools()
validate_tool()
```

工具必须经过白名单注册。

支持工具启用和禁用。

支持按项目、任务和用户权限限制工具。

禁止未经注册的工具执行。

禁止模型直接访问 Python 全局环境。

---

# 15. 任务 08.11：AgentGuard 内置工具

本期只开放只读工具。

复用前六期已有服务。

### Git 工具

建议：

- get_git_diff。
- get_changed_files。
- get_commit_info。

### AST 工具

建议：

- get_file_symbols。
- get_function_definition。
- get_class_definition。
- get_import_references。
- get_call_references。

### Dependency 工具

建议：

- get_dependency_summary。
- get_direct_dependents。
- get_transitive_impact。
- find_dependency_path。
- get_circular_dependencies。

### Knowledge 工具

复用 Phase 07：

- search_project_knowledge。
- get_knowledge_document。
- get_related_code_chunks。

### Source 工具

建议：

- get_source_snippet。
- get_file_metadata。

所有工具都必须复用现有业务服务。

不得重新实现 Git Diff、AST、NetworkX 和 ChromaDB。

所有工具必须支持 project_id 和对应的分析记录 ID。

对于历史 Commit 必须读取正确版本。

如果 Phase 07 的检索服务尚未完成，则 Knowledge 工具暂时不可用，并标记为 BLOCKED。

---

# 16. 任务 08.12：Tool 权限与安全

这是本期的重点。

工具权限分级：

| 权限 | 含义 |
|---|---|
| READ | 只读查询 |
| ANALYZE | 读取分析数据并计算 |
| WRITE | 修改数据 |
| EXECUTE | 执行命令或代码 |

本期只开放：

- READ。
- ANALYZE。

WRITE 和 EXECUTE 默认禁止。

所有模型 Tool Call 必须经过：

1. 工具名称检查。
2. 参数 Pydantic 校验。
3. 项目权限检查。
4. 资源 ID 检查。
5. 参数长度检查。
6. 文件路径检查。
7. 超时检查。
8. 执行结果大小检查。

特别要求：

- 不允许跨项目查询。
- 不允许跨 Commit 混用数据。
- 不允许路径穿越。
- 不允许执行任意 Shell 命令。
- 不允许执行任意 Python 代码。
- 不允许访问系统密钥。
- 不允许读取 .env 和密钥文件。
- 不允许模型自行修改 Git 仓库。
- 不允许模型修改数据库。
- 不允许模型直接操作 ChromaDB 底层文件。

模型生成的 Tool Call 参数一律视为不可信输入。

---

# 17. 任务 08.13：Tool Calling 执行服务

实现 ToolExecutor。

流程：

```text
用户请求
    |
    v
LLM Service
    |
    v
绑定允许使用的 Tools
    |
    v
模型返回 Tool Calls
    |
    v
Tool Registry
    |
    v
Pydantic 参数校验
    |
    v
权限检查
    |
    v
Tool Executor
    |
    v
调用已有业务服务
    |
    v
生成 ToolMessage
    |
    v
再次请求模型
    |
    v
最终响应
```

要求：

- 支持多个 Tool Call。
- 支持 Tool Call ID。
- 支持 ToolMessage。
- 支持调用失败反馈。
- 支持最大调用轮数。
- 支持最大工具调用数量。
- 支持单个工具超时。
- 支持整个任务超时。
- 支持工具禁用。
- 支持工具执行日志。

默认限制：

- 最大轮数：3。
- 最大调用次数：5。
- 单个工具超时：15 秒。

如果模型陷入重复工具调用，应停止执行并返回明确错误。

对于思考模式和工具调用的兼容性，必须按实际 DeepSeek 模型能力配置。不要强制要求所有模式使用 tool_choice=required；优先采用兼容的自动选择策略。

本期实现的是有界 Tool Calling 执行基础设施，不是完整自主 Agent。

---

# 18. 任务 08.14：ReAct 基础能力

为 Phase 09 预留 ReAct 所需的工具交互能力。

本期实现：

- 用户问题。
- 模型响应。
- Tool Call。
- Tool Result。
- 后续模型响应。
- 调用过程记录。

定义统一的工具交互事件：

- model_started。
- model_completed。
- tool_requested。
- tool_started。
- tool_completed。
- tool_failed。
- final_response。

注意：

本期不要求实现无限循环的 ReAct Agent。

不要求模型自主决定长期任务。

不要求多个 Agent 之间协作。

不要求 LangGraph StateGraph。

---

# 19. 任务 08.15：Streaming 流式响应

实现模型流式输出。

复用现有 FastAPI SSE 机制。

建议接口：

POST /llm/chat/stream

事件类型：

```text
event: start
data: {...}

event: token
data: {...}

event: tool_start
data: {...}

event: tool_result
data: {...}

event: usage
data: {...}

event: done
data: {...}
```

异常时：

```text
event: error
data: {...}
```

要求：

- 支持逐步推送文本。
- 支持客户端断开连接。
- 支持异步取消。
- 支持异常事件。
- 支持结束事件。
- 支持请求 ID。
- 支持 Token 统计。
- 支持工具调用事件。

对于 Structured Output，不允许将尚未完成的 JSON 片段冒充已校验结果。

对于工具调用流式结果，必须等待参数完整后再进行校验和执行。

不得将模型内部 reasoning_content 或隐藏推理过程作为普通用户内容推送。

---

# 20. 任务 08.16：Token Usage 统计

实现 UsageTracker。

至少统计：

- prompt_tokens。
- completion_tokens。
- total_tokens。
- model。
- provider。
- request_id。
- latency_ms。
- prompt_version。
- project_id。
- task_id。
- status。

如果 API 返回缓存 Token 或其他用量字段，允许扩展保存。

注意：

- 不同模型的 Token 单价不同。
- 价格不得硬编码。
- 通过可配置价格表计算费用。
- 未配置价格时只记录 Token。
- 不得伪造 Token 数量。
- 无法获取用量时记录 null。

流式请求需要正确处理最终用量信息。

不能只统计已经输出的文本字符数。

---

# 21. 任务 08.17：LLM 调用日志

新增 llm_call_logs。

字段建议：

- id。
- request_id。
- provider。
- model。
- project_id。
- task_id。
- prompt_id。
- prompt_version。
- input_tokens。
- output_tokens。
- total_tokens。
- latency_ms。
- finish_reason。
- status。
- error_type。
- error_message。
- created_at。

新增 tool_execution_logs。

字段建议：

- id。
- request_id。
- tool_call_id。
- tool_name。
- project_id。
- permission。
- status。
- duration_ms。
- error_type。
- created_at。

日志安全：

- 默认只保存调用元数据。
- 不保存 API Key。
- 不保存完整请求头。
- 不默认保存完整源代码和 Prompt 内容。
- 对敏感字段脱敏。
- 如果启用请求内容记录，必须有明确配置和长度限制。
- 错误日志不得泄露系统路径和凭证。

调用记录需要支持分页查询。

---

# 22. 任务 08.18：异常处理与重试

统一处理：

- API Key 无效。
- API 地址错误。
- 网络连接失败。
- 请求超时。
- API 限流。
- 服务端错误。
- 模型不可用。
- Token 超限。
- JSON 解析失败。
- Pydantic 校验失败。
- Tool Call 参数错误。
- Tool 执行失败。
- SSE 中断。

要求：

- 分类异常。
- 统一错误码。
- 有限次数重试。
- 指数退避。
- 随机抖动。
- 避免重复提交非幂等操作。
- 记录请求 ID。
- 提供可读错误信息。

对于 HTTP 400 等参数错误，不应盲目重试。

对于限流和临时服务错误，才考虑退避重试。

Structured Output 的修复重试必须设置独立次数限制。

---

# 23. 任务 08.19：统一分析上下文

本期将已有分析能力转换为统一 LLM 输入。

定义 UnifiedAnalysisContext。

至少包含：

- project_id。
- comparison_id。
- structure_analysis_id。
- dependency_analysis_id。
- knowledge_base_id。
- commit_sha。
- changed_files。
- changed_symbols。
- git_diff_summary。
- ast_summary。
- dependency_summary。
- retrieved_knowledge。
- evidence_references。
- limitations。

实际字段以已有工程为准。

不得将整个项目源代码无差别塞进模型上下文。

实现 ContextBuilder。

要求：

1. 根据任务选择所需分析数据。
2. 限制上下文长度。
3. 优先保留相关证据。
4. 去除重复内容。
5. 保留来源信息。
6. 保留 Commit 信息。
7. 区分确定事实和候选事实。
8. 标记缺失数据。
9. 标记 RAG 检索不完整。
10. 输出统一 Pydantic 数据结构。

禁止丢失证据来源。

禁止把模型生成的内容伪装成真实代码事实。

本期不进行最终风险等级判断。

---

# 24. 任务 08.20：FastAPI 接口

建议接口：

| 方法 | 路径 | 用途 |
|---|---|---|
| GET | /llm/health | 模型服务状态 |
| GET | /llm/models | 模型信息 |
| POST | /llm/chat | 普通模型调用 |
| POST | /llm/chat/stream | SSE 流式调用 |
| POST | /llm/structured | 结构化输出 |
| POST | /llm/tool-calling/run | 有界工具调用 |
| GET | /llm/calls | 调用记录 |
| GET | /llm/calls/{id} | 调用详情 |
| GET | /llm/usage | Token 用量统计 |
| GET | /llm/tools | 工具列表 |
| GET | /llm/tools/{name} | 工具详情 |
| POST | /llm/tools/{name}/validate | 工具参数校验 |
| GET | /llm/prompts | Prompt 列表 |
| GET | /llm/prompts/{id} | Prompt 详情 |
| GET | /llm/prompts/{id}/versions | Prompt 版本 |

接口要求：

- 使用 Pydantic Request/Response。
- 使用统一异常处理。
- 使用现有认证机制。
- 使用项目权限检查。
- 限制请求大小。
- 限制并发量。
- 不向前端返回 API Key。
- 不直接暴露内部 Python 异常。

不需要开放任意工具执行的公共接口。

---

# 25. 任务 08.21：前端 LLM Playground

实现 LLMPlayground.vue。

功能：

1. 模型选择。
2. 用户输入。
3. 系统提示词展示。
4. Prompt 模板选择。
5. 普通对话。
6. 流式对话。
7. 停止生成。
8. 结构化输出查看。
9. Tool Calling 过程查看。
10. Token Usage 查看。
11. 请求耗时展示。
12. 错误信息展示。

前端不直接保存 API Key。

所有模型调用通过后端完成。

Tool Calling 页面只展示工具执行结果，不提供绕过后端权限检查的能力。

## PromptManagement.vue

支持：

- Prompt 列表。
- Prompt 详情。
- Prompt 版本。
- Prompt 变量。
- 模板预览。
- 模板校验。

如果本期不实现 Prompt 编辑，可以先实现只读版本管理。

## LLMCallHistory.vue

展示：

- 模型名称。
- 请求时间。
- 请求状态。
- Token 用量。
- 请求耗时。
- Prompt 版本。
- 工具调用次数。

---

# 26. 任务 08.22：数据库设计

新增：

### llm_call_logs

保存模型调用元数据。

### prompt_templates

保存 Prompt 模板及版本。

### tool_execution_logs

保存工具执行记录。

数据库要求：

- 使用现有 SQLAlchemy Base。
- 使用现有 Alembic 迁移机制。
- 建立索引。
- 建立必要关联。
- 支持历史记录查询。
- 不重复建立数据库。
- 不删除已有数据。
- 不保存 API Key。

数据库迁移必须支持回滚。

---

# 27. 任务 08.23：性能与资源限制

建议环境变量：

| 环境变量 | 建议默认值 |
|---|---|
| AGENTGUARD_LLM_MAX_CONCURRENT | 3 |
| AGENTGUARD_LLM_MAX_MESSAGES | 30 |
| AGENTGUARD_LLM_MAX_CONTEXT_CHARS | 20000 |
| AGENTGUARD_LLM_MAX_OUTPUT_CHARS | 20000 |
| AGENTGUARD_LLM_MAX_TOOL_ROUNDS | 3 |
| AGENTGUARD_LLM_MAX_TOOL_CALLS | 5 |
| AGENTGUARD_LLM_TOOL_TIMEOUT | 15 |
| AGENTGUARD_LLM_LOG_CONTENT | metadata |

要求：

- 限制模型调用并发。
- 限制上下文长度。
- 限制输出长度。
- 限制工具调用次数。
- 限制工具执行时间。
- 支持请求取消。
- 防止重复请求。
- 避免阻塞 FastAPI 异步事件循环。

---

# 28. 任务 08.24：后端自动化测试

使用 pytest 和 unittest.mock。

## Provider 测试

- 配置读取。
- API Key 缺失。
- 模型名称缺失。
- 模型初始化。
- 模型参数覆盖。
- 健康检查。
- API 调用失败。
- 超时。
- 限流。

## Messages 测试

- SystemMessage。
- HumanMessage。
- AIMessage。
- ToolMessage。
- 多轮消息。
- 消息顺序。
- Tool Call ID 匹配。
- 上下文长度限制。

## Prompt 测试

- Prompt 注册。
- Prompt 查询。
- Prompt 版本。
- 变量校验。
- 模板渲染。
- 缺失变量。
- 非法模板。
- Prompt Hash。

## Structured Output 测试

- Pydantic 校验。
- 正确 JSON。
- 非法 JSON。
- 空输出。
- 缺少字段。
- 错误类型。
- 输出截断。
- 重试。
- Schema 不兼容。

## Tool Calling 测试

- Tool 注册。
- Tool 禁用。
- 参数校验。
- 未知工具。
- 权限不足。
- 跨项目访问。
- 跨 Commit 访问。
- Tool Call ID。
- ToolMessage。
- 多工具调用。
- 最大调用轮数。
- 重复工具调用。
- 执行超时。
- 结果大小限制。

## Streaming 测试

- 正常流式响应。
- 空响应。
- API 中断。
- 客户端断开。
- 取消请求。
- 错误事件。
- 最终 Usage。
- 工具调用事件。

## 安全测试

- API Key 泄露检查。
- 路径穿越。
- 任意 Shell 命令。
- 任意 Python 执行。
- 非白名单工具。
- 非授权项目。
- 敏感文件访问。

执行：

```powershell
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
```

---

# 29. 任务 08.25：前端自动化测试

至少测试：

- 模型状态。
- 模型选择。
- 普通对话。
- 流式响应。
- 停止生成。
- Structured Output。
- Tool Calling 展示。
- Token Usage。
- Prompt 选择。
- Prompt 版本。
- 调用历史。
- 错误处理。
- SSE 断开。
- 重复请求防护。

执行：

```powershell
npm run test
npm run build
```

---

# 30. 任务 08.26：真实端到端联调

使用真实 DeepSeek API 进行测试。

前提：

用户已通过 Windows 系统环境变量配置有效 API Key 和模型名称。

至少完成以下测试。

## 测试一：普通模型调用

输入：

请用三句话解释 Python AST 的作用。

验证：

- API 请求成功。
- 模型返回正常。
- 调用日志生成。
- Token Usage 正常记录。

## 测试二：Prompt 模板

调用 code_explanation 模板。

验证：

- Prompt 注册成功。
- 变量正确填充。
- 模板版本正确记录。
- 模型返回正常。

## 测试三：Structured Output

要求模型返回：

```json
{
  "summary": "订单创建逻辑",
  "explanation": "负责创建订单",
  "related_symbols": [
    "OrderService.create_order"
  ],
  "evidence": [],
  "limitations": []
}
```

验证：

- 返回内容能够解析。
- Pydantic 校验成功。
- 非法输出能正确处理。

## 测试四：Tool Calling

注册一个只读测试工具：

```python
@tool
def get_project_info(project_id: int) -> str:
    """查询项目基本信息。"""
    ...
```

让模型通过 Tool Calling 查询真实测试项目。

验证：

- 模型产生 Tool Call。
- 参数校验成功。
- 工具权限验证成功。
- 工具正常执行。
- ToolMessage 正确返回。
- 模型能够根据结果继续回答。

## 测试五：RAG 集成

前置条件：Phase 07 已真实完成。

通过 search_project_knowledge 查询测试项目中的 OrderService。

验证：

- 工具调用成功。
- ChromaDB 返回真实数据。
- 来源文件正确。
- Commit SHA 正确。
- 检索结果进入模型上下文。

## 测试六：SSE

验证：

- 前端能够实时接收文本。
- 内容逐步显示。
- 请求完成后正确结束。
- Token Usage 正确记录。
- 中断连接能够清理资源。

## 测试七：异常测试

验证：

- 错误 API Key。
- 不存在的模型。
- 网络断开。
- API 超时。
- 非法工具参数。
- Tool 执行失败。

没有真实 API Key 时，可以完成 Mock 测试，但真实 API 联调必须标记 BLOCKED，不能标记 PASS。

---

# 31. 任务 08.27：文档更新

新增：

docs/architecture/llm-infrastructure-design.md

必须包含：

1. LLM 总体架构。
2. DeepSeek Provider。
3. OpenAI 兼容接口。
4. LangChain 1.x 集成。
5. Model Manager。
6. LLM Service。
7. Messages 管理。
8. Prompt Engineering。
9. Prompt 版本管理。
10. Tool Calling。
11. Tool Registry。
12. Tool Executor。
13. Tool 权限。
14. Structured Output。
15. Pydantic Schema。
16. JSON Mode。
17. Streaming。
18. SSE。
19. Token Usage。
20. 调用日志。
21. 异常处理。
22. 上下文构建。
23. 安全机制。
24. API 设计。
25. Phase 09 LangGraph 适配方案。

更新：

- README.md。
- docs/architecture/database-design.md。
- docs/architecture/llm-infrastructure-design.md。

---

# 32. 任务 08.28：验收标准

| 编号 | 验收项目 |
|---|---|
| AC-01 | 前七期工程检查 |
| AC-02 | DeepSeek Provider |
| AC-03 | OpenAI 兼容接口 |
| AC-04 | 环境变量配置 |
| AC-05 | API Key 安全 |
| AC-06 | Model Manager |
| AC-07 | LLM Service |
| AC-08 | Messages 管理 |
| AC-09 | 多轮消息管理 |
| AC-10 | Prompt Registry |
| AC-11 | Prompt 模板 |
| AC-12 | Prompt 版本管理 |
| AC-13 | Prompt 变量校验 |
| AC-14 | Tool Calling |
| AC-15 | Tool Registry |
| AC-16 | Tool 参数校验 |
| AC-17 | Tool 权限管理 |
| AC-18 | Tool Executor |
| AC-19 | 内置 Git 工具 |
| AC-20 | 内置 AST 工具 |
| AC-21 | 内置 Dependency 工具 |
| AC-22 | 内置 Knowledge 工具 |
| AC-23 | 有界多轮工具调用 |
| AC-24 | Structured Output |
| AC-25 | Pydantic 校验 |
| AC-26 | JSON Mode |
| AC-27 | 非法输出处理 |
| AC-28 | Streaming |
| AC-29 | SSE |
| AC-30 | 请求取消 |
| AC-31 | Token Usage |
| AC-32 | 调用日志 |
| AC-33 | 工具执行日志 |
| AC-34 | 异常处理 |
| AC-35 | 重试机制 |
| AC-36 | UnifiedAnalysisContext |
| AC-37 | Git 数据适配 |
| AC-38 | AST 数据适配 |
| AC-39 | Dependency 数据适配 |
| AC-40 | RAG 数据适配 |
| AC-41 | FastAPI 接口 |
| AC-42 | 前端 LLM Playground |
| AC-43 | 前端 Prompt 管理 |
| AC-44 | 前端调用历史 |
| AC-45 | 数据库迁移 |
| AC-46 | 后端自动化测试 |
| AC-47 | Ruff 检查 |
| AC-48 | 前端自动化测试 |
| AC-49 | 前端构建 |
| AC-50 | 真实 DeepSeek API 联调 |
| AC-51 | Tool Calling 真实联调 |
| AC-52 | Structured Output 真实联调 |
| AC-53 | SSE 真实联调 |
| AC-54 | RAG 真实联调 |
| AC-55 | 安全检查 |
| AC-56 | 文档更新 |
| AC-57 | Phase 08 总结生成 |

每项验收状态：

- PASS。
- FAIL。
- BLOCKED。
- NOT RUN。

每项必须提供真实验证依据。

---

# 33. 本期禁止事项

- 禁止创建 .env 文件。
- 禁止将 API Key 写入代码。
- 禁止将 API Key 返回前端。
- 禁止在业务模块中重复创建模型客户端。
- 禁止使用 LangChain 旧版 AgentExecutor。
- 禁止使用旧版 initialize_agent。
- 禁止提前实现 LangGraph。
- 禁止提前实现多 Agent。
- 禁止提前实现 Checkpoint。
- 禁止提前实现完整 Human-in-the-loop。
- 禁止无限 Tool Calling。
- 禁止任意 Shell 执行。
- 禁止任意 Python 执行。
- 禁止模型直接修改 Git 仓库。
- 禁止模型直接修改数据库。
- 禁止绕过 Tool Registry。
- 禁止跨项目读取数据。
- 禁止丢失 Commit 版本信息。
- 禁止伪造 Token Usage。
- 禁止伪造 API 调用结果。
- 禁止伪造测试结果。
- 禁止提前开发最终风险评分功能。
- 禁止删除已有数据库。
- 禁止擅自 Git Commit 或 Push。

---

# 34. 最终交付

生成：

docs/acceptance/Phase-08-summary.md

必须包含：

1. 前七期工程检查结果。
2. DeepSeek 接入情况。
3. 实际使用的模型名称。
4. OpenAI 兼容接口情况。
5. LangChain 版本。
6. Provider 设计。
7. Model Manager 实现。
8. LLM Service 实现。
9. Messages 管理。
10. Prompt Engineering。
11. Prompt 版本管理。
12. Tool Calling 实现。
13. Tool Registry。
14. 内置工具清单。
15. Tool 权限设计。
16. Tool 执行限制。
17. Structured Output。
18. Pydantic Schema。
19. JSON Mode。
20. Streaming。
21. SSE。
22. Token Usage。
23. 模型调用日志。
24. 异常处理。
25. UnifiedAnalysisContext。
26. Git、AST、Dependency 数据适配。
27. RAG 数据适配情况。
28. 数据库迁移。
29. API 接口清单。
30. 前端功能。
31. 安全测试结果。
32. 后端测试结果。
33. 前端测试结果。
34. Ruff 检查结果。
35. 前端构建结果。
36. 真实 DeepSeek 联调结果。
37. 真实 Tool Calling 联调结果。
38. 真实 Structured Output 联调结果。
39. 真实 SSE 联调结果。
40. 真实 RAG 联调结果。
41. AC-01 至 AC-57 验收结果。
42. 已知问题。
43. Phase 09 架构建议。

必须区分：

- 已完成。
- 部分完成。
- 未实现。
- BLOCKED。
- NOT RUN。

所有测试结果必须来自实际执行。

完成 Phase 08 后停止开发，等待用户确认。

---

# 35. Codex 最终执行指令

请完整阅读本开发任务书和 AgentGuard 前七期全部开发成果。

首先检查前七期实际工程结构和数据模型，特别关注 Phase 07 的 RAG 知识库接口。

严格按照以下顺序开发：

1. 检查前七期工程成果。
2. 检查 Phase 07 RAG 完成情况。
3. 设计 LLM 基础架构。
4. 实现 DeepSeek Provider。
5. 实现模型配置管理。
6. 实现 Model Manager。
7. 实现统一 LLM Service。
8. 实现 Messages 管理。
9. 实现 Prompt Registry。
10. 实现 Prompt 模板。
11. 实现 Prompt 版本管理。
12. 实现 Structured Output。
13. 实现 Pydantic Schema。
14. 实现 JSON Mode。
15. 实现 Tool Calling。
16. 实现 Tool Registry。
17. 实现 Tool 权限管理。
18. 实现 Tool Executor。
19. 实现 Git 内置工具。
20. 实现 AST 内置工具。
21. 实现 Dependency 内置工具。
22. 实现 Knowledge 内置工具。
23. 实现有界多轮 Tool Calling。
24. 实现 Streaming。
25. 实现 SSE。
26. 实现 Token Usage。
27. 实现模型调用日志。
28. 实现异常处理和重试。
29. 实现 UnifiedAnalysisContext。
30. 完成 FastAPI 接口。
31. 完成数据库迁移。
32. 完成前端 LLM Playground。
33. 完成 Prompt 管理页面。
34. 完成调用历史页面。
35. 完成后端自动化测试。
36. 完成前端自动化测试。
37. 执行 Ruff 检查。
38. 执行前端构建。
39. 完成真实 DeepSeek API 联调。
40. 完成 Tool Calling 联调。
41. 完成 Structured Output 联调。
42. 完成 SSE 联调。
43. 完成 RAG 联调。
44. 完成安全测试。
45. 更新开发文档。
46. 完成 AC-01 至 AC-57 验收。
47. 生成 Phase-08-summary.md。

最终交付一个能够统一调用 DeepSeek、使用 LangChain 1.x 管理 Prompt、执行受控 Tool Calling、生成 Pydantic 结构化结果、提供 SSE 流式响应，并能够读取 AgentGuard Git、AST、Dependency 和 RAG 分析数据的大模型基础设施。

本期只完成大模型基础设施，不开发 LangGraph 多 Agent 工作流。

完成 Phase 08 后停止开发，等待用户确认。