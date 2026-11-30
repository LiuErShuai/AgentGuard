# AgentGuard

AgentGuard 是面向软件开发人员的本地代码变更风险分析与测试辅助系统。Phase 08 支持 Git 版本比较、Python 结构与依赖分析、历史提交知识检索，以及使用 DeepSeek 的模型工作台。

后端使用 Python 3.11+、FastAPI、Uvicorn、Pydantic 2、pydantic-settings、SQLAlchemy 2 和 SQLite。Alembic 管理迁移，GitPython 读取本地 Git 元数据及 Diff，Python 标准库 AST 解析历史快照。前端使用 JavaScript、Vue 3、Vite、Element Plus、Pinia、Vue Router 和 Axios。ECharts 供后续可视化使用。

| 目录 | 用途 |
| --- | --- |
| `backend/app/` | 后端应用、API、配置、数据库与响应模型 |
| `backend/tests/` | 使用临时 SQLite 和临时日志目录的测试 |
| `frontend/` | Vue 工作台、Vite 代理、路由和前端测试 |
| `data/` | 本地数据库、日志和后续阶段的运行数据 |
| `docs/` | 开发任务书、架构与验收文档 |
| `scripts/` | Windows 后端启动脚本 |

## 安装

从项目根目录打开 PowerShell。已有可用的 `backend/.venv` 时，可以跳过创建虚拟环境的命令。

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic current
```

启动前先对所选数据库执行迁移。使用自定义 `DATABASE_URL` 时，请在同一终端设置它之后再执行迁移和启动。已有业务数据库应先备份；Phase 03 的初始迁移可以在已有 Phase 01 SQLite 文件上增量建表。项目页面提示尚未迁移时，运行上面的 `upgrade head`。

## 配置

后端通过 `backend/app/core/config.py` 读取 Windows 环境变量。以下示例只影响当前 PowerShell 和其子进程。

```powershell
$env:HOST = '127.0.0.1'
$env:PORT = '8000'
$env:DEBUG = 'false'
$env:CORS_ORIGINS = '["http://127.0.0.1:5173","http://localhost:5173"]'
```

| 变量 | 默认值 |
| --- | --- |
| `APP_NAME` / `APP_VERSION` | `AgentGuard` / `1.0.0` |
| `DEBUG` | `false`。设为 `true` 启用自动重载 |
| `API_PREFIX` | `/api/v1` |
| `HOST` / `PORT` | `127.0.0.1` / `8000` |
| `LOG_LEVEL` | `INFO` |
| `DATABASE_URL` | 指向 `data/database/agentguard.db` 的 SQLite 文件 URL |
| `LOG_DIR` | `data/logs/` |
| `CORS_ORIGINS` | 示例中的两个本地前端地址，使用 JSON 数组 |

SQLite 支持如 `sqlite:///data/database/alternate.db` 的文件 URL。数据库和日志的相对路径均以项目根目录为基准。若当前环境中的 `DEBUG` 值无法解析，可按上例为本次启动设置 `false`。

## 启动与验证

在项目根目录执行 `.\scripts\start_backend.bat`。脚本也支持从其他目录通过完整路径启动。在 `backend/` 中可等效执行 `.\.venv\Scripts\python.exe -m app`。

在 PyCharm 中选择 `backend/.venv/Scripts/python.exe` 作为解释器，新建 Python 运行配置，启动类型设为模块，模块名填 `app`，工作目录设为 `backend/`。可在该运行配置中设置本次启动所需的环境变量。

默认服务地址为 `http://127.0.0.1:8000`。

- `GET /` 返回应用名称、版本和运行状态。
- `GET /api/v1/health` 检查 HTTP 服务。
- `GET /api/v1/health/database` 连接 SQLite 并执行 `SELECT 1`，连接失败返回 503。
- API 文档位于 `/docs`、`/redoc` 和 `/openapi.json`。

