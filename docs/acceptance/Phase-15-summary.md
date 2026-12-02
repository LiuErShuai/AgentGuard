# AgentGuard V1.0 Phase 15 验收总结

验收日期为 2026-12-02。已完成 Windows 本地可靠性与安全加固、数据库恢复演练、真实静态业务联调和质量回归。验收合计 **86 PASS、1 FAIL、9 BLOCKED、9 NOT RUN**。

## 工程变更

- 新增 ASGI 写请求上限，按实际累计正文大小拦截。限制通过 Settings 配置，超限返回 HTTP 413。CORS 校验限定明确来源。
- 应用日志脱敏已配置模型凭据及常见认证字段，普通异常日志记录类别。增加核心就绪和依赖健康 API，保留原存活与数据库接口。
- 增加 SQLite 备份恢复 CLI。快照带 SHA-256 与 Alembic 修订，恢复在验证后发布到新文件。
- 报告列表、版本及元数据避免读取完整快照。正文和下载依旧沿用快照与产物验签。
- 已交付系统清点、配置索引、备份、监控和排障文档。无新增依赖，数据库迁移头保持 `0012_reports`。

## 实际运行

| 命令或方法 | 结果 |
| --- | --- |
| `python -m pytest --cov=app --cov-report=term -q` | 156 项通过，后端覆盖率 87% |
| `python -m ruff check .`、`python -m ruff format --check .`、`python -m pip check` | 通过 |
| `npm test`、`npm run build` | 58 项通过，生产构建成功 |
| 独立库执行 Alembic upgrade、current、check | 空库升至 `0012_reports`，模型与迁移一致 |
| SQLite CLI create 与 restore | 历史任务、证据、报告和 11 份导出保留并校验 |
| Uvicorn localhost HTTP、Vite 与 Edge | 建立真实 Git 比较、AST 与依赖图，生成独立测试计划、变更和依赖报告，导出三种格式。SSE 从已见游标重放，服务重启后任务和报告仍可读取。Edge 验证加载、空数据、错误和刷新 |
| 真实本地性能 | 每接口四并发共 120 次。另测 121 文件大 Diff 和 100 节点图分页 |

报告测试读到了真实的 `NOT_RUN` 状态。审批、风险、工作流与模型异常在现有自动化回归中覆盖，外部模型集成和动态测试的本轮状态见逐项验收。

## 明确限制

当前 Windows 本地方式支持静态修复验证。动态执行、真实覆盖率、命令运行超时及输出限额无法验收。项目、Git 和部分静态接口仍依赖回环单用户边界，无法宣称它们具备多用户项目级权限隔离。原始独立说明书缺失，需求追溯依据为已有 Phase 14 矩阵和本阶段任务书。

性能测量保留实际结果和波动。已核对的代码改动减少目录字段投影，未将其表述为整体响应时间提升。完整敏感审计、Windows 链接专项、长时间资源回收与实时模型重跑仍需专门验收。

[安全检查](Phase-15-security-report.md) · [性能报告](Phase-15-performance-report.md) · [恢复验证](Phase-15-recovery-test.md) · [需求审计](Phase-15-requirement-audit.md)

## AC-01 至 AC-105

