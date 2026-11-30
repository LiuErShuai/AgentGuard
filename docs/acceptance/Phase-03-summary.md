# AgentGuard Phase 03 开发总结

验收日期为 2026-11-29。本期交付 SQLite 数据库迁移、本地 Git 工作区注册和项目管理。

## 前置阶段检查

读取全局规范、README、前两期任务书及验收记录，核查 API 路由、配置、异常处理、SQLAlchemy 连接生命周期、前端代理及路由。Phase 01 基线 30 项后端测试通过，Phase 02 基线 22 项前端测试通过。本期基于工作区中已有的 Phase 02 文件继续开发。

保持 Phase 01 健康接口及其响应兼容。应用新增项目业务路由、迁移诊断及对应 CORS 方法。Windows 联调仅在验收进程设置 `DEBUG=false`，沿用前两期的启动方法。

## 实际开发内容

- 使用 Alembic 增量管理业务表，应用启动时检查迁移，项目接口在迁移缺失时返回 `DATABASE_MIGRATION_REQUIRED` 和 HTTP 503。数据库健康接口继续检查连接本身。
- GitPython 通过参数列表以只读方式获取实际根路径、分支和 HEAD。支持空仓库、分离 HEAD、中文空格路径、子目录和 Windows 目录联接。拒绝 Bare 仓库和网络共享。注册和刷新均使用真实仓库探测。
- Repository 负责参数化查询、允许的排序字段、分页和统计；Service 统一提交写事务。应用级检查与数据库唯一约束共同处理路径去重，在并发插入触发约束时返回 409。删除仅操作 SQLite 项目行。
- Vue 工作台增加真实项目统计。项目列表支持筛选、搜索、分页、排序和管理操作。项目表单支持根路径、分支、提交结果预览，路径修改会清除并取消旧验证。详情支持状态刷新、编辑、复制路径和 SHA。后续业务入口标注待开发。
- 专业浅色工作区延续前期设计，仓库路径和 SHA 使用独立的可复制信息块。Pinia 的列表、详情和统计请求各自取消过期请求，避免旧响应覆盖新结果；删除后调整页码，统计失败时显示错误提示。

## 文件变更清单

| 文件或目录 | 职责 |
| --- | --- |
| `backend/requirements.txt` | 新增 Alembic 与 GitPython |
| `backend/alembic.ini`、`alembic/env.py`、`alembic/script.py.mako`、`alembic/versions/0001_projects.py` | 迁移配置、模板和初始修订 |
| `backend/app/models/{__init__,project}.py`、`schemas/project.py` | 模型注册、ORM 与公开契约 |
| `backend/app/git/{__init__,repository}.py` | 本地 Git 元数据探测 |
| `backend/app/repositories/{__init__,project_repository}.py`、`services/project_service.py` | ORM 数据访问和业务事务 |
| `backend/app/api/{router,projects}.py`、`application.py`、`core/database.py` | 项目路由、CORS 与迁移诊断 |
| `backend/tests/test_projects.py` | 隔离迁移、Git、ORM、Service 和 API 测试 |
| `frontend/src/api/projects.js`、`stores/projects.js`、`utils/project.js` | 项目请求、状态、时间和仓库状态文字 |
| `frontend/src/components/projects/{ProjectForm,ProjectStats,ProjectStatusTag}.vue` | 表单、统计、状态标签 |
| `frontend/src/views/projects/{ProjectList,ProjectDetail}.vue`、`views/dashboard/Dashboard.vue` | 项目管理、详情和真实统计 |
| `frontend/src/router/{index,navigation}.js`、`components/layout/{AppSidebar,AppHeader}.vue` | 路由、面包屑和菜单高亮 |
| `frontend/src/assets/styles/{global,projects}.css` | 项目信息样式及窄窗口布局 |
| `frontend/tests/{projects,views}.test.js`、`tests/{browser,projects-browser}.mjs` | 前端测试及 Edge 联调脚本 |
| `README.md`、`docs/architecture/database-design.md`、`docs/development/Phase-03.md`、本总结 | 使用说明、数据库设计、任务和结果 |

## 实际数据库与 API

初始迁移版本为 `0001_projects`。表 `projects` 带自增整数主键 `id`。名称、路径、规范化路径、语言和状态非空；描述、分支、HEAD 与最近检测时间可空；创建和更新时间非空。时间在数据库中使用 UTC，API 返回带 `Z` 的 ISO 8601。

`uq_projects_normalized_path` 为路径唯一约束，`ck_projects_status` 限定五个状态；`ix_projects_created_at`、`ix_projects_status` 服务排序和筛选。Alembic 另建 `alembic_version`。SQLite 内部使用 `sqlite_sequence` 维护自增键。完整字段见[数据库设计](../architecture/database-design.md)。

| 默认前缀 `/api/v1` 下的接口 | 输入及成功响应 |
| --- | --- |
| POST /projects/validate | `repository_path` → 200，`valid`、根路径、分支、SHA、是否有提交、状态与原因 |
| POST /projects | 名称、路径、描述、语言 → 201，项目对象 |
| GET /projects | 页码、页大小、关键词、状态、排序字段与方向 → 200，`items`、`total`、`page`、`page_size` |
| GET /projects/statistics | 200，总数及 active、empty、missing、invalid、unavailable 计数 |
| GET /projects/{project_id} | 200，项目对象 |
| PATCH /projects/{project_id} | 名称、描述、语言的部分更新 → 200，项目对象 |
| DELETE /projects/{project_id} | 204 空响应，原仓库保留 |
| POST /projects/{project_id}/refresh | 200，更新后的项目对象 |

