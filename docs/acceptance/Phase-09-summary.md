# AgentGuard Phase 09 验收总结

验收日期为 2026-11-30。检查了 Phase 01–08 的工程、数据库迁移和前后端入口。Phase 09 直接使用已有 Git 比较、Python AST、NetworkX、Chroma、模型客户端、提示注册表、只读工具和 Token 审计。

## 实际交付

- LangGraph 1.2.24、LangChain Core/OpenAI 1.8.5、SQLite Checkpointer 3.1.3、aiosqlite 0.22.1。新增开发依赖 pytest-cov 7.1.0。
- `backend/app/agents/` 提供 `BaseAgent`、`AgentRegistry`、Pydantic Schema、StateGraph、动态 Send 分发、Reducer、证据核验、风险规则、复核、后台执行与检查点恢复。八个提示标识和工具白名单列于架构文档。 [多 Agent 架构和 API 清单](../architecture/multi-agent-architecture.md)
- `backend/app/api/workflows.py` 提供运行、历史、角色、证据、风险、事件、SSE、取消和恢复。业务数据位于 `app/models/workflow.py`，由 Alembic `0007_agent_workflows` 增量迁移。图 Checkpoint 由独立 SQLite 管理。
- Phase 08 增加内部可信 Schema 接口，复用 Prompt Registry、Tool Registry 和 Tool Executor，保留公开模型 API 的 Schema 枚举。补充固定提交的候选测试路径、依赖影响摘要及 RAG 文档 ID。
- `frontend/src/views/agents/AgentDashboard.vue` 以执行、历史和角色权限三个页签呈现工作流。Pinia、SSE、并行轨迹和证据引用均读取真实 API。前端后台分离，浏览器重连可继续读取持久化事件。
- 新增 `backend/tests/test_workflows.py`、`frontend/tests/workflow.test.js` 和 `frontend/tests/workflow-browser.mjs`。更新任务书、README 和架构文档。

## 实际执行

| 命令或流程 | 结果 |
| --- | --- |
| `python -m pip install`、`python -m pip check` | LangGraph、异步 SQLite 与覆盖率依赖安装成功，无损坏依赖 |
| `python -m alembic upgrade head`、`current`、`check` | 默认业务库升至 0007，无未生成迁移 |
| 临时 SQLite 运行 Alembic 升级、回滚至 0006、再升级 | 前期资料保留，模板从 5 条增至 13 条，外键完整性通过 |
| `python -m pytest -q --cov=app --cov-report=term-missing` | 133 项通过，后端总体覆盖率 89% |
| `python -m ruff check .`、`python -m ruff format --check .` | 通过 |
| `npm.cmd test`、`npm.cmd run build` | 49 项通过，生产构建通过 |
| 实际 Uvicorn + Vite + Edge，`node tests/workflow-browser.mjs` | 验证暂停恢复、SSE、证据、图、历史、角色及单专业角色启动 |
| Git 快照、dotenv 检查、任务书哈希、`git diff --check` | 仓库读操作通过，未执行或导入被分析项目，任务书与附件一致 |
| 联调业务库、Checkpoint 和日志扫描 | 未发现当前已配置的 API 凭据或原始工作流访问凭据 |

## 真实联调和限制

真实模型为 `deepseek-flash`，沿用现有 DeepSeek 地址和凭据，只在验收进程中设置模型。真实服务读取临时 Git 仓库、SQLite 分析记录和本地 Chroma。知识索引因合成敏感样本被排除而报告部分完成，已发布分块真实可检索。

首次五专业角色运行经重启和同线程恢复，输出 `PARTIAL`，包含五个专业输出、12 项证据、3 个候选风险以及 18215 Token。再次运行也为 `PARTIAL`，保留四个通过引用校验的专业输出、12 项证据、4 个候选风险以及 21032 Token，审查结论未通过。运行仍提供证据和限制。真实报告的候选风险均有引用，人工恢复未重新运行已有角色。Mock 完整通过场景与真实部分完成场景各有独立记录。

V1.0 工作流访问凭据绑定浏览器，单机单进程调度，人工复核仅处理当前运行。真实外部服务测试使用合成项目和使用方显式选择的范围。多人身份服务、自动清理历史 Checkpoint、真实网络断电与第三方向量服务组合未验收。自动测试模拟执行中断、超时、非法角色和跨范围输入。测试影响是静态候选，实际测试验证留待后续阶段。本期不提交或推送 Git。

## 逐项验收

