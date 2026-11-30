# AgentGuard Phase 04 开发与验收总结

验收日期为 2026-11-29。目标是交付已登记本地 Git 仓库的提交历史、固定版本比较和代码差异阅读。

## 前置阶段与实际交付

核对全局规范、README、前三期任务书、验收记录、启动入口和实际源码。基线后端 45 项、前端 28 项测试通过。沿用 SQLAlchemy Session、Alembic、项目模型、Axios、Vue Router 和 Pinia。既有 Phase 02/03 工作区改动保留。

- Git 工具独立实现分支、Commit、父提交、版本固定、raw/numstat 配对与 Unified Diff 结构化解析。支持 SHA-1/SHA-256、空仓库、分离 HEAD、浅克隆和多父提交。
- 比较支持第一父提交、显式其他父提交、初始空树和任意固定版本对。记录文件类型、二进制、权限、子模块 gitlink、Blob SHA、相似度和完整可取得的行数。达到限制时分别标记结果、文件或结构化预览的覆盖范围。
- Vue 实现提交历史及筛选、版本选择与交换、比较详情、文件列表、带新旧行号的单栏 Diff、历史删除及真实 Dashboard 计数。项目详情链接到对应项目的历史和比较。
- 未迁移时，新 API 给出 Alembic 更新指引，前三期健康检查和项目管理接口保持兼容。

## 文件变更

| 文件或目录 | 职责 |
| --- | --- |
| `backend/app/git/{reader,branches,commits,diff,diff_parser,types}.py` | 有界只读 Git、分支与提交、结构化 Diff 与状态类型 |
| `backend/app/git/repository.py`、`models/project.py` | 解开 Git 工具对 ORM 的类型依赖，保留项目兼容性 |
| `backend/app/models/git_history.py`、`models/__init__.py`、`alembic/versions/0002_git_history.py` | ORM、元数据注册与迁移 |
| `backend/app/core/config.py`、`schemas/git_history.py` | 进程环境限额与接口契约 |
| `backend/app/services/git_history.py`、`api/{git_history,router}.py` | Git 业务流程、原子写入、查询、API |
| `backend/tests/{git_fixture,test_git_analysis,test_projects}.py` | 隔离 Git 构造、新增测试与迁移测试更新 |
| `frontend/src/api/{commits,changes}.js`、`stores/{commits,changes}.js`、`utils/{git,latest}.js` | HTTP、Pinia、展示辅助与取消过期请求 |
| `frontend/src/components/git/`、`components/diff/`、`views/commits/`、`views/changes/` | 提交详情、版本选择、Diff、统计和历史页面 |
| `frontend/src/router/{index,navigation}.js`、`views/projects/ProjectDetail.vue`、`views/dashboard/Dashboard.vue` | 业务入口、项目集成与真实统计 |
| `frontend/src/assets/styles/{global,git}.css` | 版本布局、响应式文件/代码区域、新旧行样式 |
| `frontend/tests/{git-history,views}.test.js`、`tests/{git-browser,browser}.mjs` | 前端单测、Git 联调和浏览器回归 |
| `README.md`、`docs/architecture/{database-design,git-analysis-design}.md`、`docs/development/Phase-04.md`、本总结 | 操作、架构、任务和验收 |

## Git 工具和数据库设计

工具接收已登记根目录及明确引用，返回 Python 数据类和 `GitReadError`；工具不依赖 HTTP、SQLAlchemy 或 Agent。命令只读，禁用外部 Diff、textconv、可选锁及自动获取缺失对象。保留 Git 所有权检查。限制命中时在读取期间结束输出或终止子进程。Patch 字节、结构化预览行数与 Git 全量统计独立约束。[Git 分析设计](../architecture/git-analysis-design.md)

