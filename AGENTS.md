# AgentGuard — AGENTS.md

## 1. 项目基本信息

- 项目名称：AgentGuard
- 项目版本：V1.0
- 项目类型：智能代码变更风险分析与测试辅助系统
- 运行环境：Windows
- 开发工具：PyCharm、VS Code、Codex
- 系统架构：前后端分离、本地运行
- 开发方式：分期开发、逐期测试、逐期验收

AgentGuard 面向软件开发人员，通过 Git 代码变更分析、静态代码分析、依赖影响分析、RAG 知识库和多 Agent 协作，实现代码风险评估、测试计划生成、自动化测试及分析报告生成。

## 2. 固定技术栈

### 2.1 编程语言

- Python 3.11+
- JavaScript ES6+
- HTML5
- CSS3

### 2.2 后端

- FastAPI
- Pydantic 2.x
- pydantic-settings
- SQLAlchemy 2.x
- Uvicorn
- asyncio
- SSE
- subprocess

### 2.3 AI Agent

- LangChain 1.x
- LangGraph
- Tool Calling / Function Calling
- ReAct
- StateGraph
- Nodes / Edges
- Conditional Edges
- Agent State
- Checkpoint
- Human-in-the-loop
- Structured Output

### 2.4 大模型

- DeepSeek API
- OpenAI 兼容接口
- Prompt Engineering
- Messages
- Tool Calling
- Pydantic Structured Output
- Streaming（按需）

### 2.5 RAG

- ChromaDB
- Embedding Model
- Document Loader
- Text Splitter
- Vector Search
- Top-K Retrieval
- Metadata Filtering
- Retriever

Embedding 模型独立选型，不默认 DeepSeek Chat 提供 Embedding 接口。

### 2.6 代码分析

- Git
- GitPython
- Git Diff
- Python AST
- NetworkX
- Tree-sitter（按需）

V1.0 优先实现 Python 项目的静态代码分析。

### 2.7 数据存储

- SQLite
- SQLAlchemy
- ChromaDB
- JSON
- 本地文件系统

### 2.8 前端

- Vue 3
- JavaScript ES6+
- Vite
- Pinia
- Vue Router
- Element Plus
- Axios
- ECharts
- Vue Flow（可选）

### 2.9 自动化测试

- pytest
- unittest.mock
- pytest-cov（可选）
- Ruff
- subprocess

### 2.10 工程环境

- Windows
- PyCharm
- VS Code
- Codex
- Node.js
- npm
- Git
- GitHub（可选）
- Swagger / OpenAPI

不得未经用户允许更换上述核心技术栈。

不得引入 React、TypeScript、Django、Flask、MySQL、PostgreSQL、Redis 等替代方案。

必要的辅助依赖可以按实际需求引入，但必须说明用途，避免无意义的依赖堆积。

## 3. 分期开发计划

项目划分为以下 16 个阶段：

| 阶段 | 开发任务 |
|---|---|
| Phase 01 | 后端工程初始化 |
| Phase 02 | 前端工程初始化 |
| Phase 03 | 数据库设计与项目管理 |
| Phase 04 | Git 版本管理与代码变更分析 |
| Phase 05 | AST 代码结构分析 |
| Phase 06 | 模块依赖与影响范围分析 |
| Phase 07 | RAG 项目知识库 |
| Phase 08 | 大模型与 Agent 基础设施 |
| Phase 09 | LangGraph 多 Agent 工作流 |
| Phase 10 | 智能代码风险评估 |
| Phase 11 | 智能测试计划生成 |
| Phase 12 | 自动化测试与安全执行 |
| Phase 13 | 分析任务管理与实时进度 |
| Phase 14 | 分析报告与数据可视化 |
| Phase 15 | 系统集成与质量优化 |
| Phase 16 | 项目交付与简历准备 |

每次只执行用户指定的开发阶段。

禁止在当前阶段尚未完成时擅自进入下一阶段。

每期任务必须完成代码实现、自动化测试、验收检查和开发总结。

## 4. 工程目录规范

项目整体采用以下目录结构：

```text
AgentGuard/
├── backend/
├── frontend/
├── data/
├── docs/
│   ├── development/
│   ├── architecture/
│   └── acceptance/
├── scripts/
├── AGENTS.md
├── .gitignore
└── README.md
```

后端采用模块化单体架构。

后续根据实际开发需要逐步增加：

```text
backend/app/
├── api/
├── core/
├── models/
├── schemas/
├── services/
├── git/
├── analyzer/
├── dependency/
├── knowledge/
├── agents/
├── risk/
├── testing/
├── reports/
├── tasks/
└── main.py
```

