# Windows 环境变量

后端从 `app/core/config.py` 的 Pydantic Settings 读取进程继承的系统环境。前端启动配置在 `frontend/local-config.js`。复杂值如来源列表使用 JSON。敏感值只配置于本机，诊断使用状态和错误码。

正式模式从后端设置取得 API 前缀，传给当前构建进程，产物通过同源请求访问 FastAPI。开发模式从同一配置导出 Vite 代理。启动、停止和重启脚本支持独立的 `-RuntimeDirectory` 参数。

| 环境变量 | 类型和默认值 | 用途 |
| --- | --- | --- |
| HOST、PORT | 字符串 127.0.0.1、整数 8000 | 本地后端绑定 |
| API_PREFIX | 字符串 /api/v1 | API 路径 |
| DATABASE_URL | SQLite URL，data/database/agentguard.db | 业务 SQLite |
| LOG_DIR、LOG_LEVEL | 路径 data/logs、枚举 INFO | 应用日志 |
| CORS_ORIGINS | 明确来源的 JSON 数组，默认本机 5173 | 跨源请求。通配、路径和凭据输入会触发配置校验错误 |
| AGENTGUARD_MAX_REQUEST_BYTES | 整数 2097152，1024 至 33554432 | 写请求正文上限。超限 HTTP 413 |
| DEEPSEEK_API_KEY、OPENAI_API_KEY | 可选敏感字符串 | 对应模型认证。缺少凭据影响相应 AI 功能 |
| AGENTGUARD_EMBEDDING_API_KEY | 可选敏感字符串 | 远程 Embedding 认证 |
| AGENTGUARD_APPROVAL_PRINCIPALS | JSON，默认空 | 本地身份、项目角色和 Token 摘要 |
| AGENTGUARD_CHROMA_DIR | 路径 data/chroma | 向量存储 |
| AGENTGUARD_REPORT_OUTPUT_DIR | 路径 data/reports | 报告导出 |
| AGENTGUARD_FRONTEND_PORT、AGENTGUARD_BACKEND_URL | 5173、http://127.0.0.1:8000 | 前端监听与代理 |

现有 Agent 限制、报告上限、任务并发、知识库索引和 Git 参数继续由同一 Settings 定义。Windows 的当前终端进程可覆写配置以运行隔离验收服务。

## 后端 Settings 字段索引

以下默认值来自代码，敏感值由本机配置提供。配置解析失败时返回 Settings 校验错误。

