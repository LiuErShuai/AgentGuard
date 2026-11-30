# AgentGuard V1.0 · Phase 06 开发与验收总结

验收日期为 2026-11-30。本期交付从固定 Git 版本构建 Python 静态依赖图、查询调用和继承、识别循环导入、计算直接和传递影响并保存结果的完整流程。

## 前置阶段检查

| 阶段 | 实际成果及复用情况 |
| --- | --- |
| Phase 01 | 复用 FastAPI 应用、Pydantic 配置、SQLite 会话及异常响应。健康检查回归通过。 |
| Phase 02 | 复用 Vue、Pinia、Axios、Vite 代理和工作台导航。原有前端测试继续通过。 |
| Phase 03 | 复用已注册项目、SQLite 外键与 Alembic。真实浏览器注册临时 Git 项目。 |
| Phase 04 | 复用固定版本对、变更文件、提交读取、Git 只读执行器和 Diff 证据。浏览器从提交历史进入比较。 |
| Phase 05 | 复用 `code_symbols`、`symbol_changes`、导入、调用、基类及符号键。浏览器从保存的 AST 分析发起依赖分析。 |

前置基线为 74 项 pytest、38 项 Vitest。已有 Starlette TestClient 对 httpx 的弃用提示。Phase 05 缓存按变更文件积累，Phase 06 将覆盖缺口记录为部分结果。

## 交付与实现

| 文件或目录 | 实际职责 |
| --- | --- |
| `backend/app/analyzer/dependency/types.py`、`module_resolver.py` | 节点边数据结构、稳定键、源码根、包及命名空间识别。 |
| `backend/app/analyzer/dependency/graph_builder.py`、`graph_query.py` | 导入、调用、继承解析，MultiDiGraph 构建及重建，最短路径、影响范围、强连通分量和统计。 |
| `backend/app/models/dependency.py`、`models/__init__.py`、`backend/alembic/versions/0004_dependency_analysis_persist_dependency_analysis.py` | 四张业务表、索引、唯一约束和增量迁移。 |
| `backend/app/services/dependency_service.py`、`impact_service.py`、`repositories/dependency_repository.py` | 加载历史清单及 Phase 05 快照、映射 Git 变更、保存图和查询记录、分页及所属校验。 |
| `backend/app/schemas/dependency.py`、`api/dependencies.py`、`api/router.py`、`application.py`、`core/config.py` | 请求验证、API、并发限制及 Windows 环境变量。 |
| `backend/tests/dependency_fixture.py`、`test_dependencies.py` | 临时仓库、图算法、真实持久化、升级与只读回归。 |
| `backend/tests/test_projects.py`、`test_git_analysis.py`、`test_structure_analysis.py` | 更新 Alembic head 与表清单，保留迁移及既有业务断言。 |
| `frontend/src/api/dependencies.js`、`stores/dependencies.js`、`utils/dependency.js` | API、请求取消和关系证据文本。 |
| `frontend/src/components/dependency/`、`views/dependencies/DependencyAnalysis.vue`、`assets/styles/dependency.css` | ECharts 图、节点与关系详情、历史、影响范围、最短路径、循环和筛选。 |
| `frontend/src/router/`、`views/changes/ChangeDetail.vue`、`views/structures/StructureAnalysis.vue`、`views/dashboard/Dashboard.vue`、`assets/styles/global.css` | 工作台导航、Git/AST 分析入口和全局样式接入。 |
| `frontend/tests/dependencies.test.js`、`dependency-browser.mjs`、`browser.mjs` | 前端单测、新业务真实联调及既有浏览器回归。 |
| `README.md`、`docs/development/Phase-06.md`、`docs/architecture/{database-design,dependency-analysis-design}.md` | 使用、任务、架构和迁移说明。 |

新增后端依赖 `networkx==3.6.1`，用于有向多重边图和算法。复用已有前端 ECharts，无新增前端依赖。

### 图构建、解析与影响

每个有效版本侧独立建图。模块名以 Git 文件路径对源码根推导，保留包、命名空间和同名候选。导入区分内部、标准库、显式声明的第三方和未解析。导入别名、相对导入与函数内部导入可参与调用解析。调用保留表达式与行位置，支持同模块、显式导入、模块限定名、`self` 和可静态追踪的 `super`。基类通过同模块或显式导入查找，多重继承保留各条关系。

图的箭头从使用方指向被依赖方。反向遍历计算使用方与影响范围，并记录深度、代表路径、关系类型和源码证据。候选路径有独立状态。按 Git 变化在基准和目标图分别定位节点，保留删除前影响、未知变化及 Diff 跳转。路径查询返回有界的等长最短路径。循环检测以强连通分量识别，模块循环基于导入边，符号级循环调用单列。 [静态依赖设计](../architecture/dependency-analysis-design.md)