使用 Ctrl+C 停止服务。默认运行日志位于 `data/logs/agentguard.log`。

## 管理本地 Git 项目

在「项目管理」选择「新增项目」，粘贴 Windows 本地绝对路径，例如 `D:\Projects\示例仓库` 或 `D:/Projects/示例仓库`。仓库中的子目录会解析为工作区根目录。可先验证路径、分支和 HEAD，再保存。空仓库可以注册，Bare 仓库和网络共享路径暂不支持。

列表支持名称或描述搜索、状态过滤、排序、分页和状态刷新。编辑可以修改名称、描述和主要语言。删除确认后，只移除 AgentGuard 的注册记录，本地 Git 仓库和源代码保留。语言是登记信息，V1.0 优先支持 Python 静态分析。

| 方法与路径（默认前缀 `/api/v1`） | 用途 |
| --- | --- |
| `POST /projects/validate` | 验证 `repository_path`，返回工作区根目录、分支、HEAD 和验证结果 |
| `POST /projects` | 创建注册记录 |
| `GET /projects` | 列表，支持 `page`、`page_size`、`keyword`、`status`、`sort_by`、`sort_order` |
| `GET /projects/statistics` | 当前保存的状态计数 |
| `GET /projects/{id}` | 查看项目 |
| `PATCH /projects/{id}` | 编辑 `name`、`description` 或 `language` |
| `DELETE /projects/{id}` | 删除注册，成功返回 204 |
| `POST /projects/{id}/refresh` | 重新检测本机仓库 |

数据表与约束见[数据库设计](docs/architecture/database-design.md)。

## 测试与代码检查

在 `backend/` 中执行以下命令。

```powershell
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
```

## 启动前端及联调

Node.js 需满足 Vite 8 的 `^20.19.0 || >=22.12.0` 要求。已使用 Node.js 24.8.0 和 npm 11.14.0 验证。

```powershell
cd frontend
npm ci
npm run dev
```

如需使用独立脚本，在项目根目录执行 `.\scripts\start_frontend.bat`。安装前后端依赖后，也可在根目录用 `.\scripts\start_agentguard.bat` 一键启动。它为新启动的服务分别打开窗口，识别已响应的 AgentGuard 实例，并等待前后端响应。浏览器打开 `http://127.0.0.1:5173` 后，在工作台查看实际数据库状态。可在各服务窗口按 Ctrl+C 停止服务。

| Windows 环境变量 | 默认值 |
| --- | --- |
| `AGENTGUARD_FRONTEND_HOST` | `127.0.0.1` |
| `AGENTGUARD_FRONTEND_PORT` | `5173` |
| `AGENTGUARD_BACKEND_URL` | `http://127.0.0.1:8000` |
| `VITE_API_PREFIX` | `/api/v1` |

若更改后端 `PORT` 或 `API_PREFIX`，同时设置对应的前端变量，再重启两个服务。

```powershell
$env:DEBUG = 'false'
$env:PORT = '8010'
$env:API_PREFIX = '/local/v1'
$env:AGENTGUARD_BACKEND_URL = 'http://127.0.0.1:8010'
$env:VITE_API_PREFIX = '/local/v1'
.\scripts\start_agentguard.bat
```

Vite 开发代理将同源的 API 路径转发到 FastAPI。构建产物中的 API 地址仍是相对路径，正式部署时需提供同源代理与 SPA 路由回退。浏览器构建仅公开 API 前缀。

在 `frontend/` 中运行：

```powershell
npm test
npm run build
npm run test:browser
```

浏览器验证需要已启动的前后端及 Microsoft Edge。其他 Chromium 浏览器可通过 `AGENTGUARD_BROWSER_PATH` 指定可执行文件。若只启动了 Vite，可运行 `node tests/browser.mjs --offline` 验证真实断联。加上 `--recover` 后，可在检测到离线时启动后端以验证手动刷新恢复。