| 环境变量 | 类型 | 缺省值 |
| --- | --- | --- |
| APP_NAME | `str` | `'AgentGuard'` |
| APP_VERSION | `str` | `'1.0.0'` |
| DEBUG | `bool` | `False` |
| API_PREFIX | `str` | `'/api/v1'` |
| HOST | `str` | `'127.0.0.1'` |
| PORT | `int` | `8000` |
| LOG_LEVEL | `str` | `'INFO'` |
| DATABASE_URL | `str` | `'sqlite:///<项目根目录>/data/database/agentguard.db'` |
| LOG_DIR | `Path` | `WindowsPath('<项目根目录>/data/logs')` |
| CORS_ORIGINS | `list` | `['http://127.0.0.1:5173', 'http://localhost:5173']` |
| AGENTGUARD_MAX_REQUEST_BYTES | `int` | `2097152` |
| AGENTGUARD_GIT_TIMEOUT_SECONDS | `float` | `30` |
| AGENTGUARD_MAX_CHANGED_FILES | `int` | `1000` |
| AGENTGUARD_MAX_FILE_PATCH_BYTES | `int` | `524288` |
| AGENTGUARD_MAX_TOTAL_PATCH_BYTES | `int` | `10485760` |
| AGENTGUARD_MAX_COMMIT_PAGE_SIZE | `int` | `100` |
| AGENTGUARD_AST_MAX_FILE_BYTES | `int` | `1048576` |
| AGENTGUARD_AST_MAX_FILES | `int` | `500` |
| AGENTGUARD_AST_MAX_NODES | `int` | `100000` |
| AGENTGUARD_AST_MAX_DEPTH | `int` | `200` |
| AGENTGUARD_AST_TIMEOUT_SECONDS | `float` | `30` |
| AGENTGUARD_AST_MAX_CONCURRENT | `int` | `2` |
| AGENTGUARD_GRAPH_MAX_NODES | `int` | `10000` |
| AGENTGUARD_GRAPH_MAX_EDGES | `int` | `50000` |
| AGENTGUARD_GRAPH_MAX_DEPTH | `int` | `20` |
| AGENTGUARD_GRAPH_MAX_PATHS | `int` | `20` |
| AGENTGUARD_GRAPH_MAX_RESPONSE_NODES | `int` | `1000` |
| AGENTGUARD_GRAPH_MAX_CONCURRENT | `int` | `2` |
| AGENTGUARD_CHROMA_DIR | `Path` | `WindowsPath('<项目根目录>/data/chroma')` |
| AGENTGUARD_EMBEDDING_PROVIDER, EMBEDDING_PROVIDER | `Literal` | `'local'` |
| AGENTGUARD_EMBEDDING_MODEL, EMBEDDING_MODEL | `str` | `''` |
| AGENTGUARD_EMBEDDING_MODEL_VERSION, EMBEDDING_MODEL_VERSION | `str` | `''` |
| AGENTGUARD_EMBEDDING_DIMENSION, EMBEDDING_DIMENSION | `int` | `384` |
| AGENTGUARD_EMBEDDING_BASE_URL, EMBEDDING_BASE_URL | `pydantic.types.SecretStr  /  None` | `敏感配置` |
| AGENTGUARD_EMBEDDING_API_KEY, EMBEDDING_API_KEY | `pydantic.types.SecretStr  /  None` | `敏感配置` |
| AGENTGUARD_EMBEDDING_TIMEOUT | `float` | `60` |
| AGENTGUARD_EMBEDDING_MAX_RETRIES | `int` | `3` |
| AGENTGUARD_KB_EMBEDDING_BATCH_SIZE | `int` | `32` |
| AGENTGUARD_KB_MAX_FILE_BYTES | `int` | `1048576` |
| AGENTGUARD_KB_MAX_FILES | `int` | `2000` |
| AGENTGUARD_KB_CHUNK_SIZE | `int` | `1200` |
| AGENTGUARD_KB_CHUNK_OVERLAP | `int` | `150` |
| AGENTGUARD_KB_MAX_CHUNKS | `int` | `50000` |
| AGENTGUARD_KB_TOP_K | `int` | `5` |
| AGENTGUARD_KB_MAX_TOP_K | `int` | `20` |
| AGENTGUARD_KB_MAX_CONTEXT_CHARS | `int` | `20000` |
| AGENTGUARD_KB_MAX_CONCURRENT | `int` | `2` |
| AGENTGUARD_KB_TIMEOUT_SECONDS | `float` | `300` |
| AGENTGUARD_LLM_PROVIDER | `Literal` | `'deepseek'` |
| AGENTGUARD_LLM_BASE_URL, DEEPSEEK_BASE_URL, OPENAI_BASE_URL | `SecretStr` | `敏感配置` |
| AGENTGUARD_LLM_API_KEY | `pydantic.types.SecretStr  /  None` | `敏感配置` |
| DEEPSEEK_API_KEY | `pydantic.types.SecretStr  /  None` | `敏感配置` |
| OPENAI_API_KEY | `pydantic.types.SecretStr  /  None` | `敏感配置` |
| AGENTGUARD_LLM_MODEL, DEEPSEEK_MODEL, OPENAI_MODEL | `str` | `''` |
| AGENTGUARD_LLM_TIMEOUT | `float` | `60` |
| AGENTGUARD_LLM_MAX_RETRIES | `int` | `2` |
| AGENTGUARD_LLM_TEMPERATURE | `float` | `0.2` |
| AGENTGUARD_LLM_MAX_TOKENS | `int` | `4096` |
| AGENTGUARD_LLM_STREAM_ENABLED | `bool` | `True` |
| AGENTGUARD_LLM_THINKING_MODE | `Literal` | `'disabled'` |
| AGENTGUARD_LLM_TOOL_ENABLED | `bool` | `True` |
| AGENTGUARD_LLM_DISABLED_TOOLS | `list` | `由默认工厂生成` |
| AGENTGUARD_LLM_JSON_ENABLED | `bool` | `True` |
| AGENTGUARD_LLM_MAX_TOOL_ROUNDS | `int` | `3` |
| AGENTGUARD_LLM_MAX_TOOL_CALLS | `int` | `5` |
| AGENTGUARD_LLM_TOOL_TIMEOUT | `float` | `15` |
| AGENTGUARD_LLM_MAX_CONCURRENT | `int` | `3` |
| AGENTGUARD_LLM_MAX_MESSAGES | `int` | `30` |
| AGENTGUARD_LLM_MAX_CONTEXT_CHARS | `int` | `20000` |
| AGENTGUARD_LLM_MAX_OUTPUT_CHARS | `int` | `20000` |
| AGENTGUARD_LLM_LOG_CONTENT | `Literal` | `'metadata'` |
| AGENTGUARD_LANGGRAPH_CHECKPOINT_DB_PATH | `Path` | `WindowsPath('<项目根目录>/data/database/workflow-checkpoints.db')` |
| AGENTGUARD_LANGGRAPH_MAX_PARALLEL_AGENTS | `int` | `4` |
| AGENTGUARD_LANGGRAPH_DISABLED_AGENTS | `list` | `由默认工厂生成` |
| AGENTGUARD_LANGGRAPH_MAX_ACTIVE_WORKFLOWS | `int` | `3` |
| AGENTGUARD_LANGGRAPH_MAX_RETRIES | `int` | `2` |
| AGENTGUARD_LANGGRAPH_MAX_REANALYSIS | `int` | `1` |
| AGENTGUARD_LANGGRAPH_AGENT_TIMEOUT | `float` | `120` |
| AGENTGUARD_LANGGRAPH_WORKFLOW_TIMEOUT | `float` | `600` |
| AGENTGUARD_LANGGRAPH_MAX_FINDINGS | `int` | `100` |
| AGENTGUARD_LANGGRAPH_MAX_EVIDENCE | `int` | `200` |
| AGENTGUARD_LANGGRAPH_MAX_OUTPUT_TOKENS | `int` | `1800` |
| AGENTGUARD_LANGGRAPH_ENABLE_REVIEW_INTERRUPT | `bool` | `False` |
| AGENTGUARD_APPROVAL_ENABLED | `bool` | `True` |
| AGENTGUARD_APPROVAL_PRINCIPALS | `list` | `敏感配置` |
| AGENTGUARD_APPROVAL_DEFAULT_TIMEOUT | `int` | `1440` |
| AGENTGUARD_APPROVAL_MAX_REVIEWERS | `int` | `10` |
| AGENTGUARD_APPROVAL_MAX_STEPS | `int` | `5` |
| AGENTGUARD_APPROVAL_ALLOW_DELEGATION | `bool` | `True` |
| AGENTGUARD_APPROVAL_AUTO_EXPIRE | `bool` | `True` |
| AGENTGUARD_APPROVAL_REMINDER_ENABLED | `bool` | `True` |
| AGENTGUARD_APPROVAL_RESUME_TIMEOUT | `float` | `60` |
| AGENTGUARD_REMEDIATION_ENABLED | `bool` | `True` |
| AGENTGUARD_REMEDIATION_WORKSPACE_DIR | `Path` | `WindowsPath('E:/temp/agentguard-remediation')` |
| AGENTGUARD_REMEDIATION_MAX_PATCH_FILES | `int` | `5` |
| AGENTGUARD_REMEDIATION_MAX_PATCH_LINES | `int` | `300` |
| AGENTGUARD_REMEDIATION_MAX_RETRIES | `int` | `2` |
| AGENTGUARD_TASK_MAX_CONCURRENT | `int` | `6` |
| AGENTGUARD_TASK_QUEUE_CAPACITY | `int` | `100` |
| AGENTGUARD_TASK_MAX_RETRIES | `int` | `2` |
| AGENTGUARD_TASK_DEFAULT_TIMEOUT | `int` | `600` |
| AGENTGUARD_TASK_MAX_PER_PROJECT | `int` | `2` |
| AGENTGUARD_TASK_RECOVERY_ENABLED | `bool` | `True` |
| AGENTGUARD_TASK_LOG_RETENTION_DAYS | `int` | `30` |
| AGENTGUARD_TASK_EVENT_RETENTION_DAYS | `int` | `30` |
| AGENTGUARD_TASK_SHUTDOWN_TIMEOUT | `int` | `30` |
| AGENTGUARD_TASK_LOG_MAX_BYTES | `int` | `10485760` |
| AGENTGUARD_SSE_HEARTBEAT_SECONDS | `int` | `15` |
| AGENTGUARD_SSE_MAX_CONNECTIONS | `int` | `50` |
| AGENTGUARD_SSE_REPLAY_LIMIT | `int` | `1000` |
| AGENTGUARD_REPORT_OUTPUT_DIR | `Path` | `WindowsPath('<项目根目录>/data/reports')` |
| AGENTGUARD_REPORT_MAX_SIZE_MB | `int` | `20` |
| AGENTGUARD_REPORT_MAX_CONCURRENT | `int` | `2` |
| AGENTGUARD_REPORT_TIMEOUT_SECONDS | `int` | `120` |
| AGENTGUARD_REPORT_MAX_FINDINGS | `int` | `500` |
| AGENTGUARD_REPORT_MAX_EVIDENCE | `int` | `1000` |
| AGENTGUARD_DASHBOARD_DEFAULT_DAYS | `int` | `30` |
| AGENTGUARD_STATISTICS_MAX_DAYS | `int` | `365` |
| AGENTGUARD_GRAPH_MAX_VISIBLE_NODES | `int` | `300` |
| AGENTGUARD_GRAPH_MAX_VISIBLE_EDGES | `int` | `1000` |
| AGENTGUARD_RISK_SCORING_VERSION | `str` | `'1.0'` |
| AGENTGUARD_RISK_RULE_SET_VERSION | `str` | `'1.0'` |
| AGENTGUARD_RISK_REPORT_VERSION | `str` | `'1.0'` |
| AGENTGUARD_RISK_WEIGHTS | `ScoringWeights` | `由默认工厂生成` |
| AGENTGUARD_RISK_RULES | `RuleOptions` | `由默认工厂生成` |
| AGENTGUARD_RISK_MAX_FINDINGS | `int` | `100` |
| AGENTGUARD_RISK_GRAPH_MAX_NODES | `int` | `160` |
| AGENTGUARD_RISK_HISTORY_LIMIT | `int` | `30` |
| AGENTGUARD_RISK_REPORT_TIMEOUT | `float` | `20` |
| AGENTGUARD_RISK_ENABLE_AI_EXPLANATION | `bool` | `False` |
| AGENTGUARD_LLM_PRICE_TABLE | `dict` | `由默认工厂生成` |
