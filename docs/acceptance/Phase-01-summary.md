# AgentGuard Phase 01 开发总结

验收日期为 2026-11-29。目标是在 Windows 本地交付可启动、可测试的 FastAPI 后端基础工程。以下验收结果基于本期实际执行。

## 完成情况与关键实现

- **配置**。pydantic-settings 集中读取环境变量。端口、日志等级、API 前缀和 SQLite 文件 URL 均经过校验，CORS 支持 JSON 数组。默认数据库与日志路径以项目根目录为基准。
- **应用与 API**。应用工厂支持配置注入，ASGI 入口为 `app.main:app`。路由与响应模型独立，提供根接口、服务健康检查、数据库健康检查、Swagger、ReDoc 和 OpenAPI。
- **数据库**。每个应用生命周期使用一个 SQLAlchemy Engine 和 Session 工厂。SQLite 连接启用外键约束，启动时创建目录并连接数据库，健康检查实际执行 `SELECT 1`。Session 在异常时回滚，应用关闭时释放 Engine。数据库连接失败时，HTTP 服务仍可报告自身状态，数据库健康检查返回 503。
- **日志与异常**。应用日志同时写入控制台和 UTF-8 轮转文件，单文件上限 5 MiB，保留三份历史日志。异常响应使用统一的 `code` 和 `message`，内部详情写入后端日志。生命周期结束时关闭日志处理器。
- **测试隔离**。pytest 为应用注入独立配置，数据库和日志位于 `tmp_path`。TestClient 上下文触发启动和资源释放。503 测试使用真实的 SQLite 文件打开失败。
- **工程交付**。复用现有虚拟环境并安装缺失依赖。初始化 Git，验实运行数据忽略规则，提供 Windows 启动脚本和 README。

## 文件变更

| 新增文件 | 用途 |
| --- | --- |
| `AGENTS.md`、`docs/development/Phase-01.md` | 保存用户提供的全局规范和本期任务书 |
| `README.md`、`.gitignore` | 使用说明、运行数据与本地环境忽略规则 |
| `backend/requirements.txt`、`backend/pyproject.toml` | 依赖约束、Python 版本与质量工具设置 |
| `backend/app/main.py`、`backend/app/application.py`、`backend/app/__main__.py` | ASGI 入口、应用工厂与 Uvicorn 启动入口 |
| `backend/app/api/{router,health}.py`、`backend/app/schemas/health.py` | 路由、健康检查和响应模型 |
| `backend/app/core/{config,database,logging,exceptions}.py` | 配置、SQLite、日志与异常处理 |
| `backend/app/`、`api/`、`core/`、`models/`、`schemas/`、`services/` 内的 `__init__.py` | Python 包入口 |
| `backend/tests/{__init__,conftest,test_config,test_database,test_health,test_exceptions}.py` | 测试包、隔离配置和回归测试 |
| `scripts/start_backend.bat` | Windows 启动脚本 |
| `data/` 下六个子目录与 `docs/architecture/` 中的 `.gitkeep` | 保留目录结构 |
| `docs/acceptance/Phase-01-summary.md` | 本期验收记录 |

保留了已有的 `backend/main.py`、`backend/test_main.http` 和 `frontend/` 模板。启动脚本和 PyCharm 运行说明均指向本期的 `app` 包。

## 工程结构

```text
AgentGuard/
├── .git/
├── .gitignore
├── AGENTS.md
├── README.md
├── backend/
│   ├── .venv/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── __main__.py
│   │   ├── application.py
│   │   ├── main.py
│   │   ├── api/         # __init__, router, health
│   │   ├── core/        # __init__, config, database, logging, exceptions
│   │   ├── models/      # __init__
│   │   ├── schemas/     # __init__, health
│   │   └── services/    # __init__
│   ├── tests/           # __init__, conftest, test_config, test_database,
│   │                   # test_exceptions, test_health
│   ├── main.py          # 原有模板
│   ├── test_main.http   # 原有模板
│   ├── pyproject.toml
│   └── requirements.txt
├── frontend/            # 原有 Vite 模板
├── data/
│   ├── chroma/
│   ├── database/        # 验收运行生成 agentguard.db
│   ├── documents/
│   ├── logs/            # 验收运行生成 agentguard.log
│   ├── reports/
│   └── temp/
├── docs/
│   ├── acceptance/Phase-01-summary.md
│   ├── architecture/.gitkeep
│   └── development/Phase-01.md
└── scripts/start_backend.bat
```

## 环境与依赖

Windows，Python 3.11.0，系统 pip 22.3，虚拟环境 pip 23.2.1，SQLite 3.38.4，Git 2.47.1.windows.1，Node.js v24.8.0，npm 11.14.0。

| 直接依赖 | 验证版本 |
| --- | --- |
| FastAPI | 0.165.0 |
| Uvicorn | 0.55.0 |
| Pydantic | 2.14.4 |
| pydantic-settings | 2.16.3 |
| SQLAlchemy | 2.1.9 |
| pytest | 9.2.0 |
| httpx | 0.29.0 |
| Ruff | 0.17.6 |

