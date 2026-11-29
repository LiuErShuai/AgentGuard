# AgentGuard V1.0

# Phase 01 — 后端工程初始化开发任务书

## 1. 任务基本信息

| 项目 | 内容 |
|---|---|
| 项目名称 | AgentGuard |
| 开发阶段 | Phase 01 |
| 任务名称 | 后端工程初始化 |
| 前置阶段 | 无 |
| 运行环境 | Windows |
| 开发语言 | Python 3.11+ |
| 开发工具 | PyCharm、VS Code、Codex |
| 开发目标 | 建立可运行、可测试、可扩展的后端基础工程 |

## 2. 当前项目状态

用户已经创建项目根目录及两个子项目目录。

```text
AgentGuard/
├── backend/
└── frontend/
```

Python、Node.js、Git 已安装，具体版本需要执行命令确认。

如果前端目录实际命名为 fronted，应记录该情况，不得未经确认移动已有文件。

直接在当前项目根目录中开展开发。

不要重复创建 AgentGuard 根目录。

不要在 backend 内部再次创建 backend 目录。

本阶段不初始化 Vue 前端。

## 3. 本期开发目标

建立 AgentGuard 后端基础工程，实现：

- Python 虚拟环境管理。
- 后端依赖管理。
- FastAPI 应用初始化。
- 系统环境变量配置管理。
- SQLAlchemy 数据库基础设施。
- SQLite 数据库连接。
- 日志基础设施。
- 统一异常处理。
- 基础 API 接口。
- Swagger / OpenAPI 文档。
- pytest 自动化测试。
- Ruff 代码质量检查。
- Git 工程初始化。
- Windows 后端启动脚本。
- 后端开发说明文档。

本期完成后，AgentGuard 应具备稳定的后端基础设施，为后续业务模块提供开发基础。

## 4. 本期开发范围

### 4.1 必须实现

- 后端工程骨架。
- 配置模块。
- 数据库模块。
- 日志模块。
- 异常处理模块。
- 健康检查 API。
- 自动化测试。
- 工程配置。
- 启动脚本。
- 开发总结。

### 4.2 不在本期实现

- Vue 前端初始化。
- Project 正式业务模型。
- 项目管理 CRUD。
- Git 仓库分析。
- Commit 分析。
- Git Diff。
- AST。
- NetworkX。
- DeepSeek 模型接入。
- LangChain。
- LangGraph。
- ChromaDB。
- RAG。
- 风险评估。
- 自动化业务测试执行。
- SSE 任务进度推送。

不得提前实现后续阶段的业务功能。

## 5. 本期技术栈

| 技术 | 用途 |
|---|---|
| Python 3.11+ | 后端开发 |
| FastAPI | HTTP API |
| Uvicorn | ASGI 服务 |
| Pydantic 2.x | 数据校验 |
| pydantic-settings | 系统环境变量读取 |
| SQLAlchemy 2.x | ORM 基础设施 |
| SQLite | 本地数据库 |
| logging | 日志管理 |
| pytest | 自动化测试 |
| httpx | API 测试支持 |
| Ruff | 代码质量检查 |

本期不安装 AI 和 RAG 相关依赖。

## 6. 目标工程目录

```text
AgentGuard/
├── backend/
│   ├── .venv/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── router.py
│   │   │   └── health.py
│   │   ├── core/
│   │   │   ├── __init__.py
│   │   │   ├── config.py
│   │   │   ├── database.py
│   │   │   ├── logging.py
│   │   │   └── exceptions.py
│   │   ├── models/
│   │   │   └── __init__.py
│   │   ├── schemas/
│   │   │   ├── __init__.py
│   │   │   └── health.py
│   │   └── services/
│   │       └── __init__.py
│   ├── tests/
│   │   ├── __init__.py
│   │   ├── conftest.py
│   │   ├── test_config.py
│   │   ├── test_database.py
│   │   ├── test_health.py
│   │   └── test_exceptions.py
│   ├── requirements.txt
│   └── pyproject.toml
├── frontend/
├── data/
│   ├── database/
│   ├── logs/
│   ├── chroma/
│   ├── documents/
│   ├── reports/
│   └── temp/
├── docs/
│   ├── development/
│   │   └── Phase-01.md
│   ├── architecture/
│   └── acceptance/
│       └── Phase-01-summary.md
├── scripts/
│   └── start_backend.bat
├── AGENTS.md
├── .gitignore
└── README.md
```

