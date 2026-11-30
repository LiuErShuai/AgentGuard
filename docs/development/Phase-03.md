# AgentGuard V1.0 — Phase 03 数据库设计与项目管理开发任务书

## 1. 任务基本信息

| 项目 | 内容 |
|---|---|
| 项目名称 | AgentGuard |
| 开发阶段 | Phase 03 |
| 任务名称 | 数据库设计与项目管理 |
| 前置阶段 | Phase 01、Phase 02 |
| 开发类型 | 前后端全栈开发 |
| 开发环境 | Windows |
| 开发目标 | 建立业务数据库基础，实现完整的本地 Git 项目管理模块 |

## 2. 开发前置要求

开发前必须阅读：

- AGENTS.md
- README.md
- docs/development/Phase-01.md
- docs/development/Phase-02.md
- docs/acceptance/Phase-01-summary.md
- docs/acceptance/Phase-02-summary.md

如果部分文档不存在，应记录实际情况，并检查对应代码。

检查当前前后端工程、数据库配置、API 接口、路由、异常处理机制和测试情况。

复用已有工程基础设施，不得重复实现已有模块。

本期只执行 Phase 03，不得提前进入 Phase 04。

所有外部配置继续使用 Windows 系统环境变量，不创建或使用任何 dotenv 配置文件。

## 3. 本期开发目标

- 建立业务数据库总体设计。
- 建立数据库模型管理机制。
- 建立数据库迁移机制。
- 实现 Project 项目模型。
- 实现项目数据访问层。
- 实现项目业务服务层。
- 实现本地 Git 仓库验证。
- 实现项目管理 CRUD。
- 实现项目搜索、分页和排序。
- 实现项目状态检测。
- 实现前端项目管理页面。
- 实现项目详情页面。
- 实现 Dashboard 项目统计。
- 实现前后端业务联调。
- 完成自动化测试和验收。

## 4. 本期开发范围

### 4.1 必须实现

- SQLite 业务数据库设计。
- SQLAlchemy ORM 模型。
- 数据库迁移。
- Git 仓库路径验证。
- 项目新增、查询、编辑、删除。
- 项目状态刷新。
- 项目列表分页和搜索。
- 前端项目管理页面。
- 项目详情展示。
- 真实项目统计。
- 自动化测试。

### 4.2 不在本期实现

- Git Commit 列表及历史分析。
- Git Diff 分析。
- AST 静态代码分析。
- NetworkX 依赖图。
- RAG 知识库。
- DeepSeek API。
- LangChain。
- LangGraph。
- 多 Agent 工作流。
- 风险评估。
- 测试计划生成。
- 自动化测试执行业务。
- SSE 实时任务进度。

本期仅进行项目注册和基础 Git 仓库信息读取。

## 5. 本期技术栈

| 技术 | 用途 |
|---|---|
| Python 3.11+ | 后端开发 |
| FastAPI | REST API |
| Pydantic 2.x | 请求及响应校验 |
| SQLAlchemy 2.x | ORM |
| SQLite | 业务数据存储 |
| Alembic | 数据库版本迁移 |
| GitPython | Git 仓库验证 |
| pathlib | 本地路径处理 |
| pytest | 后端测试 |
| Ruff | 后端代码质量检查 |
| Vue 3 | 前端页面 |
| Element Plus | UI 组件 |
| Pinia | 状态管理 |
| Axios | API 请求 |
| Vue Router | 页面路由 |

Alembic 是本期建议新增的数据库迁移辅助依赖。

不得引入 MySQL、PostgreSQL、Redis 等替代存储方案。

## 6. 本期目标工程结构

在已有工程基础上新增或完善以下文件：

