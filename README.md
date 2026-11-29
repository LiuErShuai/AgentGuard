# AgentGuard

AgentGuard 是面向软件开发人员的本地代码变更风险分析与测试辅助系统。当前处于 Phase 01（后端工程初始化），已实现配置、SQLite 连接、日志、统一异常响应、基础 API 和自动化测试。

当前后端使用 Python 3.11+、FastAPI、Uvicorn、Pydantic 2、pydantic-settings、SQLAlchemy 2 和 SQLite。测试使用 pytest、httpx 和 Ruff。后续计划按阶段交付 Vue 3 前端、项目管理、Git 与 AST 分析、依赖分析、RAG、LangGraph 工作流、测试执行和分析报告。

| 目录 | 用途 |
| --- | --- |
| `backend/app/` | 后端应用、API、配置、数据库与响应模型 |
| `backend/tests/` | 使用临时 SQLite 和临时日志目录的测试 |
| `frontend/` | 项目原有的前端模板 |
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
```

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

## 测试与代码检查

在 `backend/` 中执行以下命令。

```powershell
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
```

参见 [Phase 01 任务书](docs/development/Phase-01.md) 与 [Phase 01 开发总结](docs/acceptance/Phase-01-summary.md)。