允许根据实际实现合理调整文件划分，但不得改变核心架构。

## 7. 任务 01.01：检查开发环境

执行：

```powershell
python --version
python -m pip --version
git --version
node --version
npm --version
```

要求：

- Python 版本不低于 3.11。
- pip 可以正常使用。
- Git 可以正常使用。
- 记录实际环境版本。
- 不擅自升级或重新安装用户已有的系统软件。

如果环境不满足要求，明确报告阻塞原因。

## 8. 任务 01.02：初始化 Python 虚拟环境

在 backend 目录创建 .venv。

```powershell
cd backend
python -m venv .venv
```

后续优先直接使用虚拟环境中的 Python：

```powershell
.\.venv\Scripts\python.exe
```

避免依赖 PowerShell 激活脚本和执行策略。

创建 requirements.txt。

基础依赖版本约束：

```text
fastapi>=0.115,<1
uvicorn[standard]>=0.30,<1
pydantic>=2.7,<3
pydantic-settings>=2.2,<3
sqlalchemy>=2.0,<3
pytest>=8,<10
httpx>=0.27,<1
ruff>=0.6,<1
```

上述版本范围为初始约束，Codex 应根据实际 Python 版本和依赖兼容性进行验证。

安装：

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

执行：

```powershell
.\.venv\Scripts\python.exe -m pip check
```

记录实际安装版本。

不需要直接安装 python-dotenv，不得使用 dotenv 配置加载机制。

如果其他依赖间接安装 python-dotenv，不视为违反配置管理规范。

## 9. 任务 01.03：配置管理模块

文件：

`backend/app/core/config.py`

使用 pydantic-settings 实现 Settings 类。

配置项：

| 环境变量 | 数据类型 | 默认值 |
|---|---|---|
| APP_NAME | str | AgentGuard |
| APP_VERSION | str | 1.0.0 |
| DEBUG | bool | false |
| API_PREFIX | str | /api/v1 |
| HOST | str | 127.0.0.1 |
| PORT | int | 8000 |
| LOG_LEVEL | str | INFO |
| DATABASE_URL | str | 项目本地 SQLite |
| CORS_ORIGINS | list[str] | 本地前端地址 |

默认数据库位置：

`data/database/agentguard.db`

默认日志目录：

`data/logs/`

默认允许的前端地址：

- http://127.0.0.1:5173
- http://localhost:5173

实现要求：

1. 使用 pathlib 定位项目根目录。
2. 不依赖程序启动时的工作目录。
3. 系统环境变量优先于代码默认值。
4. 不加载任何 dotenv 文件。
5. 校验端口范围。
6. 校验日志等级。
7. 校验 API 前缀。
8. 对 SQLite 数据库连接配置进行必要校验。
9. CORS_ORIGINS 支持 JSON 数组格式。
10. 提供统一配置获取入口。
11. 允许测试注入独立配置。
12. 不在导入配置模块时执行不必要的文件系统操作。

禁止创建 .env 和 .env.example。

本阶段不读取 DeepSeek API Key。

## 10. 任务 01.04：数据库基础设施

文件：

`backend/app/core/database.py`

使用 SQLAlchemy 2.x 实现。

需要提供：

- DeclarativeBase。
- Engine 创建机制。
- SessionLocal 或统一 Session 工厂。
- get_db 数据库依赖。
- init_database 初始化方法。
- check_database 健康检查方法。
- close_database 资源释放方法。

实现要求：

1. 默认使用 SQLite 文件数据库。
2. 自动创建数据库父目录。
3. 正确设置 SQLite 连接参数。
4. 启用 SQLite 外键约束。
5. 正确关闭数据库 Session。
6. 异常情况下正确处理事务。
7. 应用关闭时释放 Engine。
8. 健康检查真实执行 SELECT 1。
9. 避免重复创建 Engine。
10. 支持独立测试数据库。
11. 测试不得访问正式运行数据库。

本期不定义 Project、Commit、AnalysisTask 等业务表。

数据库初始化阶段应实际建立 SQLite 文件并验证连接。

正式业务模型在 Phase 03 统一设计。

## 11. 任务 01.05：日志管理模块

文件：

`backend/app/core/logging.py`

使用 Python 标准 logging。

要求：