```text
AgentGuard/
├── backend/
│   ├── alembic/
│   │   ├── versions/
│   │   ├── env.py
│   │   └── script.py.mako
│   ├── alembic.ini
│   ├── app/
│   │   ├── api/
│   │   │   └── projects.py
│   │   ├── core/
│   │   │   └── database.py
│   │   ├── models/
│   │   │   └── project.py
│   │   ├── schemas/
│   │   │   └── project.py
│   │   ├── repositories/
│   │   │   └── project_repository.py
│   │   ├── services/
│   │   │   └── project_service.py
│   │   └── git/
│   │       └── repository.py
│   └── tests/
│       ├── test_project_model.py
│       ├── test_project_repository.py
│       ├── test_project_service.py
│       ├── test_git_repository.py
│       └── test_project_api.py
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   │   └── projects.js
│   │   ├── stores/
│   │   │   └── projects.js
│   │   ├── components/
│   │   │   └── projects/
│   │   │       ├── ProjectForm.vue
│   │   │       └── ProjectStatusTag.vue
│   │   └── views/
│   │       └── projects/
│   │           ├── ProjectList.vue
│   │           └── ProjectDetail.vue
│   └── tests/
└── docs/
    ├── architecture/
    │   └── database-design.md
    ├── development/
    │   └── Phase-03.md
    └── acceptance/
        └── Phase-03-summary.md
```

以上为目标结构，不代表必须完全按照文件名称实现。

允许根据已有工程结构合理调整，但必须保持模块职责清晰。

## 7. 任务 03.01：安装新增依赖

在 backend 目录中执行：

```powershell
.\.venv\Scripts\python.exe -m pip install "GitPython>=3.1,<4" "alembic>=1.13,<2"
```

更新 requirements.txt。

执行：

```powershell
.\.venv\Scripts\python.exe -m pip check
```

记录实际安装版本。

如果已有相关依赖，应优先复用。

本期不安装 LangChain、LangGraph、ChromaDB 等后续依赖。

## 8. 任务 03.02：业务数据库总体设计

创建：

`docs/architecture/database-design.md`

规划以下业务数据表：

| 表名 | 用途 | 计划阶段 |
|---|---|---|
| projects | 项目信息 | Phase 03 |
| commits | Git 提交信息 | Phase 04 |
| change_files | 代码变更文件 | Phase 04 |
| code_symbols | 代码结构与符号 | Phase 05 |
| dependency_edges | 代码依赖关系 | Phase 06 |
| knowledge_documents | 知识库文档 | Phase 07 |
| agent_executions | Agent 执行记录 | Phase 09 |
| risk_findings | 风险评估结果 | Phase 10 |
| test_cases | 测试计划及用例 | Phase 11 |
| test_executions | 测试执行结果 | Phase 12 |
| analysis_tasks | 分析任务 | 按工作流需要引入，Phase 13 完善 |
| reports | 分析报告元数据 | Phase 14 |

上述为总体规划，后续阶段允许根据实际业务关系调整。

本期只创建 projects 正式业务表以及数据库迁移所需的版本表。

不得提前创建其他空业务表。

数据库设计文档应包含：

- 数据库总体职责。
- 数据表规划。
- 实体关系。
- 主键与外键策略。
- 时间字段规范。
- 数据删除策略。
- 数据库迁移策略。
- SQLite 与 ChromaDB 的职责划分。

后续各阶段需要同步更新该文档。

## 9. 任务 03.03：Project 数据模型

文件：

`backend/app/models/project.py`

使用 SQLAlchemy 2.x ORM。

数据表名称：

`projects`

字段设计：

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| id | Integer | 主键 | 项目唯一标识 |
| name | String(100) | 非空 | 项目名称 |
| description | Text | 可空 | 项目描述 |
| repository_path | Text | 非空 | 本地 Git 仓库绝对路径 |
| normalized_path | Text | 非空、唯一 | 规范化路径，用于去重 |
| language | String(50) | 非空 | 项目主要语言 |
| current_branch | String(255) | 可空 | 当前分支 |
| head_commit | String(64) | 可空 | 当前 HEAD 提交 |
| status | String(30) | 非空 | 仓库状态 |
| last_checked_at | DateTime | 可空 | 最近仓库检测时间 |
| created_at | DateTime | 非空 | 创建时间 |
| updated_at | DateTime | 非空 | 更新时间 |

项目名称允许重复。

同一个实际 Git 仓库不得重复注册。

normalized_path 为内部字段，不需要直接暴露给前端。

默认 language 为 Python，但允许用户修改。

当前阶段不实现复杂的语言自动识别。

时间统一按 UTC 存储，API 使用明确的 ISO 8601 时间格式，前端转换为本地时间展示。

### 项目状态