| 编号 | 验收项 | 结果 | 实际证据 |
| --- | --- | --- | --- |
| AC-01 | LangGraph 1.x 安装与集成 | PASS | 虚拟环境安装 LangGraph 1.2.24，pip check 通过。 |
| AC-02 | StateGraph 初始化 | PASS | 真实与测试运行均实例化 StateGraph。 |
| AC-03 | Graph Compilation | PASS | FastAPI 生命周期编译图，实际运行节点可查询。 |
| AC-04 | Agent State | PASS | 真实运行保存项目、比较、SHA、角色与检查点状态。 |
| AC-05 | Reducer | PASS | 两个 worker 重叠执行后均保留各自结果。 |
| AC-06 | START / END | PASS | 工作流从请求校验进入，正常及失败路径结束。 |
| AC-07 | Nodes | PASS | 真实事件包含规划、并行工作、聚合、风险、审查和终结。 |
| AC-08 | Edges | PASS | 事件和检查点确认编排先核验证据再评估风险。 |
| AC-09 | Conditional Edges | PASS | 无效主管计划被拒绝，审查失败触发有限补充。 |
| AC-10 | Send 并行分发 | PASS | LangGraph Send 的五个工作项真实分发，开始事件在首项完成前重叠。 |
| AC-11 | Supervisor Agent | PASS | 真实 DeepSeek 执行主管角色，保存版本和用量。 |
| AC-12 | Analysis Planner | PASS | 真实并行计划及自动选择计划均校验角色名单。 |
| AC-13 | AgentRegistry | PASS | 八个唯一角色。测试注册重复和取消注册。 |
| AC-14 | BaseAgent | PASS | 角色共用 BaseAgent 调用、版本化提示和 Schema。 |
| AC-15 | Change Analysis Agent | PASS | 真实单专业 Agent 运行返回变更摘要。 |
| AC-16 | Code Structure Agent | PASS | 真实 AST 分析提供符号、导入和调用信息。 |
| AC-17 | Dependency Impact Agent | PASS | 真实依赖角色返回来自 Phase 06 的统计和静态影响描述。 |
| AC-18 | Knowledge Agent | PASS | 真实知识角色返回 Chroma 已发布证据，包含文档和分块 ID。 |
| AC-19 | Test Impact Agent | PASS | 真实测试影响角色生成候选回归范围和说明。 |
| AC-20 | Risk Assessment Agent | PASS | 真实风险评估输出候选项，校验后持久化。 |
| AC-21 | Review Agent | PASS | 真实审查执行。自动化覆盖拒绝、补充和通过。 |
| AC-22 | Agent Prompt 管理 | PASS | 迁移发布八个提示模板，角色接口返回版本 1。 |
| AC-23 | Agent Structured Output | PASS | 真实报告及角色输出通过 Pydantic。 |
| AC-24 | Agent 工具权限隔离 | PASS | 后端注册表约束每个角色，主管、评估与审查没有业务工具权限。 |
| AC-25 | Phase 08 LLMService 集成 | PASS | 真实角色通过 Phase 08 共享模型服务和审计。 |
| AC-26 | Phase 08 Tool Registry 集成 | PASS | 只读证据通过 Phase 08 ToolRegistry 校验并由 ToolExecutor 执行。 |
| AC-27 | Phase 04 Git 集成 | PASS | 真实历史比较、变更及 Git Diff 证据，仓库快照未变化。 |
| AC-28 | Phase 05 AST 集成 | PASS | 真实结构分析提供目标快照的 AST。 |
| AC-29 | Phase 06 Dependency 集成 | PASS | 真实依赖记录与目标侧影响数据进入工作流。 |
| AC-30 | Phase 07 RAG 集成 | PASS | 真实 Chroma 索引和检索，发布清单隔离敏感测试文件。 |
| AC-31 | Evidence 模型 | PASS | 证据包含稳定 ID、来源、项目、SHA 和适用元数据。 |
| AC-32 | Evidence Validator | PASS | 拒绝不存在的证据、伪造文件、错误项目和错误 SHA。 |
| AC-33 | RiskPolicyEngine | PASS | 单一来源的高风险降级，未知来源或路径被剔除。 |
| AC-34 | Agent 结果汇总 | PASS | 真实首次报告包含五个专业输出，工作流保留第二次的校验限制。 |
| AC-35 | Review 质量检查 | PASS | 复核对虚构引用、矛盾和未通过项有确定性处理。 |
| AC-36 | 补充分析路由 | PASS | 模拟 Review 首轮拒绝后进入补充分析并重审。 |
| AC-37 | 最大重试次数 | PASS | 并行使用有界重试，测试超时后重试一次并完成。 |
| AC-38 | Agent 失败处理 | PASS | 模拟 Agent 超时、失败计划、取消与模型结果拒绝。 |
| AC-39 | Workflow 状态管理 | PASS | 真实 PAUSED 和 PARTIAL 流转，自动化覆盖 COMPLETED、FAILED 和 CANCELLED。 |
| AC-40 | Checkpoint 保存 | PASS | SQLite 持久化 LangGraph checkpoint；分别测试了两个保存阶段。 |
| AC-41 | Thread ID 隔离 | PASS | 错误浏览器凭据无法查看、恢复另一个线程。 |
| AC-42 | Checkpoint 恢复 | PASS | 真实重启后恢复，自动化覆盖执行中断后的继续。 |
| AC-43 | Interrupt 暂停 | PASS | 真实人工 Interrupt 进入等待状态。 |
| AC-44 | Resume 恢复 | PASS | 真实 Edge 提交决策，用相同 ID 恢复，Agent 执行记录数量不变。 |
| AC-45 | SSE 实时推送 | PASS | 真实订阅显示已启动、Agent、暂停、恢复和结束事件。 |
| AC-46 | 工作流执行日志 | PASS | SQLite 记录事件，支持以游标查询历史。 |
| AC-47 | Agent 执行日志 | PASS | 真实日志包含角色、模板版本、状态和耗时。 |
| AC-48 | Token Usage 统计 | PASS | 真实 DeepSeek 用量聚合。缺少上游统计的值保留为空。 |
| AC-49 | SQLAlchemy 数据库模型 | PASS | 五张业务表启用索引和外键。 |
| AC-50 | Alembic 数据库迁移 | PASS | 默认库升级到 0007；独立库升降级往返和旧数据保留通过。 |
| AC-51 | FastAPI 工作流接口 | PASS | 真实 HTTP 及 Edge 使用工作流和角色路由。 |
| AC-52 | Agent Dashboard | PASS | 真实页面查询浏览器历史、角色和工作流状态。 |
| AC-53 | Workflow Execution | PASS | Edge 选择项目和 Git 比较并启动真实单专业工作流。 |
| AC-54 | Workflow Graph | PASS | Edge 显示规划、并行、风险与复核轨迹。 |
| AC-55 | Workflow Detail | PASS | Edge 查看阶段、执行记录、Checkpoint、用量和报告。 |
| AC-56 | Evidence 展示 | PASS | 真实页面和 API 展示固定版本的证据。 |
| AC-57 | Risk Finding 展示 | PASS | 真实候选风险在结果区渲染，并可定位证据。 |
| AC-58 | 前端 SSE 集成 | PASS | 真实 Edge 订阅与恢复，Vitest 验证游标与去重。 |
| AC-59 | 前端自动化测试 | PASS | Vitest 49 项通过。 |
| AC-60 | 后端自动化测试 | PASS | pytest 133 项通过，包含持久化、并行、恢复和隔离。 |
| AC-61 | Ruff 检查 | PASS | Ruff lint 与格式检查通过。 |
| AC-62 | 前端构建 | PASS | Vite 生产构建通过。 |
| AC-63 | 单 Agent 真实联调 | PASS | DeepSeek 单专业变更角色真实返回结果。 |
| AC-64 | 多 Agent 并行真实联调 | PASS | 五个专业 Agent 真实并行，执行事件显示重叠。 |
| AC-65 | Supervisor 真实调度 | PASS | DeepSeek 自动产出依赖重点计划，使用已注册角色。 |
| AC-66 | Risk Assessment 真实联调 | PASS | 真实工作流生成有证据的风险；策略剔除或降级无效结论。 |
| AC-67 | Review 真实联调 | PASS | 真实审查结果包含接受或拒绝信息，未通过时实际补充。 |
| AC-68 | Checkpoint 恢复测试 | PASS | 真实后端重启并以同一运行 ID 恢复，已有角色未重跑。 |
| AC-69 | SSE 真实联调 | PASS | 真实 SSE 与 Edge 显示恢复和完成事件。 |
| AC-70 | 完整工作流端到端测试 | PASS | 真实 Git、AST、NetworkX、Chroma 和 DeepSeek 输出经过 Pydantic。报告如实标记 PARTIAL。 |
| AC-71 | Prompt Injection 安全测试 | PASS | 模拟指令尝试派发未授权角色被拒绝，模型无工具调用入口。 |
| AC-72 | 跨项目隔离测试 | PASS | 自动化拒绝跨项目比较，真实 API 拒绝其他浏览器访问工作流。 |
| AC-73 | 跨 Commit 隔离测试 | PASS | 错误 SHA 与比较基准 SHA 在工作流入口被拒绝。 |
| AC-74 | 数据证据真实性检查 | PASS | 报告引用核对存在的证据 ID、相同提交和实际知识来源。 |
| AC-75 | 文档更新 | PASS | 任务书原样归档，README、数据库、LLM 和架构文档更新。 |
| AC-76 | Phase 09 总结生成 | PASS | 本文件记录 76 项验收与验证范围。 |

## 后续接入

Phase 10 可消费已通过出处校验的候选风险，升级规则与证据质量标准，并继续保留报告中的部分完成信息。当前交付结束在 Phase 09。 [后续接入说明](../architecture/multi-agent-architecture.md#phase-10-接入)