- 支持控制台日志。
- 支持文件日志。
- 支持 LOG_LEVEL 配置。
- 自动创建日志目录。
- 使用 UTF-8 编码。
- 使用 RotatingFileHandler。
- 避免重复添加 Handler。
- 不输出敏感环境变量。
- 测试使用临时日志目录。

默认日志文件：

`data/logs/agentguard.log`

建议默认日志格式：

```text
时间 | 日志等级 | 模块名称 | 日志内容
```

建议单个日志文件最大 5 MB，保留 3 个历史文件。

## 12. 任务 01.06：统一异常处理

文件：

`backend/app/core/exceptions.py`

建立基础异常处理机制。

支持：

- 业务异常。
- HTTPException。
- 请求参数校验异常。
- 数据库连接异常。
- 未知系统异常。

统一错误响应示例：

```json
{
  "code": "DATABASE_UNAVAILABLE",
  "message": "数据库暂时不可用"
}
```

要求：

- 使用正确的 HTTP 状态码。
- 参数错误返回 422。
- 未知接口返回 404。
- 数据库健康检查失败返回 503。
- 未知系统错误返回 500。
- 内部异常详情仅记录到后端日志。
- 不向客户端暴露异常堆栈和数据库连接敏感信息。

不需要建立复杂的异常继承体系。

## 13. 任务 01.07：FastAPI 应用初始化

文件：

`backend/app/main.py`

要求：

1. 创建 FastAPI 应用。
2. 设置应用名称、版本和描述。
3. 提供 create_app 应用工厂，便于测试隔离。
4. 使用 lifespan 管理生命周期。
5. 初始化日志和数据库。
6. 注册异常处理器。
7. 配置 CORS。
8. 注册 API Router。
9. 关闭时释放数据库资源。
10. 保持 Swagger / OpenAPI 可用。

默认启动地址：

`http://127.0.0.1:8000`

默认只监听本地回环地址，不对局域网或公网开放。

API 路由文件：

`backend/app/api/router.py`

健康检查文件：

`backend/app/api/health.py`

使用 APIRouter 管理接口。

不要将全部接口集中堆积在 main.py。

## 14. 任务 01.08：基础 API 开发

### 14.1 根接口

请求：

`GET /`

成功状态码：200

响应：

```json
{
  "application": "AgentGuard",
  "version": "1.0.0",
  "status": "running"
}
```

应用名称和版本必须来自实际 Settings。

### 14.2 服务健康检查

请求：

`GET /api/v1/health`

成功状态码：200

响应：

```json
{
  "status": "healthy",
  "service": "AgentGuard Backend"
}
```

该接口用于判断后端服务是否正常响应，不代表数据库一定可用。

### 14.3 数据库健康检查

请求：

`GET /api/v1/health/database`

成功状态码：200

响应：

```json
{
  "status": "healthy",
  "database": "SQLite",
  "connected": true
}
```

数据库不可用时返回 HTTP 503：

```json
{
  "code": "DATABASE_UNAVAILABLE",
  "message": "数据库暂时不可用"
}
```

必须执行真实数据库连接检查。

禁止直接返回固定成功数据。

### 14.4 接口文档

提供：

- /docs
- /redoc
- /openapi.json

API 响应模型统一定义在：

`backend/app/schemas/health.py`

使用 Pydantic 定义响应结构。

## 15. 任务 01.09：工程质量配置

创建：

`backend/pyproject.toml`

配置要求：

- Python 版本不低于 3.11。
- pytest 测试目录为 tests。
- Ruff target-version 为 py311。
- Ruff line-length 为 88。
- 启用基础语法错误检查。
- 启用未使用变量和导入检查。
- 启用 Import 排序检查。
- 启用必要的代码质量规则。

建议 Ruff 规则：

```toml
[tool.ruff]
target-version = "py311"
line-length = 88

[tool.ruff.lint]
select = ["E", "F", "I", "B", "UP"]

[tool.pytest.ini_options]
testpaths = ["tests"]
python_files = ["test_*.py"]
addopts = "-v"
```

不得通过大量禁用检查规则来掩盖代码质量问题。

## 16. 任务 01.10：自动化测试

### 16.1 配置测试

文件：

`tests/test_config.py`

至少验证：

- 默认配置读取。
- 系统环境变量覆盖默认值。
- 非法端口校验。
- CORS 配置解析。
- 不依赖当前工作目录。
- 不加载 dotenv 文件。

### 16.2 数据库测试

文件：

`tests/test_database.py`

至少验证：