| 状态 | 含义 |
|---|---|
| active | 仓库可正常读取且存在提交 |
| empty | Git 仓库尚无提交 |
| missing | 本地仓库路径不存在 |
| invalid | 路径不是有效 Git 仓库 |
| unavailable | 仓库因权限或其他原因无法读取 |

Detached HEAD 不属于仓库异常。

Detached HEAD 状态下 current_branch 可以为空，head_commit 应保存实际提交 SHA。

## 10. 任务 03.04：数据库迁移

使用 Alembic 管理数据库结构版本。

要求：

1. 复用现有 SQLAlchemy DeclarativeBase。
2. 复用 app/core/config.py 中的数据库配置。
3. 不在 alembic.ini 中硬编码敏感连接信息。
4. 不创建 dotenv 文件。
5. 创建第一份 projects 表迁移脚本。
6. 正确建立唯一约束及必要索引。
7. 支持已有 Phase 01 SQLite 数据库。
8. 不通过删除原数据库完成迁移。
9. 不在应用启动时自动执行未经确认的破坏性迁移。
10. 测试数据库与正式数据库隔离。

参考命令：

```powershell
.\.venv\Scripts\python.exe -m alembic revision --autogenerate -m "create projects table"

.\.venv\Scripts\python.exe -m alembic upgrade head

.\.venv\Scripts\python.exe -m alembic current
```

生成迁移脚本后必须人工或程序化检查实际内容。

不得盲目执行可能删除已有表的自动生成迁移。

调整 Phase 01 数据库初始化逻辑，避免 create_all 与 Alembic 对正式数据库结构进行重复管理。

数据库尚未迁移时，应提供明确的诊断和迁移指引。

## 11. 任务 03.05：Git 仓库基础验证

文件：

`backend/app/git/repository.py`

使用 GitPython 和 pathlib 实现可复用的 Git 仓库访问工具。

至少提供以下能力：

- 检查 Git 是否可用。
- 验证本地路径是否存在。
- 验证路径是否为目录。
- 验证目录是否属于有效 Git 仓库。
- 获取实际仓库根目录。
- 获取规范化仓库路径。
- 获取当前分支。
- 获取 HEAD Commit SHA。
- 判断仓库是否存在提交。
- 判断是否为 Detached HEAD。
- 返回仓库基础状态。

建议提供：

```python
validate_repository(path)
get_repository_info(path)
normalize_repository_path(path)
```

具体函数签名根据现有工程实现确定。

### Windows 路径处理要求

- 支持中文路径。
- 支持包含空格的路径。
- 支持正斜杠和反斜杠。
- 处理路径末尾分隔符。
- 处理 Windows 路径大小写差异。
- 使用实际仓库根目录进行去重。
- 正确处理可解析的符号链接或目录联接。
- 不依赖当前程序工作目录解释相对路径。

如果用户输入 Git 仓库内部的子目录，可以定位实际仓库根目录，并将根目录明确返回给用户。

本期仅支持具有工作区的本地 Git 仓库。

Bare Repository 应明确提示暂不支持。

### Git 安全要求

所有 Git 操作必须为只读操作。

禁止：

- git checkout
- git reset
- git clean
- git pull
- git push
- git commit
- 自动修改 Git 配置
- 自动执行仓库中的脚本
- 自动安装被分析项目依赖

不得将用户输入拼接成 Shell 命令。

不得通过自动设置 safe.directory=* 绕过 Git 安全检查。

本期不执行 Git Diff 或完整 Commit 历史遍历。

## 12. 任务 03.06：Pydantic 数据模型

文件：

`backend/app/schemas/project.py`

至少定义：

- ProjectCreate
- ProjectUpdate
- ProjectResponse
- ProjectListResponse
- ProjectValidationRequest
- ProjectValidationResponse
- ProjectStatisticsResponse

### ProjectCreate

字段：

- name
- description
- repository_path
- language

校验要求：

- name 去除首尾空格后不能为空。
- name 最大长度为 100。
- description 最大长度建议为 2000。
- repository_path 必须为有效的本地绝对路径。
- language 最大长度为 50。

### ProjectUpdate

允许修改：

- name
- description
- language

本期不允许直接修改 repository_path。

避免后续 Commit、知识库及分析任务错误关联到其他仓库。

需要重新关联仓库时，后续单独设计迁移或重新绑定功能。

