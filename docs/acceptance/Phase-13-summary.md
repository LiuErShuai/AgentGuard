# AgentGuard Phase 13 验收总结

验收日期为 2026-12-01。AC-01 至 AC-95 中 91 项通过，4 项未运行。未运行项是当前个人本地方案范围之外的 Sandbox 生命周期和被分析项目的动态测试。

## 交付与前置检查

- 核对 Phase 01–12 的项目、Git、AST、NetworkX、知识库、模型、工作流、风险、审批和修复实现。此前已有独立任务入口或业务状态表，本期保留原接口。依赖分析检查了历史 Base 和 Target 的符号范围。知识库支持历史提交中 PDF、TXT、Markdown 内容，任意本地文档上传及完整来源管理未在本期扩展。
- `backend/app/tasks/`、`backend/app/api/tasks.py`、`backend/app/models/task.py`、Alembic `0011_tasks` 加入持久化队列、资源限流、尝试、父子及依赖、回放、日志与独立测试计划。并发领取使用短事务及同数据库文件锁；执行状态和关键事件同事务提交。
- 修改 `backend/app/analyzer/isolation.py` 和 `backend/app/services/structure_service.py`，支持真实文件进度和受控 AST 子进程取消回收。LangGraph 与审批继续用原业务运行时、身份和检查点。
- `frontend/src/views/tasks/`、`frontend/src/stores/tasks.js` 及顶部指示器加入真实任务列表、筛选、详情、日志、时间线、依赖和 ECharts 趋势。新增 pytest、Vitest 及 Edge 联调脚本。
- 独立测试计划由固定提交的测试文件、比较文件和可选关联风险生成。计划项区分历史已有与建议测试，记录 P0–P3、目标、前置及预期；实际执行状态为 `NOT_RUN`。
- 复用现有依赖及版本，未增加依赖或外部中间件。环境使用现有 Windows 系统及联调进程配置，未采用 dotenv。

## 实际执行与结果

| 验证 | 实际结果 |
| --- | --- |
| `python -m alembic upgrade head`、`current`、`check` | 默认库与联调库到达 `0011_tasks`，无模型差异 |
| 临时库升级、回退 `0010_remediation`、再升级 | 原项目、工作流、报告、审批及修复记录保留，外键检查通过 |
| `python -m pytest -q --cov=app --cov-report=term` | 150 项通过，后端总体覆盖率 87%。另执行超时与手工重试专项测试 |
| `python -m pip check`、`python -m ruff check .`、`python -m ruff format --check .` | 依赖、lint 和格式检查通过 |
| `npm.cmd test`、`npm.cmd run build` | 55 项通过，生产构建通过 |
| Uvicorn、Vite、Edge 和 `node tests/task-browser.mjs <临时配置>` | 任务中心提交真实 AST，查看业务结果、历史、父子任务、全局指示器、SSE 回放和审批 |
| 真实业务联调 | Git 完成，依赖及本地知识索引如实返回部分结果；DeepSeek 工作流生成风险评估和报告 |
| 实际 Uvicorn 重启 | 保留审批 ID、依赖及待审状态；专用审批批准后，P0 在 P3 之前启动 |
| 取消与 SSE | 实际 Agent 工作流及依赖等待任务取消。真实 SSE 用 Last-Event-ID 回放，并收到 keep-alive |
| Token 与原仓库核对 | 查询既有模型调用记录得到 25,171 个关联 Token。实际合成 Git 仓库文件、HEAD、暂存区摘要及 Git 状态一致 |
| 凭据与交付核对 | 联调库、检查点和日志未发现原始凭据。任务书与附件的 SHA-256 一致，临时凭据已清理 |

模型联调仅发送合成测试仓库范围内的材料，沿用当前凭据，需要时在联调进程设置 `deepseek-flash`。普通 API、模型调用和工作流的进度按实际持久化记录显示。调度器以单个 Windows 后端进程运行。线程型计算在无法即时中止时等待其安全退出。资源页面显示任务和配置计数，CPU 与内存使用量未采集。原同步业务接口仍可直接使用，其历史记录可通过所支持的绑定入口跟踪。项目级动态测试沿用 Phase 12 的本地静态范围。未来阶段可依据现有业务结果引用扩展报告展示。