### 数据库、接口与前端

从 `0003_structure_analysis` 升级至 `0004_dependency_analysis`。迁移新增 `dependency_analyses`、`dependency_nodes`、`dependency_edges`、`impact_results`。图按分析及版本侧隔离，节点键唯一，关系按类型与解析状态建立索引。SQLite 保存结构化关系行和影响记录，查询时重建 NetworkX；上游删除依赖分析时级联清理。 [数据库设计](../architecture/database-design.md)

| 方法和路径（相对 `/api/v1`） | 结果 |
| --- | --- |
| POST / GET `/structure-analyses/{id}/dependency-analyses` | 创建分析、按结构记录列出历史。 |
| GET `/comparisons/{id}/dependency-analyses`、`/dependency-analyses` | 按比较列出历史及全局分析记录。 |
| GET / DELETE `/dependency-analyses/{id}` | 查询摘要与删除。 |
| GET `/dependency-analyses/{id}/graph`、`/nodes`、`/edges` | 查看分页图或邻居子图，分页筛选节点与边。 |
| GET `/dependency-analyses/{id}/statistics`、`/cycles` | 查询分析统计及循环组。 |
| GET `/dependency-analyses/{id}/nodes/{node_key}`、其下 `/dependencies`、`/dependents` | 查询节点、直接依赖和直接使用方。 |
| POST `/dependency-analyses/{id}/impact/direct`、`/impact/transitive`、`/paths` | 查询并保存节点影响，或计算依赖路径。 |
| GET `/dependency-analyses/{id}/change-impact`、`/impacts`、`/impacts/{impact_id}`、`/dependency-impacts` | 查询变更影响、单条结果或影响历史。 |

前端从比较页和结构分析进入。图默认展示模块，可展开文件内符号，拖动和缩放画布，使用列表选择节点/关系。影响页区分直接、传递和候选，并列出缺少目标的未解析线索统计。工作台使用实际历史和图统计。

## 实际验证

| 检查 | 结果 |
| --- | --- |
| 后端 | 79 项 pytest 通过，失败 0，跳过 0。保留已有 Starlette/httpx 弃用提示。 |
| Ruff | 检查和格式校验通过。 |
| 前端 | 7 个文件、41 项 Vitest 通过，失败 0，跳过 0。Vite 生产构建成功。 |
| 依赖和迁移 | 安装 NetworkX 3.6.1，`pip check` 通过。隔离 SQLite 由 0003 升到 0004 head，Alembic 检查无差异。API 测试使用 0003 保存的比较和 AST 记录升级。 |
| Edge | 从真实 Git 比较和 AST 分析创建依赖图，验证过滤、节点和边证据、直接/传递/候选影响、三跳调用路径、模块循环导入和符号循环调用。通过同一 SQLite 重启后恢复图与影响历史，并重新计算出同一条三跳路径。 |
| 浏览器回归 | `npm.cmd run test:browser` 验证健康状态、超时恢复、工作台路由、刷新与窄屏。 |
| 安全 | 临时 Git 仓库在联调前后 HEAD、暂存区哈希、工作区哈希及 porcelain 一致。执行哨兵和导入缓存均未出现。 |

执行命令包括 `python -m pip install networkx==3.6.1`、`python -m pip check`、`python -m pytest -v`、`python -m ruff check .`、`python -m ruff format --check .`、`python -m alembic upgrade 0003_structure_analysis`、`python -m alembic upgrade head`、`python -m alembic current`、`python -m alembic check`、`npm.cmd test`、`npm.cmd run build`、`node tests/dependency-browser.mjs create`、`node tests/dependency-browser.mjs after-restart` 和 `git diff --check`。后端命令通过虚拟环境执行。

## 逐项验收