### ProjectResponse

返回项目公开字段。

不返回内部规范化路径、内部异常堆栈或敏感配置。

## 13. 任务 03.07：数据访问层

文件：

`backend/app/repositories/project_repository.py`

实现：

- create
- get_by_id
- get_by_normalized_path
- list_projects
- update
- delete
- count
- get_statistics

要求：

- 使用 SQLAlchemy 2.x 查询方式。
- 支持分页。
- 支持搜索。
- 支持状态过滤。
- 支持排序。
- 正确管理数据库事务。
- 使用数据库唯一约束保证路径不重复。
- 正确处理并发新增导致的唯一约束冲突。
- 不使用字符串拼接 SQL。
- 不在 Repository 层处理 HTTP 响应。

事务提交边界必须统一，避免 Repository 和 Service 重复提交。

## 14. 任务 03.08：项目业务服务

文件：

`backend/app/services/project_service.py`

实现以下业务逻辑：

### 新增项目

1. 校验用户输入。
2. 验证本地 Git 仓库。
3. 获取实际仓库根目录。
4. 生成规范化路径。
5. 检查重复注册。
6. 获取当前分支及 HEAD。
7. 创建项目记录。
8. 返回项目详情。

允许注册尚未产生提交的有效 Git 仓库。

### 查询项目

支持单个项目查询及项目列表查询。

项目列表优先读取数据库已保存信息，不在每次分页请求时遍历所有本地仓库。

### 更新项目

允许更新项目名称、描述和语言。

不允许修改项目仓库路径。

### 删除项目

仅删除 AgentGuard 中的项目注册记录。

不得删除原始项目目录、Git 仓库或用户源代码。

### 刷新项目状态

重新读取本地仓库信息并更新：

- status
- current_branch
- head_commit
- last_checked_at
- updated_at

仓库被移动、删除或无法访问时，应保留项目注册记录并更新状态。

GitPython 属于同步操作，不得直接在异步 API 中执行可能阻塞事件循环的长时间操作。

可使用同步 FastAPI 路由或适当的线程池机制。

## 15. 任务 03.09：项目管理 API

文件：

`backend/app/api/projects.py`

统一使用已有 API 前缀，默认：

`/api/v1`

接口规划：

| 方法 | 路径 | 用途 |
|---|---|---|
| POST | /projects/validate | 验证 Git 仓库 |
| POST | /projects | 新增项目 |
| GET | /projects | 项目列表 |
| GET | /projects/statistics | 项目统计 |
| GET | /projects/{project_id} | 项目详情 |
| PATCH | /projects/{project_id} | 编辑项目 |
| DELETE | /projects/{project_id} | 删除项目 |
| POST | /projects/{project_id}/refresh | 刷新仓库状态 |

注意固定路径应正确注册，避免 statistics 等路径被动态 project_id 路由错误匹配。

### 15.1 验证 Git 仓库

请求：

POST /api/v1/projects/validate

```json
{
  "repository_path": "D:/Projects/example"
}
```

成功响应示例：

```json
{
  "valid": true,
  "repository_path": "D:/Projects/example",
  "current_branch": "main",
  "head_commit": "实际完整提交SHA",
  "has_commits": true,
  "status": "active"
}
```

无效仓库返回明确的业务验证结果。

此接口不创建数据库记录。

### 15.2 新增项目

请求：

POST /api/v1/projects

```json
{
  "name": "Example Project",
  "description": "用于代码变更分析的示例项目",
  "repository_path": "D:/Projects/example",
  "language": "Python"
}
```

成功返回 HTTP 201 和实际创建的项目对象。

### 15.3 项目列表

请求：

GET /api/v1/projects?page=1&page_size=20

支持查询参数：

| 参数 | 默认值 | 说明 |
|---|---|---|
| page | 1 | 页码 |
| page_size | 20 | 每页数量，最大100 |
| keyword | 空 | 搜索名称及描述 |
| status | 空 | 项目状态过滤 |
| sort_by | created_at | 排序字段 |
| sort_order | desc | 排序方向 |

排序字段必须采用白名单。

响应结构：

```json
{
  "items": [],
  "total": 0,
  "page": 1,
  "page_size": 20
}
```

实际 items 返回数据库项目记录。

### 15.4 项目详情