项目对象包含公开元数据、仓库状态和时间字段，内部 `normalized_path` 不出现在响应中。预期验证失败由验证端点返回结构化原因，新增端点则使用 400、403、409 或 503；无效请求结构为 422，未知项目为 404。

## 依赖与实际执行

Windows，Python 3.11.0，Git 2.47.1.windows.1，Node.js v24.8.0，npm 11.14.0。

| 新增依赖 | 验证版本 |
| --- | --- |
| GitPython | 3.2.1 |
| Alembic | 1.20.1 |
| 传递依赖 | gitdb 4.0.12、smmap 5.0.3、Mako 1.4.3、MarkupSafe 3.0.4 |

- 执行 `pip install` 和 `pip check`，安装成功，无依赖冲突。前端复用已有依赖。
- 在独立的 Phase 01 形式文件执行 `python -m alembic upgrade head`，`current` 返回 `0001_projects (head)`，`check` 没有发现新的升级操作。回归测试验证旧 SQLite 数据原位保留。
- `python -m pytest -v` 共 45 项，45 通过，0 失败，0 跳过。Ruff 检查和格式验证通过。
- `npm run test` 共 28 项，28 通过，0 失败，0 跳过。Vite 生产构建成功。
- 通过 Windows 脚本启动前后端并读取真实 OpenAPI。Edge 执行 `node tests/projects-browser.mjs create`，使用隔离数据库和带中文、空格的测试仓库完成校验、保存、编辑、刷新及 409。停止 Uvicorn，再复用同一数据库重启，执行 `node tests/projects-browser.mjs after-restart` 验证项目和编辑结果持久化、搜索和状态筛选、取消与确认删除、Dashboard 统计归零。临时仓库目录和 HEAD 得到保留。
- 额外通过真实 API 验证 Windows 目录联接还原到同一实际根路径。运行 `npm run test:browser` 检查 Phase 02 保留功能。

## 逐项验收

| 编号 | 状态 | 实际验证依据 |
| --- | --- | --- |
| AC-01 | PASS | 核对前两期文档、源码和 30/22 项基线测试 |
| AC-02 | PASS | GitPython 与 Alembic 安装成功，pip check 无冲突 |
| AC-03 | PASS | 总体设计、实体关联和迁移策略已记录 |
| AC-04 | PASS | ORM 和约束测试验证默认语言、非空、合法状态、唯一和 UTC 输出 |
| AC-05 | PASS | Alembic CLI 升级、current 与 check 验证通过 |
| AC-06 | PASS | 隔离旧数据库升级保留原有表行，正式库保持原状 |
| AC-07 | PASS | 实际 Git 和浏览器验证读取根路径、分支与 HEAD |
| AC-08 | PASS | 不存在、非 Git、文件、Bare、权限失败与 Git 缺失测试通过 |
| AC-09 | PASS | 中文、空格、混合路径分隔符、大小写、子目录和 Windows 联接实测通过 |
| AC-10 | PASS | API、数据库唯一约束及模拟竞态验证 409 |
| AC-11 | PASS | 实际空 Git 仓库可注册并返回 empty |
| AC-12 | PASS | 临时仓库分离 HEAD 后分支为空，SHA 保留 |
| AC-13 | PASS | 浏览器新增返回 201，数据库查询可见 |
| AC-14 | PASS | 列表和详情 API 测试与浏览器验收通过 |
| AC-15 | PASS | 浏览器更新名称、描述，API 验证路径不可编辑 |
| AC-16 | PASS | 删除返回 204，测试仓库目录与 HEAD 保留 |
| AC-17 | PASS | 浏览器刷新，后端测试验证丢失与恢复 |
| AC-18 | PASS | 浏览器实际搜索、过滤；API 验证分页、白名单排序与边界 |
| AC-19 | PASS | SQLite GROUP BY 统计，与真实登记和状态一致 |
| AC-20 | PASS | Edge 展示真实项目、列表和空状态 |
| AC-21 | PASS | 验证失败、路径变更清空、重新验证和提交均通过 |
| AC-22 | PASS | 实际编辑、取消与确认删除通过 |
| AC-23 | PASS | 真实详情显示仓库根路径、SHA 和时间，项目菜单高亮 |
| AC-24 | PASS | 实际 Dashboard 统计随新增、删除更新 |
| AC-25 | PASS | Uvicorn 退出并重启后，项目与编辑结果可读 |
| AC-26 | PASS | pytest 45 项全通过 |
| AC-27 | PASS | Ruff check 与 format --check 通过 |
| AC-28 | PASS | Vitest 28 项全通过 |
| AC-29 | PASS | npm run build 成功 |
| AC-30 | PASS | Edge 通过 Vite Proxy 完成真实 CRUD、重启和统计联调 |
| AC-31 | PASS | 正式业务仅执行只读 Git 命令，测试仓库 HEAD 前后一致 |
| AC-32 | PASS | 使用进程环境变量和原配置入口，未创建 dotenv 文件 |
| AC-33 | PASS | README、当前任务书和架构设计已更新 |
| AC-34 | PASS | 本验收总结已生成 |
| AC-35 | PASS | Phase 04 入口为占位，未加入提交历史、Diff 或后续分析 |

## 已知限制与后续阶段

- 使用正式库前需由操作者执行一次 `alembic upgrade head`。本期正式库未迁移，验收均使用隔离库。
- 仅支持本机具有工作区的 Git 仓库。统计表示最近保存状态，仓库变化可手动刷新。
- pytest 保留 Phase 01 的 Starlette/httpx 弃用提示。语言登记不代表当前版本已提供该语言的分析能力。
- 下一阶段为 Phase 04 Git 版本管理与代码变更分析。开发暂停在 Phase 03，等待用户确认。