项目 CRUD 浏览器验收使用空的隔离数据库、带提交的临时仓库及其 `source` 子目录。给测试进程设置 `AGENTGUARD_E2E_REPOSITORY`（临时工作区绝对路径）和 `AGENTGUARD_E2E_HEAD`（测试仓库 HEAD SHA），然后在 `frontend/` 运行 `node tests/projects-browser.mjs create`。以相同的测试数据库重启后端，再运行 `node tests/projects-browser.mjs after-restart` 验证持久化和删除。

## Git 历史和比较

迁移到 `0002_git_history` 后，从项目详情打开「Git 提交历史」。可按分支、说明、SHA、作者和时间筛选。从提交详情打开父提交比较，也可在「代码变更分析」输入两个提交 SHA。固定版本、参数及差异会保存，可在「Git 比较历史」查询和删除。

项目下的 `/branches`、`/commits` 和 `/commits/{sha}/parents` 提供 Git 查询。默认前缀下，`POST /api/v1/projects/{id}/comparisons` 生成比较，`GET /api/v1/comparisons` 查询历史，`/api/v1/comparisons/{id}/files` 提供文件列表，其下的 `/{file_id}` 提供 Patch。

本期无新增外部依赖。验证使用 Git for Windows 2.47.1。读取层需要 Git 的 `--attr-source` 和 `show-ref --exists`。部分结果带覆盖范围和截断警告，二进制行数为空。

| Windows 环境变量 | 默认值 |
| --- | --- |
| `AGENTGUARD_GIT_TIMEOUT_SECONDS` | 30 |
| `AGENTGUARD_MAX_CHANGED_FILES` | 1000 |
| `AGENTGUARD_MAX_FILE_PATCH_BYTES` | 524288 |
| `AGENTGUARD_MAX_TOTAL_PATCH_BYTES` | 10485760 |
| `AGENTGUARD_MAX_COMMIT_PAGE_SIZE` | 100 |

Git 浏览器验收使用隔离 SQLite 和测试仓库。在 `backend/` 中用虚拟环境运行 `python -m tests.git_fixture <新临时目录的绝对路径>`，将 JSON 输出设置为测试进程的 `AGENTGUARD_GIT_FIXTURE`。在 `frontend/` 运行 `node tests/git-browser.mjs create`，用同一测试库重启后端后执行 `node tests/git-browser.mjs after-restart`。

参见[数据库设计](docs/architecture/database-design.md)、[Git 分析设计](docs/architecture/git-analysis-design.md)、[Phase 04 任务书](docs/development/Phase-04.md)和[验收总结](docs/acceptance/Phase-04-summary.md)。

## Python 代码结构分析

启动前在 `backend/` 执行 `.\.venv\Scripts\python.exe -m alembic upgrade head`，将所选 SQLite 数据库迁移到 `0003_structure_analysis`。从 Git 比较详情点击「开始代码结构分析」。选择文件和符号后可对照签名、成员、导入、调用点及 Diff 行。结果会保存到比较历史和工作台。

支持已比较的 `.py` 和 `.pyi` 普通文本 Blob。语法支持范围由后端解释器版本决定，动态调用统一保留为未解析。部分失败、截断和超限均显示对应的分析状态。

| Windows 环境变量 | 默认值 |
| --- | --- |
| `AGENTGUARD_AST_MAX_FILE_BYTES` | 1048576 |
| `AGENTGUARD_AST_MAX_FILES` | 500 |
| `AGENTGUARD_AST_MAX_NODES` | 100000 |
| `AGENTGUARD_AST_MAX_DEPTH` | 200 |
| `AGENTGUARD_AST_TIMEOUT_SECONDS` | 30 |
| `AGENTGUARD_AST_MAX_CONCURRENT` | 2 |

在默认 API 前缀下，`POST /comparisons/{id}/structure-analyses` 创建分析，同一路径的 GET 查询比较下的历史。`GET /structure-analyses` 查询最近记录，`/structure-analyses/{id}` 提供摘要及其 `/files`、`/symbols`、`/changes`、`/imports`、`/calls` 子资源。

