# AgentGuard V1.0 · Phase 05 开发与验收总结

验收日期为 2026-11-30。目标是从已保存的 Git 比较读取 Python 历史快照，提取并比较代码结构，持久化证据，并在前端查看变化及对应 Diff 行。

## 前置阶段

| 阶段 | 实际检查 |
| --- | --- |
| 01 | 检查 FastAPI 启动、统一配置、健康检查、SQLite 与异常处理，后端回归通过。 |
| 02 | 检查现有 Vue 路由、Pinia、Axios 和 Vite 代理，前端回归、构建及浏览器健康检查通过。 |
| 03 | 检查项目注册、状态查询、删除和 SQLite 迁移，后端回归及浏览器注册通过。 |
| 04 | 检查提交、父提交、自定义比较、已保存 Diff 及 Hunk 结构，后端回归及浏览器父提交路径通过。 |

前四期已有验收记录。Phase 04 基线为后端 56 项、前端 34 项。已有 Starlette TestClient 对 httpx 的弃用提示。Phase 05 复用现有 Git 只读执行与 Diff 解析，并在 API 路由、工作台和比较详情接入结构分析。已有迁移测试的预期 head 随新迁移更新。

## 交付与文件

| 文件或目录 | 职责 |
| --- | --- |
| `backend/app/analyzer/types.py`、`registry.py` | 符号与资源限制的数据结构、分析器协议、文件类型分派。 |
| `backend/app/analyzer/source_loader.py`、`python_ast.py` | 历史 Blob 校验与解码、AST 提取及结构指纹。 |
| `backend/app/analyzer/comparator.py`、`change_mapper.py`、`analysis.py` | 匹配符号、生成结构变化、关联 Diff 证据及分析单文件版本对。 |
| `backend/app/analyzer/isolation.py`、`worker.py` | 有界 JSON 协议、独立子进程解析和超时清理。 |
| `backend/app/core/config.py` | 集中读取 AST 资源限制。 |
| `backend/app/models/structure.py`、`models/__init__.py`、`backend/alembic/versions/0003_structure_analysis.py` | 三张新表、ORM 注册、增量迁移。 |
| `backend/app/schemas/structure.py`、`repositories/structure_repository.py`、`services/structure_service.py` | 输入校验、归属检查、持久化和分析流程。 |
| `backend/app/api/structures.py`、`api/router.py` | 结构分析 HTTP 接口和注册。 |
| `backend/tests/structure_fixture.py`、`test_structure_analysis.py` | 临时 Git 用例、分析器单测、真实 SQLite 和 API 测试。 |
| `backend/tests/test_projects.py`、`test_git_analysis.py` | 延续项目和 Git 比较迁移及回归验证。 |
| `frontend/src/api/structures.js`、`stores/structures.js`、`utils/structure.js` | 请求封装、旧请求取消、符号树组装。 |
| `frontend/src/components/structure/`、`views/structures/StructureAnalysis.vue` | 符号树、签名、成员与证据、比较入口及最近分析。 |
| `frontend/src/views/changes/ChangeDetail.vue`、`components/diff/DiffViewer.vue`、`views/dashboard/Dashboard.vue`、`router/index.js`、`assets/styles/` | 比较和工作台集成、证据定位、路由及界面样式。 |
| `frontend/tests/structures.test.js`、`structure-browser.mjs` | 状态及渲染测试、Edge 端到端验收。 |
| `README.md`、`docs/architecture/database-design.md`、`docs/architecture/static-analysis-design.md` | 启动、迁移、接口、使用方法及实现说明。 |

本期新增第三方依赖为 0。沿用虚拟环境与前端锁定依赖。实际验证使用 Python 3.11.0、Git for Windows 2.47.1、Node.js 24.8.0、npm 11.14.0、pytest 9.2.0、Vitest 5.1.2、Vite 8.4.0 和 Playwright Core 1.65.1。

## 核心实现与数据

历史读取用固定提交 SHA、相应版本的路径与 Blob ID，验证 Git 对象类型、文件模式与大小。编码遵循 Python BOM 和编码声明规则。目标文本只作为 AST 输入。解析结果包含词法作用域、变量、类、成员、参数类型和默认值、继承、导入、调用表达式及位置。稳定符号键区分作用域和同名定义，规范化 AST 指纹支持结构、函数体与签名比较。匹配规则、置信度及歧义随变化记录保存。

新增行映射目标范围，删除行映射基准范围，同时保留上层符号证据。缺失或失败的一侧用未知比较表示。后端限制输入字节、文件数、节点、深度、输出、并发和时长，并清理超时子进程。UI 在 POST 等待期间显示执行状态，保存完成、部分完成或失败记录。

SQLite 增量修订为 `0003_structure_analysis`。它保留 Phase 03 项目与 Phase 04 Git 比较数据。