GET /api/v1/projects/{project_id}

不存在时返回 HTTP 404。

### 15.5 编辑项目

PATCH /api/v1/projects/{project_id}

支持部分字段更新。

```json
{
  "name": "Updated Project",
  "description": "更新后的项目描述"
}
```

未提供的字段保持不变。

### 15.6 删除项目

DELETE /api/v1/projects/{project_id}

成功返回 HTTP 204。

不得删除磁盘中的实际仓库。

### 15.7 刷新仓库状态

POST /api/v1/projects/{project_id}/refresh

返回更新后的项目对象。

### 15.8 项目统计

GET /api/v1/projects/statistics

响应结构：

```json
{
  "total": 0,
  "active": 0,
  "empty": 0,
  "missing": 0,
  "invalid": 0,
  "unavailable": 0
}
```

所有统计数据必须来自实际数据库。

统计表示最近一次已保存的项目状态，不代表所有仓库刚刚完成实时检测。

## 16. 任务 03.10：业务异常处理

复用 Phase 01 的统一异常机制。

建议增加以下业务错误码：

| 错误码 | HTTP 状态码 |
|---|---|
| PROJECT_NOT_FOUND | 404 |
| PROJECT_ALREADY_EXISTS | 409 |
| REPOSITORY_PATH_NOT_FOUND | 400 |
| INVALID_GIT_REPOSITORY | 400 |
| UNSUPPORTED_REPOSITORY | 400 |
| REPOSITORY_ACCESS_DENIED | 403 |
| GIT_UNAVAILABLE | 503 |
| DATABASE_UNAVAILABLE | 503 |

请求结构校验错误返回 422。

项目验证接口可以将预期的无效仓库结果作为正常验证响应返回，并保持与新增项目接口的异常语义明确区分。

不得将所有异常统一返回 HTTP 200。

不得向前端暴露内部异常堆栈。

## 17. 任务 03.11：前端项目 API 封装

文件：

`frontend/src/api/projects.js`

复用已有 Axios 实例。

提供：

- validateRepository()
- createProject()
- getProjects()
- getProject()
- updateProject()
- deleteProject()
- refreshProject()
- getProjectStatistics()

保持与后端实际 API 契约一致。

不得在组件中重复封装 HTTP 请求。

## 18. 任务 03.12：Pinia 项目状态管理

文件：

`frontend/src/stores/projects.js`

至少管理：

- projects
- currentProject
- total
- page
- pageSize
- keyword
- statusFilter
- loading
- error
- statistics

提供对应的查询、新增、编辑、删除、刷新和统计操作。

要求：

- 正确处理请求加载状态。
- 避免重复提交。
- 防止旧请求覆盖新查询结果。
- 删除后正确处理分页。
- 新增或删除后更新统计数据。
- 异常时提供明确提示。

不将完整项目列表长期保存在 localStorage 中。

SQLite 为业务数据的主要持久化来源。

## 19. 任务 03.13：项目管理页面

文件：

`frontend/src/views/projects/ProjectList.vue`

替换 Phase 02 的项目管理占位页面。

### 页面布局

```text
┌──────────────────────────────────────────────────┐
│ 项目管理                               + 新增项目 │
│ 管理需要进行代码变更分析的本地 Git 项目             │
├──────────────────────────────────────────────────┤
│ 项目总数       正常仓库       空仓库       异常仓库 │
├──────────────────────────────────────────────────┤
│ 搜索项目名称       状态筛选        刷新列表         │
├──────────────────────────────────────────────────┤
│ 项目名称 │ 语言 │ 当前分支 │ 状态 │ 更新时间 │ 操作 │
│                                                  │
│                 实际项目列表                      │
│                                                  │
├──────────────────────────────────────────────────┤
│                     分页                         │
└──────────────────────────────────────────────────┘
```

使用 Element Plus 实现。

项目列表字段：

- 项目名称。
- 项目描述。
- 项目语言。
- 本地仓库路径。
- 当前分支。
- 项目状态。
- 最近检测时间。
- 更新时间。

操作按钮：

- 查看详情。
- 编辑。
- 刷新状态。
- 删除。

支持：

- 搜索。
- 分页。
- 状态过滤。
- 排序。
- 加载状态。
- 空数据状态。
- 请求失败状态。