在隔离 SQLite 上执行浏览器验收。在 `backend/` 中用虚拟环境运行 `python -m tests.structure_fixture <新临时目录的绝对路径>`，将输出 JSON 放入测试进程的 `AGENTGUARD_STRUCTURE_FIXTURE`。在 `frontend/` 依次运行 `node tests/structure-browser.mjs create`、以同一数据库重启后端、运行 `node tests/structure-browser.mjs after-restart`。

参见[静态分析设计](docs/architecture/static-analysis-design.md)、[Phase 05 任务书](docs/development/Phase-05.md)和[验收总结](docs/acceptance/Phase-05-summary.md)。

## 依赖与静态影响分析

在 `backend/` 安装依赖并运行 `.\.venv\Scripts\python.exe -m alembic upgrade head`。当前迁移版本为 `0004_dependency_analysis`。从带结构分析结果的 Git 比较，或从代码结构分析页面点击「开始依赖分析」。可在入口填写多个仓库相对源码根目录及已知第三方模块，使用英文逗号分隔。

关系图默认展示历史目标版本的模块。可切换基准版本，按节点、关系、路径与解析状态筛选，查看源码证据、直接使用方、静态影响范围、最短路径和循环关系。缺少 Phase 05 缓存的文件只显示模块，覆盖范围与警告随结果保存。

| Windows 环境变量 | 默认值 |
| --- | --- |
| `AGENTGUARD_GRAPH_MAX_NODES` | 10000 |
| `AGENTGUARD_GRAPH_MAX_EDGES` | 50000 |
| `AGENTGUARD_GRAPH_MAX_DEPTH` | 20 |
| `AGENTGUARD_GRAPH_MAX_PATHS` | 20 |
| `AGENTGUARD_GRAPH_MAX_RESPONSE_NODES` | 1000 |
| `AGENTGUARD_GRAPH_MAX_CONCURRENT` | 2 |

默认 API 前缀为 `/api/v1`。通过 `POST /structure-analyses/{id}/dependency-analyses` 创建分析。用 `/dependency-analyses/{id}` 下的 `/graph`、`/nodes`、`/edges`、`/cycles`、`/paths`、`/change-impact` 和 `/impacts` 查询。Swagger 提供请求参数与模型。

真实浏览器测试使用独立数据库和临时仓库。在 `backend/` 用虚拟环境运行 `python -m tests.dependency_fixture <临时仓库的绝对路径>`，将 JSON 输出赋给测试进程的 `AGENTGUARD_DEPENDENCY_FIXTURE`。启动服务后，在 `frontend/` 运行 `node tests/dependency-browser.mjs create`，用同一测试库重启后端，再运行 `node tests/dependency-browser.mjs after-restart`。

参见[依赖分析设计](docs/architecture/dependency-analysis-design.md)、[Phase 06 任务书](docs/development/Phase-06.md)和[验收总结](docs/acceptance/Phase-06-summary.md)。

## 项目知识库

在 `backend/` 安装依赖并迁移到 `0005_project_knowledge`。从「项目知识库」关联已登记的项目，选定 Git 提交后运行索引。检索支持 Top-K、最低相似度和来源筛选，可查看相应提交中的代码或文档片段。已保存的 AST 和依赖分析也可作为知识来源。