- 临时数据库文件创建。
- 数据库连接成功。
- SELECT 1 执行成功。
- Session 生命周期。
- 数据库异常处理。
- Engine 资源释放。

### 16.3 API 测试

文件：

`tests/test_health.py`

至少验证：

- 根接口。
- 服务健康检查。
- 数据库健康检查。
- 数据库不可用时返回 503。
- Swagger 接口可访问。
- OpenAPI 文档可访问。
- 不存在的接口返回 404。

### 16.4 异常测试

文件：

`tests/test_exceptions.py`

验证异常响应结构及状态码。

确认未知异常不会向客户端暴露内部堆栈。

### 16.5 测试隔离

文件：

`tests/conftest.py`

要求：

- 使用 pytest fixture。
- 使用 tmp_path 创建临时 SQLite 数据库。
- 使用独立临时日志目录。
- 使用独立应用配置。
- 使用 TestClient 上下文管理器。
- 不修改用户永久系统环境变量。
- 不访问正式数据库。
- 测试完成后释放数据库资源。

执行：

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

执行代码检查：

```powershell
.\.venv\Scripts\python.exe -m ruff check .
```

执行格式检查：

```powershell
.\.venv\Scripts\python.exe -m ruff format --check .
```

修复本阶段产生的问题，直到检查通过或明确报告无法解决的阻塞原因。

## 17. 任务 01.11：Git 初始化

检查当前项目是否已经处于 Git 仓库中。

如果不存在 Git 仓库，则在 AgentGuard 根目录执行：

```powershell
git init
```

创建根目录 .gitignore。

至少包含：

```gitignore
# Python
.venv/
venv/
__pycache__/
*.py[cod]

# IDE
.idea/
.vscode/

# Testing
.pytest_cache/
.ruff_cache/
.coverage
htmlcov/

# Frontend
node_modules/
dist/

# Sensitive files
.env
.env.*
*.pem
*.key

# Database
*.db
*.sqlite
*.sqlite3

# Runtime data
data/database/*
data/logs/*
data/chroma/*
data/documents/*
data/reports/*
data/temp/*

# Directory placeholders
!data/database/.gitkeep
!data/logs/.gitkeep
!data/chroma/.gitkeep
!data/documents/.gitkeep
!data/reports/.gitkeep
!data/temp/.gitkeep

# Logs
*.log
```

保留 .env 忽略规则仅作为防御性保护，不代表项目使用该类文件。

不得自动提交或推送代码。

## 18. 任务 01.12：Windows 启动脚本

创建：

`scripts/start_backend.bat`

要求：

1. 自动定位项目根目录。
2. 进入 backend 目录。
3. 检查虚拟环境是否存在。
4. 使用虚拟环境 Python 启动服务。
5. 不依赖当前命令行所在目录。
6. 正确处理包含空格的路径。
7. 输出明确的启动失败信息。
8. 不修改 Windows 系统环境变量。
9. 启动参数应与 Settings 中 HOST、PORT 配置一致。
10. 默认只监听 127.0.0.1。

默认等效启动命令：

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

开发模式可以支持 reload。

如果端口已被占用，不得擅自终止其他程序。

## 19. 任务 01.13：README 文档

创建或更新根目录 README.md。

至少包含：

- 项目简介。
- 项目技术栈。
- 当前开发阶段。
- 工程目录说明。
- Python 版本要求。
- 虚拟环境创建方法。
- 后端依赖安装方法。
- Windows 系统环境变量配置说明。
- 后端启动方法。
- PyCharm 启动方法。
- API 文档地址。
- pytest 使用方法。
- Ruff 使用方法。
- 当前已实现功能。
- 后续计划功能。

不得将尚未开发的业务功能描述为已经实现。

## 20. 任务 01.14：实际运行验证

启动 FastAPI 服务。

通过 PowerShell 实际访问：

```powershell
Invoke-RestMethod http://127.0.0.1:8000/
```

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/v1/health
```

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/v1/health/database
```

验证 Swagger：

```powershell
Invoke-WebRequest http://127.0.0.1:8000/docs
```

如果用户设置了不同的 HOST、PORT 或 API_PREFIX，则使用实际配置进行验证。

检查：

- 服务是否成功启动。
- API 是否正常响应。
- SQLite 文件是否创建。
- 数据库是否正常连接。
- 日志文件是否正常生成。
- Swagger 是否正常访问。
- 服务关闭时资源是否正确释放。

