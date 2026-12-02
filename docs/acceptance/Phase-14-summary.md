# AgentGuard V1.0 Phase 14 验收总结

验收日期为 2026-12-02。任务书的 97 项验收结果合计 **95 PASS、2 BLOCKED**。

## 前置检查

逐期检查 Phase 01–13 的验收记录，以及项目、Git、AST、依赖、知识库、模型、工作流、风险、审批、静态修复、任务和 SSE 的工程入口。既有后端和前端全量测试随本期回归。复用前期已保存的真实业务数据做 Windows 实际联调，新增报告生成和导出沿用既有队列。原模型评分和历史审批绑定通过来源适配读取。

## 报告及用户操作

报告目录支持代码变更、依赖影响、风险评估、独立测试计划、独立测试状态、修复验证和综合分析七种类型。用户从项目概览或报告中心选择项目、比较及可见来源，提交任务后查看进度。历史查看器按报告 ID 固定项目、比较、提交、来源、完整度和版本。支持浏览历史、读取证据、打开来源记录以及下载 JSON、Markdown 和离线 HTML。

每次生成产生独立目录版本。规范 JSON、内容 SHA-256、报告 ID、来源和任务关联保存在 SQLite。产物保留独立摘要和渲染版本，使用受控文件名和原子写入。权限、比较边界和格式均由后端校验。已保存报告、审批及风险原接口继续可用。

## 统计、可视化与导航

全局与项目概览使用可见项目和实际数据库记录，展示比较、风险等级及趋势、测试和治理状态、近期活动。风险分布按评估或发现计数，风险趋势采用 UTC 每日实际分数均值。测试通过率分母为通过、失败和错误，跳过及未执行独立计数。缺少执行与代码覆盖证据时保留空值。

可视化包含风险类别与等级、趋势和文件排行、依赖图及路径高亮、证据关系及定位、运行时工作流拓扑和实际事件、测试状态、修复前后评分。前端新入口为 `/reports`、`/testing`、`/projects/:id/dashboard`，原工作台包含全局概览。Pinia 共享项目和比较，侧边栏通过 URL 将范围带入分析、计划和报告。打开历史 URL 可按原报告取数。已有文件与提交证据可定位到对应 Diff，保留来源提供的行号。

## 文件和配置

| 项目 | 新增或修改位置 |
| --- | --- |
| 后端报告及统计 | 新增 `backend/app/reports/{schemas,adapters,service,statistics}.py`、`app/api/reports.py`、`app/models/report.py` |
| 迁移与接入 | 新增 `backend/alembic/versions/0012_reports_persist_unified_reports.py`；更新 API 路由、应用生命周期、Settings、模型注册、任务 handler、任务存储和调度 |
| 前端 | 新增 `frontend/src/components/reports/`、`views/reports/ReportCenter.vue`、`stores/reportContext.js`。更新路由、导航、工作台、项目详情及审批请求封装。复用 `StatusTag.vue` 于报告、Git、AST、依赖、任务、工作流和治理详情 |
| 测试 | 新增 `backend/tests/test_reports.py`、`frontend/tests/reports.test.js`、`frontend/tests/reports-browser.mjs`；扩展修复集成及迁移断言 |
| 文档 | 新增任务书、实施计划、统一报告、可视化、统计、导航、API 文档及两份验收文档；更新 README、数据库及相关业务架构索引 |

本期复用既有 FastAPI、SQLAlchemy、Alembic、ECharts、Vitest 和 Playwright Core，未新增直接依赖。运行配置由集中 Settings 读取 Windows 环境变量。产物目录默认 `data/reports`，最大产物默认 20 MiB，报告任务默认并发 2 和超时 120 秒。默认统计范围 30 天，最长 365 天。完整接口见 [报告 API](../architecture/report-api.md)。

## 实际验证

| 操作 | 结果 |
| --- | --- |
| `python -m alembic upgrade head`、`current`、`check` | 正式库位于 `0012_reports`，模型无待生成迁移；隔离副本完成 `0011_tasks → 0012_reports → 0011_tasks → 0012_reports`，四条不可变触发器及 SQLite `quick_check` 检查通过 |
| `python -m pytest --cov=app --cov-report=term -q` | 152 项通过，后端覆盖率 87% |
| `python -m pytest tests/test_reports.py tests/test_remediation.py -q` | 最后一次后端功能改动后重测，6 项通过 |
| `python -m ruff check`、`python -m ruff format --check` | 通过，161 个文件符合格式 |
| `npm test`、`npm run build` | Vitest 14 个文件、58 项通过，生产构建成功 |
| `node tests/reports-browser.mjs <本地验收配置> <截图路径>` | Edge、Vite、Uvicorn 和独立 SQLite 实测。综合报告从浏览器提交，六个独立类型由真实服务生成。核对工作流、依赖路径、版本、双评分图、HTML 下载、概览、加载和异常提示。证据链接打开对应 Diff，项目和比较自动进入 Agent 与测试计划表单 |