| 编号 | 状态 | 实际依据 |
| --- | --- | --- |
| AC-01 | PASS | 核对前五期文档、模块及回归测试。 |
| AC-02 | PASS | 同一比较的 Phase 05 缓存和等 Blob 快照用于模块图，覆盖不足返回部分结果。 |
| AC-03 | PASS | 测试包、命名空间、多根目录、非法名称和冲突。 |
| AC-04 | PASS | 普通、别名、from 和通配导入验证通过。 |
| AC-05 | PASS | 验证包级相对导入、相对层级和越界未知。 |
| AC-06 | PASS | 内部、标准库、已声明第三方及未知分类通过。 |
| AC-07 | PASS | 调用边包含表达式、调用方、文件与行号。 |
| AC-08 | PASS | 同模块调用及递归边通过测试。 |
| AC-09 | PASS | 显式导入、模块限定调用和真实三级调用链通过。 |
| AC-10 | PASS | 动态调用与未知对象属性调用保持未解析。 |
| AC-11 | PASS | 同文件、导入和相对导入基类通过测试。 |
| AC-12 | PASS | 多重继承保留各基类边，歧义的 super 调用为候选。 |
| AC-13 | PASS | 断言 MultiDiGraph 类型及并行关系。 |
| AC-14 | PASS | 模块按路径、符号按稳定键寻址，版本侧有唯一约束。 |
| AC-15 | PASS | IMPORT、CALL、INHERIT 独立存储与筛选。 |
| AC-16 | PASS | API 和 Edge 展示节点类型、路径与定位信息。 |
| AC-17 | PASS | 测试导入语句、调用表达式和继承证据位置。 |
| AC-18 | PASS | `create_order` 的调用依赖返回 `save_order`。 |
| AC-19 | PASS | `create_order` 的直接使用方返回 `handle_request`。 |
| AC-20 | PASS | `calculate_total` 的直接使用方为 `save_order`。 |
| AC-21 | PASS | 上游从 repository 经 service 延伸到 controller。 |
| AC-22 | PASS | 验证直接深度 1、传递深度 2/3 和深度截止。 |
| AC-23 | PASS | Edge 显示 controller 函数到 `calculate_total` 的路径。 |
| AC-24 | PASS | 同长最短路径与不可达情况有测试。 |
| AC-25 | PASS | 两模块循环和自循环识别通过。 |
| AC-26 | PASS | 递归及符号互调保留于符号循环列表。 |
| AC-27 | PASS | 真实 Git/AST 变更被映射到历史模块与函数节点。 |
| AC-28 | PASS | 真实图中直接、传递、候选使用方分别呈现。 |
| AC-29 | PASS | 条件导入产生的候选调用在 API 与 Edge 独立显示。 |
| AC-30 | PASS | 使用空目标保存动态表达式证据，页面可筛选。 |
| AC-31 | PASS | 从图节点和保存的关系计算覆盖、边数和环组数。 |
| AC-32 | PASS | 隔离 SQLite 的 0003→0004 已执行，旧项目、比较及 AST 可用。 |
| AC-33 | PASS | 图节点、边及影响结果在独立 SQLite 写入并可查询。 |
| AC-34 | PASS | 单测重建图，真实重启后图算法和历史可用。 |
| AC-35 | PASS | 测试创建、列表、图、过滤、详情、重跑和删除。 |
| AC-36 | PASS | 测试节点影响、变更影响、路径、历史和 404 边界。 |
| AC-37 | PASS | Edge 实际渲染 ECharts 图，验证模块、函数及关系筛选。 |
| AC-38 | PASS | Edge 选择节点、展开文件内符号与查看使用方。 |
| AC-39 | PASS | Edge 查看真实导入边及源码证据。 |
| AC-40 | PASS | Edge 显示直接、传递、候选及深度。 |
| AC-41 | PASS | Edge 显示模块循环、符号循环和导入证据。 |
| AC-42 | PASS | 从 AST 页创建依赖分析，并经 Git 比较返回已保存图。 |
| AC-43 | PASS | 工作台显示实存 1 条依赖分析和 1 组模块循环导入。 |
| AC-44 | PASS | 小上限触发图截断，图 API 验证分页。 |
| AC-45 | PASS | 深度限制和等长路径数量截断通过测试。 |
| AC-46 | PASS | 含有顶层执行哨兵的历史模块未生成执行文件和导入缓存。 |
| AC-47 | PASS | 仓库提交、暂存区、工作区哈希和状态前后相同。 |
| AC-48 | PASS | 79 项后端测试通过。 |
| AC-49 | PASS | Ruff 检查和格式校验通过。 |
| AC-50 | PASS | 41 项前端测试通过。 |
| AC-51 | PASS | Vite 生产构建通过。 |
| AC-52 | PASS | 真实 Edge、Vite、FastAPI、SQLite 和临时 Git 完整联调通过。 |
| AC-53 | PASS | 更新 README、数据库设计及依赖分析设计。 |
| AC-54 | PASS | 生成当前验收总结及逐项验证依据。 |

## 限制和后续

- 符号、调用和继承覆盖依赖 Phase 05 缓存。动态对象类型、重绑、描述符与完整 MRO 超出当前词法分析能力。
- 默认每侧 10,000 节点、50,000 证据边；历史树输出限制 8 MiB，符号 JSON 每侧限制 32 MiB。影响和路径受深度、条数与分页限制。资源边界有自动化用例。大型真实仓库压力基准未执行。
- 迁移在独立 SQLite 验证。正式库迁移由操作者选定数据库并在备份后执行。
- 下一阶段可用固定快照、Git 路径及源码行作为后续知识来源关联键，保留分析覆盖和依赖置信度。