本地路径过长时使用省略显示和 Tooltip。

## 20. 任务 03.14：新增项目表单

文件：

`frontend/src/components/projects/ProjectForm.vue`

使用 Element Plus Dialog 和 Form。

表单字段：

| 字段 | 是否必填 |
|---|---|
| 项目名称 | 是 |
| 本地 Git 仓库路径 | 是 |
| 项目主要语言 | 是 |
| 项目描述 | 否 |

语言选项：

- Python
- JavaScript
- TypeScript
- Java
- Go
- C/C++
- Other

语言字段仅作为项目信息，不代表 AgentGuard 已支持所有语言的静态分析。

V1.0 优先支持 Python 静态分析。

### 仓库验证交互

用户输入本地仓库路径后，可以点击验证仓库。

展示：

- 仓库是否有效。
- 实际仓库根目录。
- 当前分支。
- HEAD Commit。
- 是否存在提交。
- 验证失败原因。

路径修改后应清除旧验证结果。

提交时后端必须再次验证，不能仅依赖前端验证结果。

浏览器无法可靠获取用户任意本地目录的绝对路径。

本期使用手动输入或粘贴 Windows 绝对路径的方式。

不使用虚假的文件夹选择器，不引入 Electron 或桌面桥接服务。

## 21. 任务 03.15：编辑和删除项目

编辑功能复用 ProjectForm.vue。

编辑时：

- 显示已有项目信息。
- 仓库路径只读。
- 支持名称、描述和语言修改。

删除操作必须弹出确认框。

提示内容：

“此操作仅移除 AgentGuard 中的项目记录，不会删除本地 Git 仓库及源代码。”

用户确认后才能发送删除请求。

## 22. 任务 03.16：项目详情页面

文件：

`frontend/src/views/projects/ProjectDetail.vue`

路由：

`/projects/:id`

展示：

- 项目名称。
- 项目描述。
- 项目语言。
- 本地仓库路径。
- 当前分支。
- HEAD Commit SHA。
- 仓库状态。
- 创建时间。
- 更新时间。
- 最近检测时间。

提供：

- 返回项目列表。
- 编辑项目。
- 刷新仓库状态。
- 复制仓库路径。
- 复制 Commit SHA。

预留后续业务入口：

- Git 提交历史。
- 代码变更分析。
- 项目知识库。
- 创建分析任务。
- 历史分析报告。

尚未实现的入口应禁用或明确标注待开发。

不得伪造 Commit 历史和分析报告。

## 23. 任务 03.17：Dashboard 更新

在已有 Dashboard 中增加真实项目统计。

展示：

- 项目总数。
- 正常仓库数量。
- 空仓库数量。
- 异常仓库数量。

异常仓库数量由 missing、invalid、unavailable 汇总。

统计数据必须来自项目统计 API。

保留 Phase 02 的后端健康检查和数据库健康检查。

项目统计请求失败时，应显示获取失败，而不是将失败结果伪装成零个项目。

尚未开发的风险、测试、Agent 等统计功能继续标注待开发。

## 24. 任务 03.18：前端路由更新

更新 Vue Router。

至少包含：

- /dashboard
- /projects
- /projects/:id

将项目管理菜单关联至真实项目列表页面。

项目详情页面保持项目管理菜单高亮。

处理不存在的项目 ID。

保留其他尚未开发的占位路由。

## 25. 任务 03.19：后端自动化测试

至少覆盖以下场景：

### 数据库测试

- Project 模型创建。
- 必填字段约束。
- 路径唯一约束。
- 时间字段。
- 数据库迁移。
- 已有数据库升级。
- 测试数据库隔离。

### Git 仓库测试

- 有效 Git 仓库。
- 无提交 Git 仓库。
- 普通非 Git 目录。
- 不存在的路径。
- 包含空格的路径。
- 包含中文的路径。
- 仓库内部子目录。
- Detached HEAD。
- Bare Repository。
- 仓库访问失败。
- Git 不可用。

使用 pytest 的 tmp_path 创建独立测试仓库。

测试仓库允许在测试范围内初始化及创建测试 Commit。

不得使用用户真实项目执行写入性 Git 操作。

### 项目业务测试