[实施计划](../development/Phase-13-implementation-plan.md) · [任务管理](../architecture/task-management-design.md) · [调度](../architecture/task-scheduler-design.md) · [恢复](../architecture/task-recovery-design.md) · [事件协议](../architecture/unified-sse-design.md)

## 逐项验收

| 编号 | 验收项目 | 结果 | 实际依据 |
| --- | --- | --- | --- |
| AC-01 | 前十二期工程检查 | PASS | 核对 Git、AST、依赖、知识库、模型、工作流、风险、审批和 Phase 12 本地静态验证的实际实现。 |
| AC-02 | 统一任务数据模型 | PASS | SQLite 持久化任务、尝试、事件、日志、依赖与独立测试计划。 |
| AC-03 | TaskType | PASS | 服务端枚举和白名单，未登记的项目测试执行返回 422。 |
| AC-04 | TaskStatus | PASS | 已测试排队、运行、等待依赖、等待审批、完成、部分完成、取消和中断。 |
| AC-05 | Task State Machine | PASS | 状态迁移与事件同事务，任务结果和业务结果各自保存。 |
| AC-06 | TaskRegistry | PASS | 静态登记的 Handler 经真实 Git、AST、知识库、Agent 和审批路径调用。 |
| AC-07 | BaseTaskHandler | PASS | Handler 声明参数、资源、重试和取消能力，API 拒绝未知业务类型。 |
| AC-08 | TaskContext | PASS | 任务上下文携带范围、尝试 ID、取消信号、超时和进度发布。 |
| AC-09 | TaskScheduler | PASS | Uvicorn Lifespan 中调度真实 AST、Git 及工作流。 |
| AC-10 | Async Task Queue | PASS | SQLite 有界队列由 asyncio 消费，真实进程重启后继续待处理任务。 |
| AC-11 | Task Priority | PASS | 真实同项目排队中 P0 先于 P3 开始。 |
| AC-12 | 队列容量限制 | PASS | 独立 SQLite 测试把容量调为 1，再次提交返回 429。 |
| AC-13 | 并发任务管理 | PASS | 真实同项目单并发下按优先级执行，工作流和依赖队列保持独立状态。 |
| AC-14 | ResourceManager | PASS | 资源 API 返回可见运行数和资源配置，等待审批可见且不占运行名额。 |
| AC-15 | 项目级并发限制 | PASS | 真实联调以单项目并发 1 运行，依赖满足后依次调度。 |
| AC-16 | Parent / Child Tasks | PASS | 真实 AST 关联测试计划子任务，API 和 Edge 显示关联。 |
| AC-17 | Task Dependency | PASS | 真实依赖等待批准后继续，必要依赖与可选依赖按统一状态处理。 |
| AC-18 | 循环依赖防护 | PASS | 创建时仅能指向同范围已有任务且关联固定，无更新边入口。 |
| AC-19 | 任务进度管理 | PASS | 实际 AST 从文件处理到结果入库发布进度事件。 |
| AC-20 | 阶段加权进度 | PASS | AST 使用 ast-v1 阶段权重，文件处理占 95%，入库后才达到 100%；子任务汇总采用 equal-v1。 |
| AC-21 | 不确定进度 | PASS | 实际开始事件和模型跟踪可以保持进度未知，页面使用不确定进度。 |
| AC-22 | 排队任务取消 | PASS | 真实等待依赖的任务取消并保持 CANCELLED。 |
| AC-23 | 运行任务取消 | PASS | 真实工作流通过原运行时取消及持久化终态。 |
| AC-24 | 外部进程停止 | PASS | pytest 启动受控 AST 解析进程并验证取消后子进程已回收。 |
| AC-25 | Sandbox 停止 | NOT RUN | 遵循个人 Windows 本地范围，本期无容器运行。 |
| AC-26 | Task Timeout | PASS | 受控耗时协程达到 1 秒预算后记录 TIMEOUT 和对应错误。 |
| AC-27 | 自动重试 | PASS | 使用受控临时忙响应验证指数退避与独立重试记录。 |
| AC-28 | 手动重试 | PASS | 受控失败场景手工重试后创建第 2 次独立尝试，旧记录保留。 |
| AC-29 | Retry Policy | PASS | 受控临时忙重试，权限、模型、审批与不确定副作用不自动重试。 |
| AC-30 | TaskAttempt | PASS | 任务尝试号、开始结束时间及错误代码保存并可分页查询。 |
| AC-31 | 幂等键 | PASS | 同键同请求返回同 ID，同键改参数返回 409。 |
| AC-32 | 重复执行防护 | PASS | 幂等键唯一索引和进程锁保护统一任务领取，非幂等中断不自动重放。 |
| AC-33 | 任务状态持久化 | PASS | 任务状态、事件和尝试由 SQLite 持久化。 |
| AC-34 | 服务重启恢复 | PASS | 真实 Uvicorn 重启保留待审批及依赖任务，隔离测试覆盖孤立 RUNNING 转 INTERRUPTED。 |
| AC-35 | LangGraph Checkpoint 集成 | PASS | 原审批 ID 和 Checkpoint 跨进程重启保留并恢复。 |
| AC-36 | Human Approval 集成 | PASS | 通过原审批接口以独立审核者批准，任务状态从等待变为完成。 |
| AC-37 | 审批等待资源释放 | PASS | 实测资源统计单独显示 WAITING_APPROVAL，后续工作可领取执行资源。 |
| AC-38 | Sandbox 资源对账 | NOT RUN | 个人本地范围无 Sandbox 资源。 |
| AC-39 | Unified Event Bus | PASS | 业务调度状态和事件同事务，通过任务中心历史和 SSE 读取。 |
| AC-40 | TaskEvent Schema | PASS | 事件包含全局序号、项目、尝试、阶段、状态、进度与 UTC 时间。 |
| AC-41 | 关键事件持久化 | PASS | AST 完成、审批恢复和取消事件均可回放。 |
| AC-42 | 单任务 SSE | PASS | 真实单任务 SSE 返回权限范围内数据。 |
| AC-43 | 全局任务 SSE | PASS | 顶部指示器和任务中心共享全局 SSE，浏览器实际验证。 |
| AC-44 | SSE 心跳 | PASS | 真实 HTTP 空闲连接收到 keep-alive。 |
| AC-45 | SSE 重连 | PASS | 浏览器与 Vitest 验证以保存游标继续订阅。 |
| AC-46 | Event Replay | PASS | 真实 Last-Event-ID 请求只回放缺失事件。 |
| AC-47 | 事件去重 | PASS | 前端注入重复和倒序序号的专项测试通过。 |
| AC-48 | 订阅权限隔离 | PASS | 无项目访问权限订阅单任务返回 404。 |
| AC-49 | Task Logging | PASS | 执行状态记录经任务详情输出。 |
| AC-50 | 日志分页 | PASS | 后端集成测试验证日志按游标和页长读取。 |
| AC-51 | 日志大小限制 | PASS | 隔离测试缩小日志预算后清理历史，验证数量上限。 |
| AC-52 | 日志敏感信息脱敏 | PASS | 状态日志使用固定文案，联调库与日志执行凭据扫描。 |
| AC-53 | Git 模块集成 | PASS | 真实 Git 比较任务 COMPLETED，验证原仓库快照未变化。 |
| AC-54 | AST 模块集成 | PASS | 真实 AST 任务完成后可跳转到业务结构结果。 |
| AC-55 | Dependency 模块集成 | PASS | 真实依赖任务保存 PARTIAL，并保持原业务覆盖范围。 |
| AC-56 | RAG 模块集成 | PASS | 真实本地索引返回 PARTIAL，任务如实反映原索引结果。 |
| AC-57 | LLM 模块集成 | PASS | 通过 Agent 真实调用并关联模型数量；独立模型调用经已有日志跟踪。 |
| AC-58 | Agent Workflow 集成 | PASS | 真实 DeepSeek Agent 工作流经统一调度并保留业务运行 ID。 |
| AC-59 | Risk Engine 集成 | PASS | 真实 Agent 输出进入风险评估并保存结果。 |
| AC-60 | Approval Engine 集成 | PASS | 真实审批 ID 经过等待、授权恢复和原状态映射。 |
| AC-61 | Remediation 集成 | PASS | 真实业务集成用例通过任务系统校验补丁、执行静态复评。 |
| AC-62 | Test Execution 集成 | NOT RUN | 本地静态计划明确 NOT_RUN，通用入口拒绝执行被分析代码。 |
| AC-63 | 独立测试计划能力检查与补齐 | PASS | 直接对 Git Comparison 生成持久化独立计划，包含 P0–P3 映射、证据、预期和未运行状态。 |
| AC-64 | Report Generation 集成 | PASS | 真实风险评估后通过任务生成报告，原业务结果可定位。 |
| AC-65 | 数据库迁移 | PASS | 默认库 0011_tasks，临时库验证升级、回退、再升级与外键。 |
| AC-66 | Task API | PASS | 真实接口通过创建、检索、状态、历史、依赖、尝试和控制操作。 |
| AC-67 | Task Statistics API | PASS | 真实终态统计、每日趋势和 25,171 个去重关联 Token。 |
| AC-68 | Task Resource API | PASS | 真实资源 API 展示可见运行数、审批等待数及配置。 |
| AC-69 | TaskCenter | PASS | Edge 从任务中心创建 AST 任务并看到阶段与结果。 |
| AC-70 | TaskDetail | PASS | Edge 显示进度、原业务结果和状态。 |
| AC-71 | TaskHistory | PASS | Edge 展示实际历史，API 验证分页及过滤。 |
| AC-72 | TaskTimeline | PASS | Edge 显示真实文件处理和保存事件。 |
| AC-73 | TaskTree | PASS | 真实父子关联出现在页面并可跳转。 |
| AC-74 | TaskLogViewer | PASS | 页面展示纯文本任务日志，API 验证分页。 |
| AC-75 | GlobalTaskIndicator | PASS | Edge 展开全局任务指示器并打开任务中心链接。 |
| AC-76 | TaskStatistics | PASS | Edge 展示任务状态汇总和每日趋势，统计来自真实 HTTP。 |
| AC-77 | 前端 SSE 集成 | PASS | 同一 Pinia 连接用于全局事件，Vitest 验证游标和重复过滤。 |
| AC-78 | 任务权限验证 | PASS | 身份、项目和源业务范围分别校验。 |
| AC-79 | 审批绕过防护 | PASS | 真实通用任务 resume 无法批准原业务，返回 409。 |
| AC-80 | 原始仓库保护 | PASS | 真实运行前后核对合成 Git 仓库文件、HEAD、暂存区和状态。 |
| AC-81 | 后端单元测试 | PASS | 后端自动化覆盖 AST 进程回收、队列、退避、幂等和回放。 |
| AC-82 | 后端集成测试 | PASS | 真实 SQLite、FastAPI、Git、AST 和 Phase 12 专用服务通过。 |
| AC-83 | 前端自动化测试 | PASS | 55 项 Vitest 及 Edge 任务中心联调通过。 |
| AC-84 | Ruff 检查 | PASS | Ruff lint 和格式检查通过。 |
| AC-85 | 前端构建 | PASS | Vite 生产构建通过。 |
| AC-86 | 真实任务调度联调 | PASS | 真实调度运行 Git、AST、依赖和知识索引。 |
| AC-87 | 真实 Agent 任务联调 | PASS | 真实 DeepSeek 多角色 Agent 任务与风险评估、报告联调通过。 |
| AC-88 | 真实取消联调 | PASS | 真实取消等待依赖任务和正在运行的 Agent 工作流。 |
| AC-89 | 真实重启恢复联调 | PASS | 真实更换 Uvicorn 进程后待审和依赖关系保留。 |
| AC-90 | 真实 SSE 重连联调 | PASS | 真实连接携带 Last-Event-ID 回放剩余事件，收到心跳。 |
| AC-91 | 真实审批恢复联调 | PASS | 重启后使用原审批 ID 及独立审核者恢复，依赖任务继续。 |
| AC-92 | 真实 Sandbox 任务联调 | NOT RUN | 个人本地范围无 Sandbox，未启动容器或项目代码。 |
| AC-93 | 前十二期回归测试 | PASS | 前十二期回归纳入后端及前端完整测试。 |
| AC-94 | 开发文档更新 | PASS | 任务书、实施计划、数据库及四份设计文档已更新。 |
| AC-95 | Phase 13 总结生成 | PASS | 本文件保存 AC-01 至 AC-95 及现场证据。 |