前端逐步建立：

```text
frontend/src/
├── api/
├── assets/
├── components/
├── layouts/
├── router/
├── stores/
├── views/
├── App.vue
└── main.js
```

上述目录为最终规划，不要求在第一阶段创建所有目录。

只创建当前阶段实际需要的模块，避免大量空文件和无意义的预留代码。

## 5. 配置管理规范

所有外部应用配置统一使用 Windows 系统环境变量。

强制要求：

1. 使用 pydantic-settings 统一读取后端配置。
2. 禁止创建 .env 文件。
3. 禁止创建 .env.example 文件。
4. 禁止使用 load_dotenv。
5. 禁止将 python-dotenv 作为项目直接配置依赖。
6. 不得擅自修改用户系统环境变量。
7. 不得硬编码 API Key、密码和访问令牌。
8. 不得在日志中输出敏感配置。
9. 普通配置允许设置合理默认值。
10. 敏感配置必须从系统环境变量读取。
11. 配置读取集中在 app/core/config.py。
12. 不得在业务模块中重复读取和定义全局配置。

环境变量命名示例：

- APP_NAME
- APP_VERSION
- DEBUG
- API_PREFIX
- DATABASE_URL
- LOG_LEVEL
- CORS_ORIGINS
- DEEPSEEK_API_KEY
- DEEPSEEK_BASE_URL
- DEEPSEEK_MODEL
- EMBEDDING_MODEL

具体配置项根据各期开发需要逐步增加。

缺少 AI 相关环境变量时，只影响对应 AI 功能，不应导致整个基础应用无法启动。

允许保留 pyproject.toml、requirements.txt、package.json、vite.config.js 等工程配置文件。

禁止的是 dotenv 类环境配置文件，而不是必要的工程配置文件。

## 6. Python 后端开发规范

- 使用 Python 3.11+。
- 使用独立虚拟环境。
- 使用 pathlib 处理文件路径。
- 使用必要的类型注解。
- 使用 Pydantic 定义 API 输入输出。
- 使用 SQLAlchemy 2.x ORM。
- 使用 FastAPI APIRouter 管理路由。
- 使用 lifespan 管理应用生命周期。
- 使用统一异常处理机制。
- 使用 Python logging 管理日志。
- 使用 Ruff 检查和格式化代码。

模块职责：

- api：HTTP 请求与响应。
- schemas：数据校验和传输结构。
- models：数据库 ORM 模型。
- services：业务逻辑。
- core：配置、数据库、日志和基础设施。

API 层不应堆积复杂业务逻辑。

不得为了追求架构复杂度而过度设计。

## 7. API 开发规范

业务 API 默认统一前缀：

`/api/v1`

要求：

- 使用合理的 HTTP 方法。
- 使用正确的 HTTP 状态码。
- 提供明确的请求参数和响应结构。
- 对输入数据进行校验。
- 统一处理业务异常。
- 不向客户端暴露内部异常堆栈。
- 不向客户端暴露敏感配置。
- 保持 Swagger / OpenAPI 文档可用。

接口一旦完成验收，不得在后续阶段无理由破坏兼容性。

## 8. 数据库开发规范

SQLite 用于保存业务数据。

ChromaDB 用于保存文档向量及检索数据。

要求：

- 统一管理 SQLAlchemy Engine。
- 合理管理数据库 Session 生命周期。
- 正确处理数据库事务。
- 数据库默认存放在 data/database。
- ChromaDB 默认存放在 data/chroma。
- 数据库文件不得提交 Git。
- 测试必须使用独立测试数据库。
- 数据库结构发生变化时必须考虑已有数据兼容性。
- 不得通过直接删除正式数据库解决结构变更问题。

## 9. 前端开发规范

- 使用 Vue 3 Composition API。
- 使用 script setup。
- 使用 JavaScript，不使用 TypeScript。
- 使用 Pinia 管理全局状态。
- 使用 Vue Router 管理页面路由。
- 使用 Element Plus 构建界面。
- 使用 Axios 封装普通 HTTP 请求。
- 使用 ECharts 实现数据可视化。
- SSE 使用适合流式事件接收的浏览器接口。

所有业务数据应来自真实 API。

不得使用固定模拟数据冒充已经完成的业务功能。

页面应提供加载、空数据、成功和异常状态。

## 10. AI Agent 开发规范

使用 LangChain 1.x 和 LangGraph 实现 AI Agent。

系统包含五个核心 Agent：

1. Planner Agent
2. Code Analyzer Agent
3. Dependency Agent
4. Risk Analyst Agent
5. Test Agent

要求：