| 表 | 存储与索引 |
| --- | --- |
| `structure_analyses` | 比较外键、执行状态、算法与解析器版本、统计、文件结果及时间。按比较 ID 与创建时间、全局创建时间建索引。 |
| `code_symbols` | 固定版本符号与提取记录。项目、提交 SHA、符号键、分析器版本、解析器版本组成唯一键。按项目、提交与文件建索引。 |
| `symbol_changes` | 门类、变更细节、证据、匹配信息和新旧符号引用。按分析与文件、文件及符号外键建索引。 |

分析、快照写入与变化在同一事务内保存。分析或比较删除会清除关联的变化记录。共享符号快照在项目删除时清理。[静态分析设计](../architecture/static-analysis-design.md) · [数据库设计](../architecture/database-design.md)

## API 与前端

默认前缀为 `/api/v1`。列表使用 `items`、`total`、`page`、`page_size`。路径 ID、分页、文件状态及查询参数由 Pydantic 校验。

| 方法与路径 | 输入及结果 |
| --- | --- |
| POST `/comparisons/{id}/structure-analyses` | 比较 ID，返回 201 及分析摘要。 |
| GET `/comparisons/{id}/structure-availability` | 比较 ID，返回准备状态和可分析文件数。 |
| GET `/comparisons/{id}/structure-analyses`、`/structure-analyses` | 比较内历史或全局最近记录，返回分页摘要。 |
| GET `/structure-analyses/{id}` | 固定版本、项目、比较、状态、参数、统计和时间。 |
| GET `/structure-analyses/{id}/files`、`/files/{file_id}` | 列表可按路径与状态筛选。文件详情包含新旧路径、两侧状态、诊断和警告。 |
| GET `/structure-analyses/{id}/symbols`、`/symbols/{symbol_id}` | 列表可按版本侧和文件筛选。详情包含签名、位置和提取记录。 |
| GET `/structure-analyses/{id}/changes`、`/changes/{change_id}` | 变更类型、符号类型和名称筛选。详情包含两侧符号、变化与行级证据。 |
| GET `/structure-analyses/{id}/imports`、`/calls` | 可按文件、版本侧分页读取导入和调用记录。 |
| DELETE `/structure-analyses/{id}` | 删除分析记录，返回 204。 |

`/structures/:analysisId` 包含文件状态、可折叠符号树、搜索筛选和符号详情。签名对照呈现参数、注解、默认值、顺序及返回类型变化。比较详情提供新建、历史与当前文件入口。结构证据链接可回到指定 Diff 行。工作台显示真实的最近记录和变更符号数量。

## 实际验证

| 检查 | 结果 |
| --- | --- |
| 后端 pytest | 74 项通过，失败 0，跳过 0。保留 1 条已有 Starlette/httpx 弃用提示。 |
| Ruff | 代码检查及 65 个文件的格式检查均通过。 |
| 前端 Vitest | 6 个测试文件，38 项通过，失败 0，跳过 0。 |
| Vite | 生产构建成功。 |
| 依赖 | Python `pip check` 通过，复用已安装的前端锁定依赖。 |
| SQLite | 独立数据库从 0002 升到 0003，`alembic current` 显示 0003 head，`check` 无待生成的迁移。自动化测试确认历史项目与比较记录保留。 |
| Edge | 临时 Git 项目注册、提交历史、父提交比较、真实 Diff、结构分析、文件和符号筛选、折叠、方法签名、类成员、导入、调用点和 Diff 行往返通过。重启 FastAPI 后从工作台重新打开同一分析，仍能查看结果。 |
| 浏览器回归 | 既有健康状态、超时、请求恢复、路由和窄屏检查通过。 |
| 静态安全 | 临时仓库的 HEAD、暂存区哈希、工作区文件哈希和 porcelain 状态前后相同。目标模块包含执行哨兵，验收后无哨兵文件或 `__pycache__`。 |

在项目目录运行 `git diff --check` 和 dotenv 文件检查。后端从 `backend/` 通过 `.venv\Scripts\python.exe` 运行 `-m pip check`、`-m pytest -v`、`-m ruff check .`、`-m ruff format --check .`、`-m alembic upgrade 0002_git_history`、`-m alembic upgrade head`、`-m alembic current`、`-m alembic check`。在 `frontend/` 运行 `npm.cmd test`、`npm.cmd run build`、`node tests/structure-browser.mjs create` 和重启后的 `node tests/structure-browser.mjs after-restart`。临时服务使用 18105 和 15185 端口，数据库路径由进程环境变量指定。

## 逐项验收