`0002_git_history` 增量建立 `commits`、`change_comparisons`、`change_files`。提交缓存有 `(project_id, sha)` 唯一约束。比较含项目/时间索引，文件含比较外键索引。项目和比较的外键级联仅清理 AgentGuard 行。保存文件级原始 Patch，读取详情时再解析 Hunk，避免重复写入。有界结果与文件同事务提交。[数据库设计](../architecture/database-design.md)

## API

以下均在默认 `/api/v1` 下。

| API | 请求与成功响应 |
| --- | --- |
| GET /projects/{id}/branches | 本地与远程跟踪分支、HEAD、分离/空仓库状态 |
| GET /projects/{id}/commits | ref、分页、说明、作者、SHA、时间范围；返回快照 SHA、提交列表、has_more 和提示 |
| GET /projects/{id}/commits/{sha} | 提交元数据及父 SHA |
| GET /projects/{id}/commits/{sha}/parents | 父 SHA、默认父索引、是否初始提交 |
| POST /projects/{id}/comparisons | 模式、目标、可选基准或父索引；201 返回比较记录及统计 |
| GET /projects/{id}/comparisons | 指定项目的分页历史 |
| GET /comparisons | 全局或项目筛选分页历史 |
| GET /comparisons/{id} | 固定版本、模式、统计、状态、参数及警告 |
| GET /comparisons/{id}/files | 路径、类型、是否二进制、分页排序；仅返回文件元数据 |
| GET /comparisons/{id}/files/{file_id} | 验证关联后返回原始 Patch、Hunk、行号和预览上限状态 |
| DELETE /comparisons/{id} | 204，删除应用记录及关联文件 |

原仓库不可用时，实时查询返回 409，已保存的历史仍可查看。元数据 Git 超时返回 504；只在 Patch 阶段达到时限时保留已取得统计并标记部分结果。

## 实际执行与验证

- Windows 运行 Git 2.47.1.windows.1、Python 3.11.0、Node.js v24.8.0 与 npm 11.14.0。本期没有新增依赖，`pip check` 通过。
- 在隔离库执行 `alembic upgrade 0001_projects`、`alembic upgrade head`、`alembic current` 和 `alembic check`。版本为 `0002_git_history (head)`，模型与表无新增迁移操作。单独用已有项目行做增量保留测试。正式库未迁移。
- `pytest` 共 56 项，56 通过、0 失败、0 跳过；`ruff check .` 与 `ruff format --check .` 通过。Vitest 共 34 项，34 通过、0 失败、0 跳过；`npm run build` 成功。
- 使用 Windows 启动前后端。在 Edge 运行 `node tests/git-browser.mjs create`，从实际 Git 仓库注册、选择分支、搜索和查看提交、执行父提交比较、自定义非祖先比较、交换版本及选择其他合并父提交。验证文件筛选、双侧行号、二进制说明和不可信代码的文本渲染。使用独立 Git numstat 核对默认比较为 9 个文件、5 行新增、4 行删除。
- 停止并实际重启 Uvicorn，使用同一隔离库执行 `node tests/git-browser.mjs after-restart`。四条比较及保存的 Patch 可重读，删除其中一条后 Dashboard 显示三条比较。前期 `npm run test:browser` 回归也已执行。
- 前后对比同一临时仓库的 HEAD、索引文件哈希、工作区文件哈希、Git 状态和独立 numstat，均一致。

## 逐项验收