- 新增项目成功。
- 重复注册失败。
- 同一仓库不同路径表示去重。
- 查询项目详情。
- 编辑项目。
- 删除项目。
- 删除注册记录后原仓库仍存在。
- 仓库路径丢失后的状态刷新。
- 仓库恢复后的状态刷新。
- 项目搜索。
- 项目分页。
- 项目状态过滤。
- 项目排序。
- 项目统计。

### API 测试

覆盖全部项目管理 API 的正常场景、异常场景和边界条件。

执行：

```powershell
.\.venv\Scripts\python.exe -m pytest -v

.\.venv\Scripts\python.exe -m ruff check .

.\.venv\Scripts\python.exe -m ruff format --check .
```

确保 Phase 01 的已有测试继续通过。

## 26. 任务 03.20：前端自动化测试

复用 Phase 02 的前端测试基础设施。

至少覆盖：

- 项目列表加载。
- 空项目列表。
- 项目新增。
- 仓库验证成功。
- 仓库验证失败。
- 路径修改后验证状态失效。
- 项目编辑。
- 删除确认。
- 项目搜索。
- 分页切换。
- 状态过滤。
- 项目状态刷新。
- API 请求失败。
- Dashboard 项目统计。
- 项目详情加载。

执行：

```powershell
npm run test

npm run build
```

保留并通过已有前端测试。

## 27. 任务 03.21：实际前后端联调

启动前后端服务。

创建一个独立的临时 Git 测试仓库。

通过真实前端页面完成以下操作：

1. 打开 AgentGuard。
2. 进入项目管理页面。
3. 新增项目。
4. 输入测试仓库路径。
5. 验证仓库。
6. 保存项目。
7. 查看项目列表。
8. 查看项目详情。
9. 编辑项目名称和描述。
10. 刷新项目状态。
11. 验证重复注册提示。
12. 重启后端并检查数据是否仍然存在。
13. 删除项目记录。
14. 确认原始测试仓库未被删除。
15. 确认 Dashboard 统计同步更新。

联调优先使用独立测试数据库。

不得污染正式数据库。

如果无法使用真实浏览器完成验证，应明确标记对应项目为 NOT RUN 或 BLOCKED。

不得将单元测试通过等同于真实浏览器联调成功。

## 28. 任务 03.22：文档更新

更新：

- README.md
- docs/architecture/database-design.md

说明：

- 新增依赖。
- 项目管理功能。
- 数据库模型。
- 数据库迁移命令。
- 项目管理 API。
- 本地 Git 仓库注册方式。
- Windows 路径输入方式。
- 当前语言支持范围。
- 删除项目的实际行为。
- 测试执行方式。
- 当前开发进度。

不得在文档中记录用户真实私有项目路径或敏感数据。

## 29. 本期验收标准

| 编号 | 验收项目 | 验收要求 |
|---|---|---|
| AC-01 | 前置检查 | 已检查前两期实际成果 |
| AC-02 | 新增依赖 | 安装成功且兼容 |
| AC-03 | 数据库设计 | 总体设计文档完成 |
| AC-04 | Project 模型 | 字段及约束正确 |
| AC-05 | Alembic | 数据库迁移成功 |
| AC-06 | 数据兼容 | 未破坏已有数据库 |
| AC-07 | Git 验证 | 正确识别有效仓库 |
| AC-08 | 异常仓库 | 正确处理无效路径 |
| AC-09 | Windows 路径 | 支持中文及空格 |
| AC-10 | 路径去重 | 同一仓库无法重复注册 |
| AC-11 | 空仓库 | 可以正确注册和识别 |
| AC-12 | Detached HEAD | 正确处理 |
| AC-13 | 新增项目 | API 和数据库正常 |
| AC-14 | 项目查询 | 列表和详情正常 |
| AC-15 | 项目编辑 | 修改成功 |
| AC-16 | 项目删除 | 仅删除注册记录 |
| AC-17 | 状态刷新 | 真实读取仓库状态 |
| AC-18 | 搜索分页 | 功能正常 |
| AC-19 | 项目统计 | 使用真实数据库数据 |
| AC-20 | 项目管理页面 | 正常展示 |
| AC-21 | 新增项目表单 | 校验及提交正常 |
| AC-22 | 编辑删除交互 | 正常运行 |
| AC-23 | 项目详情页面 | 正常展示 |
| AC-24 | Dashboard | 真实统计正常 |
| AC-25 | 数据持久化 | 重启后数据保留 |
| AC-26 | 后端测试 | 已定义测试全部通过 |
| AC-27 | Ruff | 检查及格式验证通过 |
| AC-28 | 前端测试 | 已定义测试全部通过 |
| AC-29 | 前端构建 | 构建成功 |
| AC-30 | 前后端联调 | 实际业务流程正常 |
| AC-31 | Git 安全 | 未修改用户原始仓库 |
| AC-32 | 配置规范 | 未创建 dotenv 文件 |
| AC-33 | 开发文档 | 已更新 |
| AC-34 | 开发总结 | 已生成 |
| AC-35 | 阶段范围 | 未提前实现后续功能 |