| Windows 环境变量 | 默认值或用途 |
| --- | --- |
| `AGENTGUARD_CHROMA_DIR` | `data/chroma` |
| `AGENTGUARD_EMBEDDING_PROVIDER` | `local`。可选 `onnx`、`openai` |
| `AGENTGUARD_EMBEDDING_MODEL` | 本地默认按 Provider 选取，外部需配置 |
| `AGENTGUARD_EMBEDDING_MODEL_VERSION` | 本地默认按 Provider 选取，外部需配置 |
| `AGENTGUARD_EMBEDDING_DIMENSION` | 384 |
| `AGENTGUARD_EMBEDDING_BASE_URL`、`AGENTGUARD_EMBEDDING_API_KEY` | 仅外部 Embedding 服务使用 |
| `AGENTGUARD_EMBEDDING_TIMEOUT`、`AGENTGUARD_EMBEDDING_MAX_RETRIES` | 60 秒、3 次 |
| `AGENTGUARD_KB_MAX_FILE_BYTES`、`AGENTGUARD_KB_MAX_FILES` | 1048576、2000 |
| `AGENTGUARD_KB_CHUNK_SIZE`、`AGENTGUARD_KB_CHUNK_OVERLAP` | 1200、150 个字符 |
| `AGENTGUARD_KB_MAX_CHUNKS`、`AGENTGUARD_KB_EMBEDDING_BATCH_SIZE` | 50000、32 |
| `AGENTGUARD_KB_TOP_K`、`AGENTGUARD_KB_MAX_TOP_K` | 5、20 |
| `AGENTGUARD_KB_MAX_CONTEXT_CHARS` | 20000 |
| `AGENTGUARD_KB_TIMEOUT_SECONDS`、`AGENTGUARD_KB_MAX_CONCURRENT` | 300 秒、2 |

`local` 提供离线特征哈希。将 Provider 设为 `onnx` 可在本机使用 `all-MiniLM-L6-v2`。其首次下载的是模型权重，向量计算在本地进行。OpenAI 兼容服务使用独立配置，索引或检索前需要对本次发送单独授权。模型配置变化时，新建对应知识库。

`POST /api/v1/knowledge-bases` 创建知识库。其下的 `/{id}/index` 和 `/{id}/rebuild` 启动任务，`/{id}/search` 返回检索证据及有界上下文。Swagger 提供任务、文档与证据的完整接口。

真实浏览器验收使用独立 SQLite、Chroma 目录和临时 Git 仓库。用虚拟环境运行 `python -m tests.knowledge_fixture <临时仓库绝对路径>`，将 JSON 输出设置为测试进程的 `AGENTGUARD_KNOWLEDGE_FIXTURE`。在 `frontend/` 运行 `node tests/knowledge-browser.mjs create`，用同一数据库和向量目录重启后端后运行 `node tests/knowledge-browser.mjs after-restart`。

参见[项目知识库设计](docs/architecture/rag-knowledge-base-design.md)、[Phase 07 任务书](docs/development/Phase-07.md)和[验收总结](docs/acceptance/Phase-07-summary.md)。

## 大模型工作台

后端读取 Windows 环境中已有的 `DEEPSEEK_API_KEY`、`OPENAI_API_KEY` 及相应的 `DEEPSEEK_BASE_URL`、`OPENAI_BASE_URL`。用 `DEEPSEEK_MODEL`、`OPENAI_MODEL` 或项目专用的 `AGENTGUARD_LLM_MODEL` 指定对话模型。以下示例仅为当前 PowerShell 进程和子进程设置已通过联调的 DeepSeek 模型。

```powershell
$env:DEEPSEEK_MODEL = 'deepseek-flash'
Set-Location backend
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m app
```

启动前端并访问 `/llm`。模型状态区支持连接探测。试验台支持多轮对话、结构化输出、实时流和只读工具。需要项目证据时，选定项目和历史范围，再授权对话模型接收证据。模板管理支持版本预览，调用历史显示真实用量和状态。Embedding 沿用 Phase 07 的独立配置。

API 汇总在 Swagger 的 Language model 标签下，默认前缀为 `/api/v1/llm`。模型缺少配置时，项目、Git、结构、依赖和本地知识库接口可照常使用。

参见[大模型架构](docs/architecture/llm-infrastructure-design.md)、[Phase 08 任务书](docs/development/Phase-08.md)和[验收总结](docs/acceptance/Phase-08-summary.md)。