| 编号 | 状态 | 验证依据 |
| --- | --- | --- |
| AC-01 | PASS | 检查 Phase 01 至 04 代码、验收记录和原有回归测试。 |
| AC-02 | PASS | 通过独立 Analyzer 协议、注册表和 worker 路径执行测试。 |
| AC-03 | PASS | 固定版本读取两个不同历史内容，工作区另有未提交修改。 |
| AC-04 | PASS | UTF-8 BOM、Latin-1 编码声明和非法编码均有测试。 |
| AC-05 | PASS | 正常文件、空文件、仅注释文件均可解析。 |
| AC-06 | PASS | 语法错误返回 `AST_PARSE_FAILED` 并附行号。 |
| AC-07 | PASS | 提取普通函数并比较变更。 |
| AC-08 | PASS | 识别异步函数、异步方法和同步转异步。 |
| AC-09 | PASS | 提取普通类并比较类结构。 |
| AC-10 | PASS | 测试实例、静态、类方法和属性方法。 |
| AC-11 | PASS | 测试嵌套函数与嵌套类的父作用域。 |
| AC-12 | PASS | 测试条件分支的同名定义和独立符号键。 |
| AC-13 | PASS | 测试各类参数、默认值与顺序。 |
| AC-14 | PASS | 验证参数注解及返回注解提取与比较。 |
| AC-15 | PASS | 验证装饰器提取、变化与未解析方法种类。 |
| AC-16 | PASS | 验证基类记录与变化。 |
| AC-17 | PASS | 验证普通、相对、别名、通配与条件导入。 |
| AC-18 | PASS | 验证调用表达式、关键字和动态参数展开。 |
| AC-19 | PASS | 动态调用记录 `unresolved`。 |
| AC-20 | PASS | 空白、位置及普通注释变化保持对应结构指纹。 |
| AC-21 | PASS | 验证新增函数和方法及空基准。 |
| AC-22 | PASS | 验证删除符号和删除文件历史 Blob。 |
| AC-23 | PASS | 验证同名函数和方法的结构修改。 |
| AC-24 | PASS | 验证新增、删除参数及注解、默认值、顺序变化。 |
| AC-25 | PASS | 验证函数体指纹变化和函数体标签。 |
| AC-26 | PASS | 验证类的新增、删除及成员变化。 |
| AC-27 | PASS | 验证导入增删，并在 Edge 中显示新增导入。 |
| AC-28 | PASS | 验证调用点增删，并在 Edge 中显示新增调用。 |
| AC-29 | PASS | 测试 Git 重命名路径与唯一签名和函数体匹配候选。 |
| AC-30 | PASS | 格式及普通注释变更未计为结构修改。 |
| AC-31 | PASS | 单测校验新旧行号及父节点，Edge 验证目标行跳转。 |
| AC-32 | PASS | 二进制和非 Python 文件标记不支持，界面可筛选。 |
| AC-33 | PASS | 单侧语法失败得到部分结果，符号状态为未知。 |
| AC-34 | PASS | 0002 到 0003 后保留既有项目和 Git 比较记录。 |
| AC-35 | PASS | API 验证事务结果、缓存复用及级联，重启后仍可查询。 |
| AC-36 | PASS | 通过真实 HTTP 和 SQLite 验证创建、详情、列表；测试分页、404、422 和删除。 |
| AC-37 | PASS | Edge 显示模块、类与方法，验证折叠、展开及过滤。 |
| AC-38 | PASS | Edge 显示两个签名和新增必填参数，Vitest 校验删参与注解呈现。 |
| AC-39 | PASS | Edge 显示范围、匹配、函数体变化、成员、导入、调用和证据。 |
| AC-40 | PASS | Edge 通过 Git 比较创建分析、查看历史、进入当前文件并返回 Diff。 |
| AC-41 | PASS | 文件大小、AST 节点、深度、记录数超限行为可验证。 |
| AC-42 | PASS | 真实解析子进程在极短期限后退出，测试验证已回收。 |
| AC-43 | PASS | 真实联调后无执行哨兵文件和导入缓存。 |
| AC-44 | PASS | 临时仓库的 HEAD、index 和工作区快照相同。 |
| AC-45 | PASS | 后端 pytest 全部通过。 |
| AC-46 | PASS | Ruff check 与 format check 通过。 |
| AC-47 | PASS | Vitest 全部通过，真实浏览器覆盖界面筛选和导航。 |
| AC-48 | PASS | Vite 生产构建成功。 |
| AC-49 | PASS | Edge 完整交互流程和重启持久化验证通过。 |
| AC-50 | PASS | 不依赖 HTTP 或数据库的分析、比较和证据映射可复用。 |
| AC-51 | PASS | 仓库配置检查及执行记录确认仅使用进程环境变量。 |
| AC-52 | PASS | 更新 README、数据库设计，新增静态分析设计。 |
| AC-53 | PASS | 验收总结保存于本文件。 |
| AC-54 | PASS | 本期代码范围为 Python 结构分析，Phase 06 与 Agent 仍待开发。 |

## 已知限制与后续接入

- Python 语法支持由所用解释器决定。验收使用 CPython 3.11。`.py` 与 `.pyi` 提供结构分析。
- 词法导入和调用表达式保留静态证据。动态目标无法仅由这些记录确定。同名多定义和重命名候选可能保持未知或候选状态。
- 大型文件、超时或证据截断会产生诊断。边界值和超时清理已有测试，未执行大仓库压力基准。
- 分析请求同步等待、由工作线程及独立进程完成。运行中状态在提交界面显示，SQLite 保存终态。
- 迁移在隔离 SQLite 上执行并验证。正式数据库的迁移需以其备份和目标配置单独执行。
- 下一阶段可复用固定快照中的模块、符号键、静态导入、调用表达式及继承记录，解析依赖时需保留未知目标。