浏览器样本来自 Phase 13 的真实历史比较、分析、模型和测试计划记录，以及 Phase 12 同项目、同比较、同提交的静态修复复评记录。Phase 14 报告构建本身无外部模型请求。测试环境对前序样本使用数据库副本。被分析项目的执行结果标记为 `NOT_RUN`，测试验证不改变原始 Git 工作区或历史。

## 逐项验收

| 编号 | 验收项 | 状态 | 实际证据 |
| --- | --- | --- | --- |
| AC-01 | 前十三期工程检查 | PASS | 逐项检查 Phase 01–13 验收文件、入口代码和迁移；前序套件随本期重跑。 |
| AC-02 | UnifiedReportService | PASS | Edge 和 Uvicorn 由任务构建综合报告，服务固化快照与来源。 |
| AC-03 | ReportRegistry | PASS | 类型、来源选择、登记和历史均已由实际 API 读取。 |
| AC-04 | ReportMetadata | PASS | pytest 比对报告版本、项目、比较、目标提交、完整度和快照。 |
| AC-05 | ReportType | PASS | 实际生成六种报告，修复验证在后端集成测试生成第七种。 |
| AC-06 | Report Data Adapter | PASS | 独立与综合报告从同一来源适配层生成，领域证据按来源校验。 |
| AC-07 | Git Report Adapter | PASS | 真实历史比较生成独立 Git 报告。 |
| AC-08 | AST Report Adapter | PASS | 真实 AST 数据随变更报告生成，原始结构记录可定位。 |
| AC-09 | Dependency Report Adapter | PASS | 真实依赖分析生成独立依赖报告，Edge 查看同源依赖图。 |
| AC-10 | Risk Report Adapter | PASS | 已保存风险报告单独生成；pytest 比对来源分数。 |
| AC-11 | Test Report Adapter | PASS | 独立计划及测试状态报告由真实计划行生成。 |
| AC-12 | Approval Report Adapter | PASS | pytest 验证审批 ID、原风险报告 ID 和绑定摘要。 |
| AC-13 | Remediation Report Adapter | PASS | 修复集成测试将原静态修复报告接入统一报告。 |
| AC-14 | Code Change Analysis Report | PASS | 实时 API 生成历史代码变更报告并检查 Git 与 AST 章节。 |
| AC-15 | Dependency Impact Report | PASS | 实时 API 生成独立依赖影响报告并检查来源 ID。 |
| AC-16 | Risk Assessment Report Integration | PASS | 实时 API 生成单独风险报告，综合快照保留原风险评分。 |
| AC-17 | Test Plan Report | PASS | 实时 API 生成独立计划报告，检查真实计划 ID。 |
| AC-18 | P0～P3 测试优先级 | PASS | 既有任务规则产出 P0–P3，报告逐项保存原优先级并展示；联调样本只包含其实际命中的等级。 |
| AC-19 | 独立测试结果报告 | PASS | Edge 从独立测试入口生成状态报告，原执行 ID 为空并明确标为未执行。 |
| AC-20 | 测试来源分类 | PASS | 计划区分已有测试与风险导出的建议项，报告逐项展示来源字段。 |
| AC-21 | 测试状态准确性 | PASS | Edge 显示 NOT_RUN，pytest 断言没有执行 ID、没有实际结果。 |
| AC-22 | 测试通过率计算 | PASS | pytest 验证错误进入分母、跳过不进入分母，纯未执行返回 null。 |
| AC-23 | 未执行测试区分 | PASS | 测试状态图显示未执行，项目概览的通过率留空。 |
| AC-24 | Remediation Verification Report | PASS | 修复后端集成测试生成独立验证报告并核对原修复证据。 |
| AC-25 | Comprehensive Analysis Report | PASS | Edge 选择真实风险与计划生成综合报告。 |
| AC-26 | Report Completeness | PASS | pytest 验证无执行数据或可选来源时明确标为部分覆盖或缺失。 |
| AC-27 | Report Version Management | PASS | pytest 生成 v1 和 v2 并重读 v1，Edge 切换已有版本。 |
| AC-28 | Report Hash | PASS | pytest 拒绝更改快照，篡改产物下载返回 409。 |
| AC-29 | Report Storage | PASS | SQLite 迁移检查报告表、导出表与四条不可变触发器。 |
| AC-30 | JSON Export | PASS | pytest 下载 JSON 并与目录规范快照逐项比较。 |
| AC-31 | Markdown Export | PASS | pytest 下载 Markdown 并验证真实 NOT_RUN 内容。 |
| AC-32 | HTML Export | PASS | Edge 下载离线 HTML，pytest 验证报告内容和安全头。 |
| AC-33 | 多格式内容一致性 | PASS | pytest 从同一版本生成三种产物，核对内容及产物目录。 |
| AC-34 | Report Download | PASS | Edge 接收到命名 HTML 附件；授权隔离及格式限制已测试。 |
| AC-35 | Report Center | PASS | Edge 从报告中心登录、选来源及进入查看器。 |
| AC-36 | Report Viewer | PASS | Edge 显示章节、真实提交、来源、缺失状态和操作入口。 |
| AC-37 | Report Search | PASS | pytest 验证来源关键字搜索；Edge 验证无匹配提示。 |
| AC-38 | Report Filtering | PASS | 持久化目录因类型、项目和比较约束查询；独立测试入口从计划筛选开始。 |
| AC-39 | Report History | PASS | pytest 验证同一来源历史版本均可读取，Edge 切换版本。 |
| AC-40 | Report Version UI | PASS | Edge 在版本下拉菜单双向切换，核对 URL。 |
| AC-41 | Unified Statistics Service | PASS | 统计来源是 SQLite 业务记录并沿用原访问规则，真实概览已加载。 |
| AC-42 | Project Statistics | PASS | Edge 打开项目概览，pytest 验证项目比较计数。 |
| AC-43 | Risk Statistics | PASS | pytest 对照原风险分数，Edge 显示对应分布与趋势。 |
| AC-44 | Test Statistics | PASS | pytest 验证计划状态和通过率缺失，Edge 显示未执行。 |
| AC-45 | Agent Statistics | PASS | 已保存工作流状态按所有者聚合，概览加载真实工作流统计。 |
| AC-46 | Approval Statistics | PASS | 项目概览查询按角色限定审批状态，审批夹具与报告测试通过。 |
| AC-47 | Remediation Statistics | PASS | 按修复记录状态聚合，原修复与统一报告的集成回归通过。 |
| AC-48 | Task Statistics Integration | PASS | 实际报告任务在 Phase 13 队列执行，项目概览读取同源任务状态。 |
| AC-49 | Global Dashboard | PASS | Edge 在全局工作台加载真实风险评分趋势。 |
| AC-50 | Project Dashboard | PASS | Edge 从报告进入实际项目概览，查看风险趋势和测试通过率。 |
| AC-51 | Risk Severity Chart | PASS | Edge 在项目概览等待风险等级图渲染。 |
| AC-52 | Risk Category Chart | PASS | 风险查看器读取持久化类别计数并渲染；Edge 展开风险章节。 |
| AC-53 | Risk Trend Chart | PASS | Edge 在全局、项目概览检查风险趋势图。 |
| AC-54 | Risk Score Card | PASS | pytest 对照原始评分，Edge 加载项目和风险章节评分。 |
| AC-55 | File Risk Ranking | PASS | 风险报告列出持久化受影响文件排行，Edge 打开真实风险章节。 |
| AC-56 | Dependency Graph | PASS | Edge 等待已保存依赖数据绘制关系图。 |
| AC-57 | Dependency Path Highlight | PASS | Edge 从真实边选择起终点并验证高亮提示。 |
| AC-58 | Evidence Graph | PASS | Edge 打开风险章节并等待实际证据关系图。 |
| AC-59 | Evidence Navigation | PASS | Edge 点击实际风险证据并打开历史 Git 比较中的对应文件差异。链接沿用来源提供的提交与行号。 |
| AC-60 | Agent Workflow Visualization | PASS | Edge 验证实时注册拓扑、已走节点及持久化事件时间线；原工作流入口保留检查点与恢复记录。 |
| AC-61 | Test Result Visualization | PASS | Edge 在独立测试状态报告等待状态图，并看到无通过率。 |
| AC-62 | Remediation Comparison Chart | PASS | 用前序静态修复复评的原始双评分生成独立报告，Edge 验证修复前后评分图。 |
| AC-63 | Global Project Context | PASS | Pinia 测试确认切换项目清除旧比较。Edge 验证历史 URL 恢复，以及 Git 比较通过全局导航带入 Agent 和测试计划。 |
| AC-64 | Commit Context | PASS | 快照固定比较及提交，重开报表 URL 可恢复历史，pytest 拒绝相同目标提交但不同比较的来源。 |
| AC-65 | Cross-page Navigation | PASS | Edge 由报告跳转项目概览，并从发现定位到证据；章节支持原始记录入口。 |
| AC-66 | Unified Layout | PASS | 报告与项目概览接入既有 MainLayout 和统一报告样式，Edge 导航联调通过。 |
| AC-67 | Unified Status Components | PASS | Git、AST、依赖、Agent、风险、审批、修复、任务和报告复用共享状态标签，各领域仍可提供自己的状态文案。 |
| AC-68 | Loading State | PASS | Edge 暂缓真实列表 HTTP 请求并断言加载提示，放行后收到 200。 |
| AC-69 | Empty State | PASS | Edge 搜索无匹配来源显示空状态。 |
| AC-70 | Error State | PASS | Edge 访问无效报告 ID 显示受控错误提示。 |
| AC-71 | ECharts Lifecycle Management | PASS | Edge 在同一查看器切换章节、版本及路由后再次挂载图表，组件负责更新、尺寸变化和销毁。 |
| AC-72 | Report API | PASS | FastAPI 生成、内容、历史、产物与下载在集成和实际联调中调用。 |
| AC-73 | Dashboard API | PASS | Edge 从真实全局和项目概览 API 读取统计。 |
| AC-74 | Statistics API | PASS | 真实概览服务按可见范围聚合，pytest 校验主要指标与跨项目权限；统计指标路由复用同一服务。 |
| AC-75 | Database Migration | PASS | 正式 SQLite 升至 0012_reports；副本完成 0011 到 0012 往返，quick_check 为 ok。 |
| AC-76 | Task Integration | PASS | 实际任务返回 202，任务最终保存报告并可读取。 |
| AC-77 | SSE Integration | PASS | Phase 13 SSE 回归覆盖事件持久化和恢复，Edge 通过既有任务订阅及状态回读完成报告显示。 |
| AC-78 | Report Permission Validation | PASS | pytest 验证不同所有者和跨项目身份无法读取快照。 |
| AC-79 | Report Download Security | PASS | pytest 验证非法格式返回 422，篡改产物返回 409。 |
| AC-80 | HTML Injection Protection | PASS | pytest 验证恶意内容转义、CSP 和下载安全头。 |
| AC-81 | Report Version Integrity | PASS | pytest 验证历史读回不变及 SQLite 拒绝原地更新。 |
| AC-82 | Cross-project Statistics Protection | PASS | pytest 验证跨项目概览访问返回 403，聚合限制在可见项目。 |
| AC-83 | 原始十四项功能需求检查 | BLOCKED | 未发现独立原始软件说明书，矩阵按 Phase 14 第 46 节核对十四项。 |
| AC-84 | 独立测试计划与报告完整性 | PASS | 独立计划与独立状态报告均由真实计划生成，并显示缺失运行证据。 |
| AC-85 | Backend Unit Tests | PASS | pytest 对通过率边界、导出转义等运行断言。 |
| AC-86 | Backend Integration Tests | PASS | pytest 验证权限、跨比较、三种导出、双版本和修复适配。 |
| AC-87 | Frontend Tests | PASS | Vitest 14 个文件、58 项通过，覆盖依赖路径、缺失值和项目上下文切换。 |
| AC-88 | Ruff Check | PASS | Ruff check 和 format --check 通过，161 个文件格式合规。 |
| AC-89 | Frontend Build | PASS | Vite 生产构建成功。 |
| AC-90 | Dashboard Real Integration | PASS | Edge 使用独立 SQLite 实际资料展示全局和项目仪表盘。 |
| AC-91 | Report Real Integration | PASS | Edge 创建综合报告，实际 API 生成变更、依赖、风险、测试计划报告。 |
| AC-92 | Test Report Real Integration | BLOCKED | 独立报告的 NOT_RUN 实际联调通过；当前没有隔离执行记录，无法验收真实动态结果、失败详情和环境。 |
| AC-93 | Visualization Real Integration | PASS | Edge 验证依赖路径、证据、风险趋势和测试状态图。 |
| AC-94 | Browser End-to-End Test | PASS | Edge 执行授权登录、生成、查看、版本切换、HTML 下载、概览及异常流程。 |
| AC-95 | 前十三期功能回归测试 | PASS | pytest 与 Vitest 全套通过；本期从已有模型快照联调，未重调外部模型。 |
| AC-96 | Documentation Update | PASS | 交付报告、统计、可视化、导航、API 及数据库文档，并索引原模块。 |
| AC-97 | Phase 14 Summary | PASS | 本文件列出 AC-01 至 AC-97，并链接需求覆盖矩阵。 |

## 需求覆盖和剩余事项

[十四项原始需求覆盖矩阵](requirement-coverage-matrix.md) 以任务书第 46 节列出的功能为参照。完整原始说明书需要另行核对。当前业务范围保留静态验证，测试报告可以显示实际计划与未执行状态，真实运行结果、覆盖率及失败环境仍缺少来源。

后续可在获得原始说明书后逐条追溯需求。未有历史行号、文件已截断或证据来源没有对应 Diff 文件时，可从报告查看证据和打开原始记录。动态执行需符合项目既有授权和隔离条件。本次开发止于 Phase 14。
