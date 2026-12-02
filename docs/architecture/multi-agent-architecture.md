# Phase 09 多 Agent 工作流

## 应用与角色

Vue 的 `/agents` 将分析范围、执行轨迹、结果与历史连接到 FastAPI。工作流在本地后台任务中运行。每次运行使用现有 SQLite 项目、Git 比较及目标 SHA。用户可以显式选定专业角色，或让主管按允许名单制定计划。服务验证输入中的结构、依赖和知识库记录归属。Git 差异仍然来自该比较保存的版本对。

| 角色 | 提示标识 | 授权数据 |
| --- | --- | --- |
| 主管 | `workflow_supervisor` | 请求与允许的角色 |
| 变更分析 | `workflow_change_analysis` | 历史文件列表、提交、限长 Diff |
| 代码结构 | `workflow_code_structure` | 固定版本的 AST 符号、导入与调用点 |
| 依赖影响 | `workflow_dependency_impact` | 已保存的依赖统计、影响路径、循环组 |
| 知识检索 | `workflow_knowledge` | 同一提交已发布的知识库分块 |
| 测试影响 | `workflow_test_impact` | Git 候选测试路径、变更、AST 和静态依赖 |
| 风险评估 | `workflow_risk_assessment` | 汇总结果与证据目录 |
| 审查 | `workflow_review` | 候选风险、证据编号及执行结果 |

`AgentRegistry` 管理唯一角色、状态与工具权限；`BaseAgent` 通过 Phase 08 的 `PromptRegistry`、`ModelManager` 和 `LLMService` 使用版本 1 模板和各自 Pydantic Schema。角色的证据读取由 `AgentManager` 按确定性参数执行，通过 Phase 08 的 `ToolRegistry` 与 `ToolExecutor` 校验。模型生成用途是规划、摘要、风险推断和审查。用户的分析问题、源码、文档和检索内容以不可信证据发送，模型不持有业务工具执行权限。测试路径是静态候选，测试执行与覆盖需要独立证据。

## LangGraph

```mermaid
flowchart TD
  S([START]) --> V[校验输入]
  V --> C[固定项目与提交]
  C --> P[主管规划]
  P -->|通过| D[选择专业角色]
  P -->|失败| F[保存失败结果]
  D -->|Send| W[并行专业节点]
  W --> A[汇总]
  D -->|无需重跑专业节点| A
  A --> E[验证证据]
  E --> R[候选风险]
  R --> Q[审查]
  Q -->|需要补充且有预算| T[补充分析]
  T --> D
  Q -->|要求人工确认| H[Interrupt]
  Q -->|自动结束| O[保存结果]
  H -->|Resume| O
  H -->|有限补充| T
  O --> Z([END])
  F --> Z
```