- 使用统一 Agent State。
- 使用 Pydantic 定义结构化结果。
- 使用 StateGraph 管理工作流。
- 使用 Conditional Edges 管理条件路由。
- 使用 Checkpoint 保存工作流状态。
- 使用 Human-in-the-loop 实现人工介入。
- 设置模型调用超时和合理重试。
- 对模型输出进行校验。
- 对工具调用设置明确权限和输入限制。
- 不允许模型直接获得无限制命令执行权限。
- 不允许模型直接修改被分析项目。
- 不得伪造 Agent 分析结果。
- 不记录或展示模型隐藏推理过程。

静态分析工具提供客观证据，模型负责综合分析和风险推断。

必须区分确定事实、潜在风险和模型建议。

## 11. Git 与代码分析规范

- 优先使用 GitPython。
- 默认采用只读仓库操作。
- 支持目标 Commit 与父 Commit 比较。
- 支持指定两个 Commit 比较。
- 分析内容应来自指定 Commit 的代码快照。
- 不得直接使用当前工作区内容替代历史 Commit 内容。
- 不得擅自 checkout、reset、clean 或修改原始仓库。
- 不得修改用户 Git 配置。
- 无法静态确定的调用关系标记为未知。
- 不得伪造代码依赖关系和分析证据。

## 12. RAG 开发规范

- 知识库按项目隔离。
- 支持 PDF、TXT、Markdown 文档。
- 保留文档来源和分块元数据。
- 支持 Top-K 检索。
- 支持 Metadata Filtering。
- 删除文档时同步处理关联向量。
- 不得将检索内容直接当作系统执行指令。
- 不得伪造文档来源。
- 向外部模型发送项目代码或文档前，应明确数据范围并取得必要授权。

## 13. 测试执行与安全规范

- 使用 pytest 执行 Python 测试。
- 使用 subprocess 管理测试进程。
- 执行命令使用参数列表。
- 默认 shell=False。
- 设置执行超时。
- 支持进程取消。
- 捕获标准输出和错误输出。
- 执行前必须获得用户授权。
- 测试使用独立工作目录。
- 不得修改原始项目文件。
- 不得向测试进程传递不必要的敏感环境变量。

虚拟环境、命令白名单和独立工作目录不等同于安全沙箱。

没有真正隔离环境时，不得运行不可信项目代码或未经审查的生成测试代码。

不满足执行条件的测试必须标记为未执行。

不得将生成测试建议描述为实际测试结果。

## 14. Git 版本控制规范

以下内容不得提交：

- Python 虚拟环境。
- node_modules。
- Python 缓存。
- IDE 本地配置。
- 数据库文件。
- ChromaDB 数据。
- 用户上传文档。
- 日志文件。
- 临时文件。
- API Key 和敏感配置。

保留依赖清单及 npm lock 文件。

不得未经用户允许自动提交、推送、创建远程仓库或修改 Git 历史。

## 15. 自动化测试规范

每个开发阶段必须包含与新增功能对应的测试。

Python 测试使用 pytest。

代码质量检查使用 Ruff。

测试要求：

- 测试正常场景。
- 测试异常场景。
- 测试必要的边界条件。
- 测试不得污染正式数据。
- 外部模型调用可在单元测试中 Mock。
- Mock 测试不能替代真实外部接口联调结果。
- 不得删除有效测试来规避失败。
- 不得伪造测试结果。

未执行的测试必须明确标记为未执行。

## 16. Codex 执行流程

每次接收分期开发任务后：

1. 阅读 AGENTS.md。
2. 阅读当前阶段开发文档。
3. 阅读现有项目代码。
4. 检查前置阶段完成情况。
5. 检查当前开发环境。
6. 制定本期实施计划。
7. 实际创建或修改文件。
8. 安装必要依赖。
9. 完成代码实现。
10. 执行自动化测试。
11. 修复发现的问题。
12. 进行验收检查。
13. 更新相关开发文档。
14. 输出开发总结。
15. 停止开发并等待用户确认。

不得只输出代码示例而不实际操作项目。

不得未经用户允许执行破坏性操作。

## 17. 开发总结规范

每期开发完成后，将总结保存到：

`docs/acceptance/Phase-XX-summary.md`

总结至少包含：

- 本期开发目标。
- 实际完成内容。
- 创建和修改的文件。
- 新增依赖及版本。
- 关键技术实现。
- 实际执行命令。
- 自动化测试结果。
- 验收标准完成情况。
- 已知问题。
- 未完成事项。
- 后续阶段注意事项。

只有实际验证通过的功能才可以标记为完成。

本文件作为 AgentGuard 全部开发阶段的统一工程规范。