| 编号 | 验收项 | 状态 | 方法、实际证据和剩余范围 |
| --- | --- | --- | --- |
| AC-01 | 前十四期工程完整检查 | PASS | 前十四期任务书、总结和接口清点，并运行前后端回归。 |
| AC-02 | 后端模块依赖检查 | PASS | 扫描 127 个 Python 模块、530 条静态内部引用。 |
| AC-03 | 前端组件依赖检查 | PASS | 扫描 90 个 Vue/JS 模块、262 条静态内部引用。 |
| AC-04 | 重复代码检查 | PASS | AST 检查不少于四条语句的相同函数体，未发现相同项。已复用现有目录、任务及权限服务。 |
| AC-05 | 循环依赖检查 | PASS | Python 与前端静态内部引用图未发现多节点强连通分量。 |
| AC-06 | 异步资源泄漏检查 | NOT RUN | 未运行长时间资源泄漏压力测试。启动关闭回归验证池和应用日志处理器释放。 |
| AC-07 | 异常处理检查 | PASS | test_exceptions 与数据库健康断连回归通过，生产响应不含堆栈。 |
| AC-08 | Ruff 检查通过 | PASS | Ruff 检查及格式检查通过。 |
| AC-09 | 前端构建通过 | PASS | Vite 生产构建完成。 |
| AC-10 | 身份认证检查 | PASS | 既有角色测试和实际 SSE 未认证请求证明后端验证凭据。 |
| AC-11 | 权限校验检查 | PASS | 审批与报告回归覆盖项目角色和所有者校验。 |
| AC-12 | 跨项目访问防护 | FAIL | 报告和任务跨项目限制通过，但原生项目、Git 和部分分析接口仍采用本地单用户访问模型。 |
| AC-13 | Pydantic 输入校验 | PASS | Pydantic 无效输入及格式验证的现有 Git、报告、配置测试通过。 |
| AC-14 | API 请求限制 | PASS | pytest 发送跨多个块的超限正文。服务返回 413，业务端点未接收。 |
| AC-15 | CORS 配置检查 | PASS | pytest 确认拒绝通配来源，未知来源不获准许头。 |
| AC-16 | 文件路径安全 | NOT RUN | 既有路径及资源归属测试通过；Windows Junction 和 Reparse 专项未执行。 |
| AC-17 | 任意文件下载防护 | PASS | 报告测试拒绝未知下载格式、跨所有者及篡改产物。 |
| AC-18 | 敏感信息脱敏 | PASS | 日志格式器回归确认合成凭据值实际从文件中脱敏。 |
| AC-19 | 日志安全 | PASS | 应用滚动日志与关闭清理测试通过。统一全业务审计有缺项。 |
| AC-20 | Tool Registry 检查 | PASS | 清点 20 个只读工具，既有工具登记与权限回归通过。 |
| AC-21 | Tool Arguments 验证 | PASS | test_llm 验证无效参数与参数模型约束。 |
| AC-22 | 工具权限控制 | PASS | test_llm 与 test_workflows 验证未知工具、只读登记限制与资源绑定。 |
| AC-23 | Prompt Injection 防护测试 | NOT RUN | 本轮审查数据角色与固定工具授权，未运行独立 Prompt Injection 专项。 |
| AC-24 | Agent 执行预算 | NOT RUN | 现有工具与工作流预算已核对，未执行完整的超预算压力验收。 |
| AC-25 | Agent Checkpoint | PASS | 工作流测试使用实际 SQLite 检查点文件。 |
| AC-26 | Agent Resume | PASS | 工作流恢复测试重启后从已保存节点续跑，验证规划节点不重演。 |
| AC-27 | Human-in-the-loop | PASS | 现有工作流和审批测试验证人工暂停及恢复。 |
| AC-28 | Agent 任务隔离 | PASS | 工作流所有者与证据的项目和提交绑定回归通过。 |
| AC-29 | 重复危险操作防护 | BLOCKED | 动态执行路径受本地隔离边界限制。审批/补丁重复授权的静态回归通过。 |
| AC-30 | 模型异常恢复 | PASS | 模型错误恢复、限流及结构化输出用显式测试替身做故障验证。 |
| AC-31 | Git 命令参数安全 | PASS | Git 历史服务及夹具回归覆盖参数列表和固定提交。原始 Git 样本状态、索引和文件摘要一致。 |
| AC-32 | subprocess 安全 | PASS | test_tasks 取消后确认 AST 子进程回收。静态分析入口采用受限参数。 |
| AC-33 | Shell 注入测试 | NOT RUN | 未执行独立 Shell 注入专项。 |
| AC-34 | 仓库路径校验 | PASS | test_projects 验证仓库为空、缺失、普通文件和访问错误。 |
| AC-35 | Commit 校验 | PASS | test_git_analysis 覆盖提交解析及错误范围。 |
| AC-36 | Patch 路径安全 | PASS | test_remediation 验证批准范围与补丁路径校验。 |
| AC-37 | Patch Hash 验证 | PASS | test_remediation 验证摘要绑定及篡改阻断。 |
| AC-38 | Sandbox 隔离边界检查 | BLOCKED | 当前 Windows 本地静态 Worktree 缺少可信动态执行沙箱。边界已核对。 |
| AC-39 | 未授权代码执行拦截 | PASS | 修复与任务回归证明动态测试路径保留 NOT_RUN 并经授权方案控制。 |
| AC-40 | 测试命令超时限制 | BLOCKED | 无独立的隔离测试进程可测超时。 |
| AC-41 | 测试输出限制 | BLOCKED | 无独立的隔离测试进程可测输出上限。 |
| AC-42 | SQLite 连接管理 | PASS | test_database 和恢复库实际连接与快速完整性检查通过。 |
| AC-43 | SQLAlchemy Session 管理 | PASS | test_health 验证关闭后 SQLite 池释放。 |
| AC-44 | 事务一致性 | PASS | WAL 恢复与现有 SQLite 事务测试通过。 |
| AC-45 | Alembic Migration | PASS | 独立空库完整迁移至 0012_reports，现有升级保留数据测试通过。 |
| AC-46 | 历史数据完整性 | PASS | 实际副本保留报告、审批、证据和任务行数。 |
| AC-47 | ChromaDB 一致性 | PASS | 冷副本 SQLite quick_check 通过，Chroma 健康探测成功并保留一个集合。向量相关性复验待执行。 |
| AC-48 | 报告文件完整性 | PASS | 比对 11 个恢复的历史导出文件摘要。 |
| AC-49 | 数据库备份 | PASS | CLI 对前序样本制作一致备份，WAL 专项测试通过。 |
| AC-50 | 数据库恢复 | PASS | CLI 恢复至新文件，验证哈希、外键、已有文件保护与实际应用启动。 |
| AC-51 | 历史资源关联检查 | PASS | 恢复副本快照比对任务、证据及报告计数。报告来源与提交的回归继续通过。 |
| AC-52 | 任务状态机 | PASS | test_tasks 验证正常、取消、失败和恢复状态。 |
| AC-53 | 任务幂等 | PASS | test_tasks 和报告任务回归验证提交幂等。 |
| AC-54 | 并发控制 | PASS | 现有同项目队列与依赖测试通过，真实提交多个报告。 |
| AC-55 | 任务取消 | PASS | test_tasks 验证运行任务与排队任务取消。 |
| AC-56 | 任务异常处理 | PASS | 现有失败、重试、重启中断回归通过。 |
| AC-57 | SSE 断线重连 | PASS | 真 HTTP 按 Last-Event-ID 补读，返回事件序列精确为初始流后缀。 |
| AC-58 | SSE 事件顺序 | PASS | 实际报告任务返回单调递增的五个事件 ID。 |
| AC-59 | SSE 权限检查 | PASS | 实际无认证 SSE 请求遭拒。 |
| AC-60 | 任务恢复策略 | PASS | test_tasks 验证重启恢复和中断标记，实际服务重启后原完成任务与报告仍可读取。 |
| AC-61 | 重复任务防护 | PASS | 幂等提交及恢复不重放的回归通过。 |
| AC-62 | API 性能基线 | PASS | 11 个真实 API 各测四并发 120 次。 |
| AC-63 | Dashboard 性能 | PASS | 本地概览 P95 为 49.40 ms，样本无 HTTP 错误。 |
| AC-64 | Report Center 性能 | PASS | 目录有真实报告，测过基线及优化后的环境。 |
| AC-65 | 数据库查询优化 | PASS | SQL 捕获验证目录计数仅需 ID，元数据和版本查询不取快照。 |
| AC-66 | N+1 查询检查 | PASS | 目录与版本各两条业务 SELECT，通过 SQL 断言。 |
| AC-67 | Agent 并发测试 | NOT RUN | 未做并发真实外部模型负载测试。工作流并行单测使用替身。 |
| AC-68 | 任务并发测试 | PASS | 真实 API 同时排入三个报告任务，均持久化完成。 |
| AC-69 | 大型 Diff 测试 | PASS | 121 个变更文件和 4000 行文件实测，单文件 Diff 响应 837596 字节。 |
| AC-70 | 大型 Graph 测试 | PASS | 实际构图并测分页，返回 100 节点的 Graph API 有实际 P95。 |
| AC-71 | 前端资源释放 | NOT RUN | 浏览器流程正常退出。未量化长期页面切换的前端内存回收。 |
| AC-72 | Vue 生命周期检查 | PASS | 检查 Vue 请求、订阅及 ECharts 卸载路径，Edge 导航与刷新通过。 |
| AC-73 | Pinia 状态隔离 | PASS | Vitest 检查项目切换清除旧比较状态。 |
| AC-74 | SSE 客户端清理 | PASS | Vitest 确认注销取消 SSE，并保留重连游标。 |
| AC-75 | ECharts 实例销毁 | NOT RUN | 当前组件有 dispose/observer cleanup。未运行独立销毁次数或内存验收。 |
| AC-76 | 请求取消 | PASS | 最新请求守卫和任务注销的既有前端回归通过。 |
| AC-77 | 过期响应保护 | PASS | 既有前端过期响应保护回归通过。 |
| AC-78 | HTML 安全渲染 | PASS | pytest 验证 HTML 转义，Edge 下载离线文件。 |
| AC-79 | Loading State | PASS | Edge 延迟真实列表响应，验证加载提示，放行后收到 200。 |
| AC-80 | Empty State | PASS | Edge 提交无匹配标题的真实搜索，验证报告列表空状态。 |
| AC-81 | Error State | PASS | Edge 直接访问不存在的报告 ID，确认受控错误提示。 |
| AC-82 | 页面上下文保持 | PASS | 报告历史 URL 在 Edge 刷新后仍读取同一报告，Vitest 验证上下文切换。 |
| AC-83 | Git → AST → Dependency | PASS | 真实 HTTP 创建 Git 比较、AST 和依赖图，另用独立大型仓库验证。 |
| AC-84 | Diff → Agent → Evidence | NOT RUN | 流程回归使用模型替身，本轮未重新向外部模型发送项目分析数据。 |
| AC-85 | Agent → Risk Engine | PASS | test_risk_engine 使用保存的工作流结果执行风险规则与评分。 |
| AC-86 | Risk → Approval | PASS | test_approvals 从已保存风险报告创建审批并核验版本绑定。 |
| AC-87 | Test Plan → Test Execution | BLOCKED | 计划和未执行报告已实际生成。缺少可信的动态执行环境。 |
| AC-88 | Remediation → Sandbox | BLOCKED | 静态修复验证仍可回归。动态沙箱缺失。 |
| AC-89 | Sandbox → Verification | BLOCKED | 当前仅静态复评，动态验证无法验收。 |
| AC-90 | Task → SSE | PASS | 真 HTTP 提交报告任务并按持久化游标重放 SSE。 |
| AC-91 | Business Result → Report | PASS | 真 HTTP 从比较、依赖和独立计划生成报告。 |
| AC-92 | Report → Export | PASS | 真 HTTP 校验 JSON、Markdown、HTML 下载，Edge 触发 HTML 下载。 |
| AC-93 | Dashboard → Real Data | PASS | 恢复库启动后，真实 HTTP 和 Edge 加载项目概览。 |
| AC-94 | 完整业务端到端流程 | BLOCKED | 主静态链路通过。动态测试及全链实时模型环节尚缺。 |
| AC-95 | 前十四期回归测试 | PASS | 156 项 pytest、58 项 Vitest 全量执行并通过。 |
| AC-96 | 自动化测试报告 | PASS | 本总结记录执行命令、测试数量与覆盖率。 |
| AC-97 | 安全测试报告 | PASS | 已交付安全报告，逐项列出证据和剩余范围。 |
| AC-98 | 性能测试报告 | PASS | 已交付性能报告，保留完整基线和优化后波动。 |
| AC-99 | 数据恢复测试报告 | PASS | 已交付恢复报告，记录实际数据、耗时及前端检查。 |
| AC-100 | 原始需求覆盖审计 | BLOCKED | 原始独立说明书缺失。已根据现有矩阵及任务书第 24 节交付审计。 |
| AC-101 | 系统健康检查 | PASS | 真实服务验证存活、核心就绪、可选依赖的状态。 |
| AC-102 | 环境变量文档 | PASS | 交付配置文档与全部 Settings 字段默认索引。 |
| AC-103 | 日志和审计文档 | PASS | 已交付日志及监控文档，记录剩余审计缺口。 |
| AC-104 | README 更新 | PASS | README 已记录 Phase 15 运行、备份与验收入口。 |
| AC-105 | Phase-15-summary.md | PASS | 本文件提供 AC-01 至 AC-105 逐项证据及结论。 |