`build_change_safety_graph` 构建并编译 `StateGraph`。每个 `Send` 携带独立工作项，多个 worker 在同一 superstep 运行。findings、evidence、errors 与 warnings 使用列表 reducer，汇总节点去重并选取每个角色最近的尝试。单写入状态由前后节点依次更新。路由接受固定节点名，主管计划仅能枚举已注册且获准的专业角色。补充分析优先重跑失败或部分完成的工作项，已通过的角色由 Checkpoint 和执行记录复用。 [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/graph-api) · [Send](https://reference.langchain.com/python/langgraph/types/Send)

## 证据和候选风险

工作流证据由服务端将只读工具结果转换成带项目、提交、来源 ID、文件和可用符号的条目。ID 由范围与来源生成。知识结果保留文档 ID、分块 ID、行范围及相关度。收集时使用 Git 历史记录、已保存 AST、依赖图或 Chroma 发布清单。汇总核验范围和引用存在性。风险策略验证候选级别、引用、相关文件及符号，剔除不匹配条目并去重。只有单一证据类型支撑的高或严重风险降级为 `UNKNOWN`。审查通过的候选条目进入报告，待复核或部分状态保留限制说明。

## Checkpoint 与状态

`AsyncSqliteSaver` 使用独立 SQLite，默认与业务库相邻，后缀改为 `.workflows.db`。严格 MessagePack 限制序列化对象。运行 UUID 对应一个 Thread ID。状态保存固定范围、输入、角色结果、证据元数据及路由位置。SSE 和历史查询只返回所需业务事件或检查点元数据。暂停节点使用 `interrupt()`，恢复使用原 Thread ID 和经 Pydantic 校验的 `Command(resume=...)`。进程中途停止的任务从已保存的 superstep 继续。已写入成功记录的尝试可复用。本地运行中断发生在模型调用成功、审计尚未提交之间时，恢复可能重试该未提交调用。 [LangGraph persistence](https://docs.langchain.com/oss/python/langgraph/persistence) · [Interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts)

V1.0 单进程本地运行。每个浏览器生成随机工作流访问凭据，由请求头传送，业务库只保存其哈希。运行详情、SSE、Checkpoint 和操作都需该凭据。清除站点数据会清除本地工作流访问凭据。Checkpoint 文件保存已授权的本地分析状态，应随业务库一起管理访问权限和备份。按项目删除业务记录会使相应 Checkpoint 对 API 不可见。长周期保留需要运维在备份后清理已废弃的本地库。

## API 与资源约束

下列路径位于 `/api/v1` 下。

| 方法 | 路径 | 用途 |
| --- | --- | --- |
| GET | `/agents`、`/agents/{name}`、`/agents/{name}/status` | 角色、提示与工具权限 |
| POST | `/agent-workflows/change-safety/run`、`/agent-workflows/change-safety/run/stream` | 创建运行或创建并订阅 |
| GET | `/agent-workflows`、`/agent-workflows/{id}`、`/{id}/status` | 历史、详情、当前状态（运行子资源沿用此前缀） |
| GET | 运行下的 `/agents`、`/findings`、`/evidence`、`/events`、`/checkpoints`、`/stream` | 执行、结果及带游标的 SSE |
| POST | 运行下的 `/resume`、`/cancel` | 恢复或取消 |

任务执行与 SSE 订阅独立。客户端断开后可用事件 ID 重新订阅，取消通过明确调用完成。SSE 事件来自 SQLite 审计，内容是阶段、角色、状态、时间及进度。工作流级和 Agent 级超时、并行槽位、重试次数、证据及上下文长度限制共同控制资源。模型实际回传的 Token 用量由 Phase 08 统计，工作流聚合角色尝试的已知值。

`AGENTGUARD_LANGGRAPH_` 配置后缀含 `CHECKPOINT_DB_PATH`、`MAX_PARALLEL_AGENTS`（4）、`MAX_ACTIVE_WORKFLOWS`（3）、`DISABLED_AGENTS`（JSON 数组）、`MAX_RETRIES`（2）、`MAX_REANALYSIS`（1）、`AGENT_TIMEOUT`（120 秒）、`WORKFLOW_TIMEOUT`（600 秒）、`MAX_EVIDENCE`（200）、`MAX_FINDINGS`（100）、`MAX_OUTPUT_TOKENS`（1800）与 `ENABLE_REVIEW_INTERRUPT`（false）。全部配置来自 Windows 环境变量。

## Phase 10 接入

风险引擎从原运行 ID 加载终态报告、候选条目和持久化证据，并验证同项目的历史比较与目标提交。工作流结果继续保留原始证据和候选结论。后续评分、策略、推荐及报告版本在风险评估服务中生成。 [Phase 10 风险评估](risk-engine-architecture.md)

## Phase 11 人工审批

终态分析报告可进入独立的人审线程，继续使用同一个 Checkpointer。原运行 ID 保留在绑定上下文中，审批服务验证身份和终态后才提交恢复命令。 [审批架构](approval-system-architecture.md)

Phase 13 的任务中心以原 Workflow Run ID 关联工作流及进度。统一任务可以取消原有执行，恢复仍由原工作流接口验证 Checkpoint 和所有权。 [统一任务管理](task-management-design.md)