验证完成后，关闭本次临时启动的验证服务。

## 21. 本期验收标准

| 编号 | 验收项目 | 验收要求 |
|---|---|---|
| AC-01 | Python 环境 | 版本满足要求 |
| AC-02 | 虚拟环境 | 创建成功 |
| AC-03 | 后端依赖 | 安装成功且 pip check 通过 |
| AC-04 | 工程结构 | 符合模块化设计 |
| AC-05 | 配置管理 | 正确读取系统环境变量 |
| AC-06 | dotenv 限制 | 未创建或加载 dotenv 文件 |
| AC-07 | SQLite | 文件创建且连接成功 |
| AC-08 | SQLAlchemy | Engine 和 Session 管理正常 |
| AC-09 | 日志 | 控制台和文件日志正常 |
| AC-10 | 异常处理 | 返回正确状态码 |
| AC-11 | FastAPI | 实际启动成功 |
| AC-12 | 根接口 | 返回正确数据 |
| AC-13 | 服务健康检查 | 返回 HTTP 200 |
| AC-14 | 数据库健康检查 | 真实连接检查成功 |
| AC-15 | 数据库异常 | 正确返回 HTTP 503 |
| AC-16 | Swagger | 可以正常访问 |
| AC-17 | pytest | 所有已定义测试通过 |
| AC-18 | Ruff | 检查及格式验证通过 |
| AC-19 | Git | 仓库初始化正常 |
| AC-20 | 启动脚本 | Windows 下可正常启动 |
| AC-21 | README | 内容完整且真实 |
| AC-22 | 开发总结 | 已生成 |
| AC-23 | 阶段范围 | 未提前开发后续业务 |

验收结果必须根据实际执行情况填写。

状态统一使用：

- PASS：已验证通过。
- FAIL：验证失败。
- BLOCKED：因环境或权限阻塞。
- NOT RUN：尚未执行。

## 22. 本期禁止事项

- 禁止创建 .env。
- 禁止创建 .env.example。
- 禁止修改用户系统环境变量。
- 禁止读取无关敏感环境变量。
- 禁止硬编码 API Key。
- 禁止擅自修改 frontend。
- 禁止提前开发正式业务模型。
- 禁止安装不必要的 AI 依赖。
- 禁止伪造 API 或测试结果。
- 禁止删除用户已有文件。
- 禁止擅自提交或推送 Git。
- 禁止为了通过测试而绕过实际功能。

## 23. 本期最终交付

开发完成后创建：

`docs/acceptance/Phase-01-summary.md`

内容必须包括：

### 23.1 开发完成情况

说明实际完成的功能。

### 23.2 文件变更清单

列出新增和修改的文件及其用途。

### 23.3 最终工程结构

展示实际项目目录树。

### 23.4 环境与依赖

记录：

- Python 版本。
- Git 版本。
- Node.js 版本。
- npm 版本。
- 实际安装的 Python 依赖版本。

### 23.5 关键实现说明

说明：

- 配置读取机制。
- 数据库生命周期。
- FastAPI 应用结构。
- 日志机制。
- 异常处理机制。
- 测试隔离机制。

### 23.6 实际测试结果

记录：

- pytest 测试数量。
- 通过数量。
- 失败数量。
- 跳过数量。
- Ruff 检查结果。
- API 验证结果。
- 数据库验证结果。

### 23.7 验收结果

逐项填写 AC-01 至 AC-23 的实际状态和验证依据。

### 23.8 已知问题

记录所有未完成事项和阻塞原因。

### 23.9 下一阶段

下一阶段为：

Phase 02 — 前端工程初始化。

本期完成后停止开发，等待用户确认。

## 24. Codex 最终执行指令

请阅读项目根目录 AGENTS.md，并严格遵守全局开发规范。

按照本开发任务书完成 Phase 01。

请直接在当前 AgentGuard 工作目录中创建文件、编写代码、安装依赖、执行测试和验证服务。

不要只提供代码示例。

不要等待用户逐个确认普通文件创建和常规开发步骤，但涉及破坏性操作、敏感数据、权限变更时必须获得授权。

遇到问题时优先使用现有技术栈解决。

完成本期所有可执行任务后，生成开发总结，并停止进入下一阶段。

最终交付一个能够在 Windows 本地正常启动、具备数据库连接能力、基础 API、日志管理、异常处理和自动化测试的 AgentGuard 后端工程。

现在开始执行 Phase 01。