本次安装的直接依赖为 pydantic-settings、SQLAlchemy、pytest、httpx 和 Ruff，其余直接依赖复用已有安装。本次安装的传递依赖为 certifi 2026.11.20、colorama 0.4.6、httpcore 1.0.9、iniconfig 2.3.1、packaging 26.4、pluggy 1.7.0 和 Pygments 2.21.0。现有虚拟环境中的 python-dotenv 1.2.4 是传递依赖。

## 实际执行与结果

- 检查版本使用 `python --version`、`python -m pip --version`、`git --version`、`node --version`、`npm --version` 和虚拟环境 Python。
- 在 `backend/` 中执行 `.\.venv\Scripts\python.exe -m pip --disable-pip-version-check install -r requirements.txt`、`-m pip check` 和 `-m pip freeze`。安装完成，依赖检查无冲突。
- 使用虚拟环境 Python 执行 `-m pytest -v`。共 30 项，30 通过，0 失败，0 跳过。执行 `-m ruff check .` 和 `-m ruff format --check .`，两项通过。开发过程中执行过 `-m ruff format app tests`。
- 在项目根目录执行 `git init`、`git rev-parse --show-toplevel`、`git status --short` 和 `git check-ignore`。
- 从 `D:\Agent` 执行 `& 'D:\Agent\AgentGuard\scripts\start_backend.bat'`，为临时验证进程设置 `DEBUG=false`。服务实际监听 `127.0.0.1:8000`。
- 通过 `Invoke-RestMethod` 验证 `/`、`/api/v1/health` 和 `/api/v1/health/database`。三个端点均返回 200，根接口返回 AgentGuard 1.0.0，数据库端点返回 `connected: true`。通过 `Invoke-WebRequest` 验证 `/docs`、`/redoc`、`/openapi.json` 均返回 200。
- 检查默认数据库文件和日志文件。SQLite 文件为空库，本期连接检查未写入业务表。通过 Ctrl+C 结束验证服务，Uvicorn 输出正常关闭，文件日志记录 Engine 已释放，并确认临时服务进程已退出。

## 验收结果

同日复验重新执行了依赖安装检查、`pip check`、pytest 和两项 Ruff 检查，结果一致。再次从项目目录之外启动脚本并请求六个端点，均返回 HTTP 200。服务于 16:48:55 正常关闭，日志记录 Engine 已释放。

| 编号 | 状态 | 实际依据 |
| --- | --- | --- |
| AC-01 | PASS | 系统和虚拟环境 Python 均为 3.11.0 |
| AC-02 | PASS | 现有 `backend/.venv` 可用，复用于安装、测试和运行 |
| AC-03 | PASS | 需求安装成功，`pip check` 无冲突 |
| AC-04 | PASS | 应用入口、路由、模型、基础设施和测试独立 |
| AC-05 | PASS | 自动化测试验证环境变量覆盖、JSON 数组与配置校验 |
| AC-06 | PASS | 项目根目录和 backend 检查无 dotenv 文件，测试确认配置源未读取文件 |
| AC-07 | PASS | 真实运行生成默认 SQLite 文件，连接检查通过 |
| AC-08 | PASS | 测试覆盖外键、Session 关闭、事务回滚和 Engine 释放 |
| AC-09 | PASS | 实际观察到控制台及 UTF-8 日志文件的启停日志 |
| AC-10 | PASS | 自动化测试覆盖 401、404、409、422、500、503 及响应结构 |
| AC-11 | PASS | Uvicorn 在 Windows 本地启动并响应请求 |
| AC-12 | PASS | 实际请求验证应用名称、版本和运行状态 |
| AC-13 | PASS | 实际服务健康接口返回 HTTP 200 |
| AC-14 | PASS | 实际数据库健康接口返回 HTTP 200，测试验证执行 `SELECT 1` |
| AC-15 | PASS | 真实 SQLite 打开失败时，集成测试验证 HTTP 503 和统一错误体 |
| AC-16 | PASS | 实际访问 Swagger、ReDoc 和 OpenAPI 返回 HTTP 200 |
| AC-17 | PASS | pytest 30 通过、0 失败、0 跳过 |
| AC-18 | PASS | Ruff 规则检查与格式检查均通过 |
| AC-19 | PASS | Git 根目录为 AgentGuard，已验证忽略规则 |
| AC-20 | PASS | 通过 Windows 脚本从项目目录之外启动并完成 HTTP 验证 |
| AC-21 | PASS | README 覆盖安装、配置、启动、PyCharm、接口、测试与阶段范围 |
| AC-22 | PASS | 已生成本开发总结 |
| AC-23 | PASS | 交付范围为 Phase 01 基础设施，保留已有前端模板 |

## 已知问题与下一阶段

- 验收环境继承了无法解析为布尔值的 `DEBUG`。首次导入 ASGI 入口触发配置校验失败，测试已改用独立应用工厂，实际启动验证使用进程级 `DEBUG=false`。README 记录了同样的启动方法。
- 当前 FastAPI 所用 Starlette 对 TestClient 的 httpx 适配发出一条弃用提示。保留任务要求的 httpx，测试执行通过。
- Phase 01 无未完成验收项。下一阶段为 Phase 02 前端工程初始化，等待用户确认和阶段任务书。