验收状态统一使用：

- PASS
- FAIL
- BLOCKED
- NOT RUN

每项验收必须提供实际验证依据。

## 30. 本期禁止事项

- 禁止创建 .env 或 .env.example。
- 禁止修改用户系统环境变量。
- 禁止硬编码敏感配置。
- 禁止删除正式数据库。
- 禁止擅自删除用户已有数据。
- 禁止修改被分析项目源代码。
- 禁止自动执行被分析项目中的代码。
- 禁止擅自修改用户 Git 配置。
- 禁止自动 checkout、reset、clean。
- 禁止自动提交或推送代码。
- 禁止伪造项目数据。
- 禁止伪造测试结果。
- 禁止提前开发 Git Diff、AST、RAG 或 Agent。
- 禁止引入不必要的复杂架构。

## 31. 本期最终交付

创建：

`docs/acceptance/Phase-03-summary.md`

总结必须包含：

### 31.1 前置阶段检查

记录 Phase 01 和 Phase 02 的实际检查结果。

### 31.2 实际开发内容

说明本期实现的全部功能。

### 31.3 文件变更清单

列出新增及修改文件。

### 31.4 数据库设计

记录实际 projects 表结构、索引、约束及迁移版本。

### 31.5 API 接口

列出实际实现的接口、请求参数和响应结构。

### 31.6 前端功能

说明项目列表、表单、详情、状态管理和 Dashboard 的实现情况。

### 31.7 依赖版本

记录新增依赖及实际版本。

### 31.8 自动化测试结果

记录：

- 后端测试数量。
- 后端测试通过数量。
- 前端测试数量。
- 前端测试通过数量。
- 失败及跳过数量。
- Ruff 检查结果。
- 前端构建结果。
- 数据库迁移结果。
- 实际联调结果。

### 31.9 验收结果

逐项填写 AC-01 至 AC-35 的状态和验证依据。

### 31.10 已知问题

记录实际限制、阻塞原因和未完成事项。

### 31.11 下一阶段

Phase 04 — Git 版本管理与代码变更分析。

本期完成后停止开发，等待用户确认。

## 32. Codex 最终执行指令

请完整阅读 AGENTS.md 和本开发任务书。

首先检查前两期开发成果，然后按照以下顺序实际开展开发：

1. 检查现有工程。
2. 安装新增依赖。
3. 编写数据库设计文档。
4. 实现 Project 数据模型。
5. 实现 Alembic 数据库迁移。
6. 实现 Git 仓库基础验证。
7. 实现 Pydantic 数据模型。
8. 实现数据访问层。
9. 实现项目业务服务层。
10. 实现项目管理 API。
11. 完成后端自动化测试。
12. 实现前端 API 封装。
13. 实现 Pinia 项目状态管理。
14. 实现项目管理页面。
15. 实现新增和编辑表单。
16. 实现项目详情页面。
17. 更新 Dashboard。
18. 完成前后端联调。
19. 执行全部自动化测试。
20. 执行 Ruff 和前端构建。
21. 更新项目文档。
22. 完成逐项验收。
23. 生成 Phase-03-summary.md。

请直接操作当前 AgentGuard 项目，不要仅输出代码示例。

最终交付一个能够真实注册、管理、验证本地 Git 仓库，并通过 SQLite 持久化保存项目信息的完整项目管理模块。

完成 Phase 03 后停止开发，不得提前进入 Phase 04。

现在开始执行 Phase 03。