| 编号 | 状态 | 依据 |
| --- | --- | --- |
| AC-01 | PASS | 核对前三期文档与源码，45/28 项基线测试通过 |
| AC-02 | PASS | 工具和 Edge 验证本地分支及已有远程跟踪分支 |
| AC-03 | PASS | 真实 Git 日志，空仓库和 Detached HEAD 测试 |
| AC-04 | PASS | 多行中文消息、作者、UTC 时间、完整 SHA 测试及详情实测 |
| AC-05 | PASS | 固定快照的两页提交及 has_more 测试 |
| AC-06 | PASS | 提交说明、作者、时间、SHA 测试和浏览器搜索 |
| AC-07 | PASS | 工具、API 与前端读取父 SHA |
| AC-08 | PASS | Edge 默认第一父提交 SHA 与真实 Git 一致 |
| AC-09 | PASS | Edge 比较两个非直接祖先提交 |
| AC-10 | PASS | SHA-1 和 SHA-256 空树比较测试 |
| AC-11 | PASS | Edge 选第二父提交，保存父索引与 SHA |
| AC-12 | PASS | 工具与 API 返回空结果 |
| AC-13 | PASS | Edge 交换版本后原新增文件识别为删除 |
| AC-14 | PASS | 实际新增文件和 raw 类型断言 |
| AC-15 | PASS | 实际修改 Python 文件及两处 Hunk |
| AC-16 | PASS | 实际删除文件和方向断言 |
| AC-17 | PASS | 无内容变更的中文路径重命名 |
| AC-18 | PASS | 实际复制识别；文档记录 50% 和 -l200 限制 |
| AC-19 | PASS | Git 二进制行数为空，浏览器显示说明 |
| AC-20 | PASS | 中文与空格路径的仓库和文件实测 |
| AC-21 | PASS | 多 Hunk、零起点、省略长度、CRLF 和截断测试 |
| AC-22 | PASS | 单测及 Edge 核对旧新行号和增删方向 |
| AC-23 | PASS | 独立 Git numstat 校验文件数和增删行 |
| AC-24 | PASS | CLI 迁移到 0002，保留 Phase 03 项目行 |
| AC-25 | PASS | 重启后从 SQLite 读取比较及 Patch |
| AC-26 | PASS | 分支、列表、详情、父提交 API 测试 |
| AC-27 | PASS | 比较、历史、文件、删除与错误响应测试 |
| AC-28 | PASS | Edge 从项目进入真实提交历史 |
| AC-29 | PASS | Edge 输入 SHA、选父提交及交换方向 |
| AC-30 | PASS | 差异页面显示 Hunk、双侧行号和二进制说明 |
| AC-31 | PASS | Edge 路径筛选，API 验证类型、二进制和排序 |
| AC-32 | PASS | 历史 API 与 Edge 重启及删除验证 |
| AC-33 | PASS | Edge 从项目详情进入 Git 历史和分析 |
| AC-34 | PASS | Edge 在删除后读取真实比较计数 |
| AC-35 | PASS | 文件、Patch 字节和预览行数限额测试 |
| AC-36 | PASS | 实际子进程超时终止及流关闭测试；API 504 验证 |
| AC-37 | PASS | HEAD、索引、文件哈希和工作区状态前后一致 |
| AC-38 | PASS | Vitest 和 Edge 验证 HTML 字符串不产生 DOM 元素 |
| AC-39 | PASS | pytest 56 项通过 |
| AC-40 | PASS | Ruff 检查与格式验证通过 |
| AC-41 | PASS | Vitest 34 项通过 |
| AC-42 | PASS | Vite 生产构建通过 |
| AC-43 | PASS | 实际浏览器流程、后端重启及记录删除通过 |
| AC-44 | PASS | Git 工具在独立测试仓库直接调用 |
| AC-45 | PASS | 进程环境变量配置，项目无 dotenv 文件 |
| AC-46 | PASS | README、开发任务书及两份架构文档已更新 |
| AC-47 | PASS | 已生成本总结 |
| AC-48 | PASS | 实现止于 Git 事实，后续分析仍为占位 |

## 限制与下一阶段

- 超大比较可返回部分结果。结构化预览最多 10,000 行；已保存的原始 Patch 仍可复制。二进制行数未知，复制和重命名是启发式判断。
- 浅克隆、部分克隆和不支持当前 Git 参数的旧版客户端可能无法读取特定对象或比较。应用不会联网请求缺失对象。
- 正式库升级由使用者显式执行。后端测试保留已有的 Starlette/httpx 弃用提示。
- 下一阶段是 Phase 05 AST 代码结构分析。本期停止在 Phase 04。
