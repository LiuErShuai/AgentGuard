# AgentGuard V1.0 — Phase 13 异步任务管理与实时进度系统开发任务书

**项目名称：** AgentGuard  
**开发阶段：** Phase 13  
**阶段名称：** Asynchronous Task Management & Real-time Progress  
**前置阶段：** Phase 01～12  
**核心技术：** Python asyncio、FastAPI、SSE、SQLAlchemy、SQLite、LangGraph Checkpoint  
**前端技术：** Vue 3、Pinia、Axios、Element Plus、ECharts  
**开发环境：** Windows  
**测试工具：** pytest、unittest.mock、Ruff

---

# 1. 项目背景

AgentGuard 前十二期已经规划并开展以下功能建设：

- Git Commit 管理。
- Git Diff 代码变更分析。
- Python AST 静态分析。
- NetworkX 依赖影响分析。
- ChromaDB RAG 知识库。
- DeepSeek API。
- LangChain 1.x。
- LangGraph 多 Agent 工作流。
- 智能风险评估。
- 风险评分与证据关联。
- 人工审查与安全审批。
- 智能修复计划。
- 代码补丁生成。
- Git Worktree。
- Sandbox 隔离测试。
- 风险重新评估。
- 修复验证报告。

随着业务模块增加，系统中已经存在多种耗时操作和任务状态。

如果每个模块独立管理任务、进度、日志和异常，将导致：

- 任务状态不一致。
- 用户无法统一查看正在执行的任务。
- 重复启动任务。
- 后端重启后任务状态丢失。
- SSE 事件格式不统一。
- 任务取消机制不一致。
- 人工审批状态与工作流状态不同步。
- 模型并发请求过多。
- 测试执行资源竞争。
- 历史任务难以追踪。

本期建立统一任务管理基础设施，整合前十二期全部耗时业务操作。

本期不重复开发已有业务能力。

---

# 2. 开发前置要求

开发前必须阅读：

- AGENTS.md。
- README.md。
- docs/development/Phase-01.md 至 Phase-12.md。
- docs/acceptance/Phase-01-summary.md 至 Phase-12-summary.md。
- docs/architecture/database-design.md。
- docs/architecture/multi-agent-architecture.md。
- docs/architecture/approval-system-architecture.md。
- docs/architecture/remediation-architecture.md。
- docs/architecture/sandbox-security-design.md。

如果部分文档不存在，应记录情况并检查实际代码。

重点检查：

1. Phase 07 知识库索引任务。
2. Phase 08 LLMService。
3. Phase 08 SSE 实现。
4. Phase 09 Workflow Runtime。
5. Phase 09 LangGraph Checkpoint。
6. Phase 09 Agent Workflow 状态管理。
7. Phase 10 Risk Engine。
8. Phase 11 Approval Engine。
9. Phase 11 Interrupt / Resume。
10. Phase 12 Remediation Engine。
11. Phase 12 Sandbox Runner。
12. Phase 12 Test Execution。
13. 现有数据库任务相关表。
14. 现有事件发布机制。
15. 现有 FastAPI Lifespan。
16. 现有 asyncio 任务管理逻辑。
17. 现有前端 SSE 客户端。
18. 现有认证和项目权限体系。

检查后生成：

docs/development/Phase-13-implementation-plan.md

明确：

- 已有任务类型。
- 已有任务状态。
- 已有任务数据表。
- 已有 SSE 接口。
- 已有并发控制。
- 可直接复用的模块。
- 需要重构的模块。
- 兼容性迁移方案。
- 潜在风险。

检查完成后直接开始实际编码，不需要等待用户逐批确认。

---

# 3. 本期开发目标

必须实现：

1. Unified Task Management。
2. Task Registry。
3. Task Handler。
4. Task Scheduler。
5. Async Task Queue。
6. Task Lifecycle。
7. Task State Machine。
8. Task Priority。
9. Task Dependency。
10. Parent / Child Tasks。
11. Task Concurrency Control。
12. Resource Limiting。
13. Task Cancellation。
14. Task Timeout。
15. Task Retry。
16. Retry Policy。
17. Task Idempotency。
18. Task Progress。
19. Weighted Progress Calculation。
20. Task Event Bus。
21. Unified SSE Protocol。
22. SSE Reconnection。
23. Event Replay。
24. Task Log Management。
25. Task Persistence。
26. Task Recovery。
27. LangGraph Checkpoint Integration。
28. Human Approval Integration。
29. Sandbox Lifecycle Management。
30. Task History。
31. Task Statistics。
32. Task Center。
33. Task Detail。
34. Task Timeline。
35. Task Resource Monitoring。
36. Automated Testing。

本期最终目标是建立一套能够稳定管理 AgentGuard 全部耗时操作的统一任务系统。

---

# 4. 技术选型

| 技术 | 用途 |
|---|---|
| asyncio | 异步任务管理 |
| asyncio.Queue / PriorityQueue | 内存任务调度队列 |
| asyncio.Semaphore | 并发资源限制 |
| asyncio.Event | 协作式取消和状态通知 |
| asyncio.TaskGroup | 受控并行子任务 |
| FastAPI | 任务管理 API |
| FastAPI Lifespan | 调度器生命周期 |
| SSE | 实时任务事件推送 |
| SQLAlchemy | 任务数据持久化 |
| SQLite | 本地任务数据库 |
| Pydantic | 任务参数校验 |
| LangGraph Checkpoint | Agent 工作流恢复 |
| subprocess | 受控外部进程管理 |
| Vue 3 | 前端任务中心 |
| Pinia | 全局任务状态 |
| Element Plus | 任务管理界面 |
| ECharts | 任务统计与趋势 |
| pytest | 自动化测试 |

本期不新增：

- Redis。
- Celery。
- RabbitMQ。
- Kafka。
- Kubernetes。
- 分布式任务调度平台。

保持 AgentGuard 本地优先、模块化单体架构。

明确本期任务调度器默认运行于单个后端服务进程。

如果使用多个 Uvicorn Worker，必须防止重复调度；未实现跨进程协调前，不得声称支持多进程或分布式任务调度。

---

# 5. 整体架构

```text
Frontend
    |
    v
Task API
    |
    v
Task Service
    |
    +--------------------+
    |                    |
    v                    v
Task Repository     Task Registry
    |                    |
    v                    v
SQLite              Task Scheduler
                         |
                         v
                   Async Task Queue
                         |
                         v
                   Resource Manager
                         |
         +---------------+---------------+
         |               |               |
         v               v               v
   Analysis Tasks    Agent Tasks    Execution Tasks
         |               |               |
         +---------------+---------------+
                         |
                         v
                    Task Events
                         |
              +----------+----------+
              |                     |
              v                     v
        Event Persistence       SSE Publisher
              |                     |
              v                     v
           SQLite              Vue Task Center
```

数据库负责持久化任务事实。

内存队列负责运行时调度。

不得将 asyncio.Queue 作为任务状态的唯一可信来源。

---

# 6. 工程目录规划

建议新增或整合：

```text
backend/app/tasks/
├── __init__.py
├── types.py
├── schemas.py
├── exceptions.py
├── registry.py
├── manager.py
├── scheduler.py
├── queue.py
├── worker.py
├── runtime.py
├── context.py
├── state_machine.py
├── priority.py
├── dependencies.py
├── cancellation.py
├── retry.py
├── timeout.py
├── idempotency.py
├── recovery.py
├── lifecycle.py
│
├── progress/
│   ├── tracker.py
│   ├── calculator.py
│   └── stages.py
│
├── resources/
│   ├── manager.py
│   ├── limits.py
│   └── monitor.py
│
├── events/
│   ├── types.py
│   ├── bus.py
│   ├── publisher.py
│   ├── subscriber.py
│   ├── replay.py
│   └── sse.py
│
├── handlers/
│   ├── base.py
│   ├── git_handler.py
│   ├── ast_handler.py
│   ├── dependency_handler.py
│   ├── knowledge_handler.py
│   ├── llm_handler.py
│   ├── agent_handler.py
│   ├── risk_handler.py
│   ├── approval_handler.py
│   ├── remediation_handler.py
│   ├── testing_handler.py
│   └── report_handler.py
│
└── logging/
    ├── task_logger.py
    ├── log_store.py
    └── sanitizer.py
```

数据库模型建议：

```text
backend/app/models/
├── task.py
├── task_attempt.py
├── task_event.py
├── task_dependency.py
└── task_log.py
```

业务服务：

```text
backend/app/services/
├── task_service.py
└── task_statistics_service.py
```

API：

```text
backend/app/api/
├── tasks.py
├── task_events.py
└── task_statistics.py
```

目录名称允许根据实际工程调整。

如果已经存在相同模块，优先复用或兼容性重构。

不得机械创建无实际用途的空文件。

---

# 7. Unified Task Model

定义统一任务类型。

建议：

```python
class TaskType(str, Enum):
    GIT_ANALYSIS = "GIT_ANALYSIS"
    AST_ANALYSIS = "AST_ANALYSIS"
    DEPENDENCY_ANALYSIS = "DEPENDENCY_ANALYSIS"
    KNOWLEDGE_INDEX = "KNOWLEDGE_INDEX"
    KNOWLEDGE_REBUILD = "KNOWLEDGE_REBUILD"
    LLM_ANALYSIS = "LLM_ANALYSIS"
    AGENT_WORKFLOW = "AGENT_WORKFLOW"
    RISK_ASSESSMENT = "RISK_ASSESSMENT"
    APPROVAL_WORKFLOW = "APPROVAL_WORKFLOW"
    REMEDIATION_PLAN = "REMEDIATION_PLAN"
    PATCH_GENERATION = "PATCH_GENERATION"
    PATCH_VALIDATION = "PATCH_VALIDATION"
    REMEDIATION_EXECUTION = "REMEDIATION_EXECUTION"
    TEST_PLAN_GENERATION = "TEST_PLAN_GENERATION"
    TEST_EXECUTION = "TEST_EXECUTION"
    RISK_REASSESSMENT = "RISK_REASSESSMENT"
    REPORT_GENERATION = "REPORT_GENERATION"
```

实际任务类型以现有业务为准。

不要求所有轻量级 GET 查询都转换为异步任务。

重点管理耗时、需要恢复或具有外部副作用的操作。

普通资源查询继续使用现有同步 REST API。

## 7.1 Task Schema

任务模型至少包含：

- task_id。
- task_type。
- task_name。
- project_id。
- comparison_id。
- commit_sha。
- parent_task_id。
- business_resource_type。
- business_resource_id。
- requested_by。
- status。
- priority。
- progress。
- current_stage。
- current_message。
- input_parameters。
- result_reference。
- retry_count。
- max_retries。
- timeout_seconds。
- idempotency_key。
- created_at。
- queued_at。
- started_at。
- completed_at。
- updated_at。
- error_code。
- error_message。

任务 ID 应使用稳定唯一标识。

业务资源仍由原业务数据表保存。

统一任务表只保存必要状态和业务结果引用，不复制整个风险报告、Git Diff 或完整 Agent State。

---

# 8. Task State Machine

统一任务状态。

```python
class TaskStatus(str, Enum):
    PENDING = "PENDING"
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    WAITING_DEPENDENCY = "WAITING_DEPENDENCY"
    WAITING_APPROVAL = "WAITING_APPROVAL"
    PAUSED = "PAUSED"
    RETRY_WAITING = "RETRY_WAITING"
    CANCELLING = "CANCELLING"
    COMPLETED = "COMPLETED"
    PARTIAL = "PARTIAL"
    FAILED = "FAILED"
    BLOCKED = "BLOCKED"
    CANCELLED = "CANCELLED"
    TIMEOUT = "TIMEOUT"
    INTERRUPTED = "INTERRUPTED"
```

## 8.1 状态转换原则

```text
PENDING
   |
   v
QUEUED
   |
   v
RUNNING
   |
   +--> WAITING_APPROVAL
   |
   +--> PAUSED
   |
   +--> RETRY_WAITING
   |
   +--> CANCELLING
   |
   +--> COMPLETED
   |
   +--> PARTIAL
   |
   +--> FAILED
   |
   +--> BLOCKED
   |
   +--> TIMEOUT
```

要求：

- 所有任务状态转换由统一 StateMachine 管理。
- 终止状态不能被普通 API 随意修改。
- 任务失败后重试必须保留历史执行记录。
- 任务取消请求不等于任务已经取消。
- 只有确认资源已停止后，才能进入 CANCELLED。
- 等待人工审批不属于正在执行。
- 等待审批期间释放不必要的 Worker 和并发资源。
- 服务异常退出后不得将 RUNNING 任务直接标记 COMPLETED。
- 任务状态与原有业务状态必须建立明确映射。

注意：

统一任务状态表示调度和执行生命周期，不替代审批结果、测试结果、风险等级及修复验证结果。

例如：

一个测试任务可以 COMPLETED，但其中有 FAILED 的测试用例。

前端必须同时展示任务状态和业务结果状态。

---

# 9. Task Registry

建立任务注册中心。

每种 TaskType 对应经过注册的 Handler。

建议：

```python
class BaseTaskHandler:

    task_type: TaskType

    async def validate(self, parameters, context):
        raise NotImplementedError

    async def execute(self, context):
        raise NotImplementedError

    async def cancel(self, context):
        raise NotImplementedError

    async def recover(self, context):
        raise NotImplementedError
```

TaskRegistry 提供：

- register_handler。
- get_handler。
- list_handlers。
- validate_task_type。
- get_handler_capabilities。

要求：

- TaskType 必须在白名单内。
- 禁止根据用户传入的 Python 模块名称动态导入任意代码。
- 禁止将用户传入字符串作为执行函数。
- 每种 Handler 具有独立参数 Schema。
- 每种 Handler 声明资源类型。
- 每种 Handler 声明是否支持取消、暂停、恢复和重试。

不支持某项能力的 Handler 必须明确返回不支持。

不得伪造暂停成功或取消成功。

---

# 10. Task Context

建立统一 TaskContext。

建议包含：

- task_id。
- attempt_id。
- project_id。
- commit_sha。
- actor_id。
- parameters。
- cancellation_token。
- progress_reporter。
- event_publisher。
- task_logger。
- resource_manager。
- deadline。

Task Handler 可以通过 Context：

- 更新进度。
- 更新阶段。
- 记录日志。
- 发布业务事件。
- 检查取消状态。
- 检查任务超时。
- 获取授权范围。
- 保存结果引用。

不得将数据库 Session 长期保存在全局任务上下文中。

不同并发任务应使用独立数据库会话。

不得将 API Key 写入 TaskContext 的持久化数据。

---

# 11. Async Task Queue

使用 asyncio.Queue 或 asyncio.PriorityQueue。

实现：

- enqueue。
- dequeue。
- queue_size。
- queue_capacity。
- pending_count。
- queue_shutdown。

要求：

- 队列具有容量限制。
- 相同任务不能重复入队执行。
- 支持任务优先级。
- 支持任务依赖。
- 支持任务取消。
- 支持调度器重启后从数据库重新加载任务。
- 支持队列满时返回明确错误或等待调度状态。

## 11.1 Task Priority

建议优先级：

| 优先级 | 用途 |
|---|---|
| P0 | 经授权的紧急关键任务 |
| P1 | 高优先级风险分析 |
| P2 | 普通用户任务 |
| P3 | 批量索引和低优先级维护 |

默认 P2。

P0 不代表可以绕过审批或资源限制。

同优先级任务采用明确的 FIFO 顺序。

增加防止低优先级任务长期饥饿的机制。

---

# 12. Task Scheduler

实现统一任务调度器。

建议接口：

```python
class TaskScheduler:

    async def start(self):
        pass

    async def stop(self):
        pass

    async def submit(self, task_id):
        pass

    async def cancel(self, task_id):
        pass

    async def recover(self):
        pass
```

执行流程：

```text
接收任务请求
    ↓
参数与权限校验
    ↓
创建数据库任务记录
    ↓
检查任务依赖
    ↓
进入调度队列
    ↓
获取执行资源
    ↓
创建执行记录
    ↓
调用对应 TaskHandler
    ↓
实时更新进度
    ↓
保存业务结果
    ↓
更新最终任务状态
    ↓
释放执行资源
```

要求：

- 调度器由 FastAPI Lifespan 管理。
- 服务启动时恢复可调度任务。
- 服务关闭时停止接收新任务。
- 对正在运行的任务进行受控停止。
- 正确关闭数据库连接。
- 正确关闭 LangGraph Runtime。
- 正确停止模型流式请求。
- 正确清理 Sandbox 资源。
- 避免在主事件循环运行长时间 CPU 密集操作。

对于同步 Git 操作或 CPU 密集分析，可使用受控线程池或独立进程。

需要强制终止的操作必须使用可终止的执行机制。

asyncio.wait_for 超时不代表其底层线程或外部进程一定已经停止。

---

# 13. Resource Manager

建立统一资源控制。

资源类型建议：

- GENERAL。
- GIT。
- AST。
- GRAPH。
- EMBEDDING。
- LLM。
- AGENT。
- SANDBOX。
- REPORT。

每种资源具有独立并发限制。

例如：

| 资源类型 | 建议并发上限 |
|---|---:|
| 全局运行任务 | 6 |
| Git 分析 | 2 |
| AST 分析 | 2 |
| NetworkX 分析 | 2 |
| Embedding | 2 |
| LLM API | 3 |
| Agent Workflow | 2 |
| Sandbox 执行 | 1 |
| 报告生成 | 2 |

以上属于建议初始值，需要根据实际机器配置调整。

要求：

- 使用统一资源管理器。
- 不重复叠加相互冲突的 Semaphore。
- 避免父任务持有资源等待子任务导致死锁。
- 所有资源必须在异常、取消或完成时释放。
- 人工审批等待期间不得占用 Sandbox。
- 不允许测试任务无限启动容器。
- 限制同一项目的并发任务数量。
- 限制待执行任务数量。

资源监控应区分真实资源数据与系统配置上限。

未采集实际 CPU、内存使用量时，不得展示虚假实时监控数字。

---

# 14. Parent / Child Tasks

支持父任务和子任务。

例如，一个完整代码变更分析任务可以包含：

```text
AGENT_ANALYSIS
├── GIT_ANALYSIS
├── AST_ANALYSIS
├── DEPENDENCY_ANALYSIS
├── KNOWLEDGE_RETRIEVAL
├── AGENT_WORKFLOW
├── RISK_ASSESSMENT
└── REPORT_GENERATION
```

完整修复任务可以包含：

```text
REMEDIATION
├── PLAN_GENERATION
├── PLAN_APPROVAL
├── PATCH_GENERATION
├── PATCH_VALIDATION
├── TEST_PLAN_GENERATION
├── PATCH_APPROVAL
├── PATCH_APPLICATION
├── TEST_EXECUTION
├── AST_VALIDATION
├── RISK_REASSESSMENT
└── VERIFICATION_REPORT
```

上述为逻辑任务树。

已有 LangGraph 节点不要求全部重复注册成独立异步任务。

可以采用：

- 独立任务。
- 工作流阶段。
- Agent 执行记录。
- 子任务。

根据现有架构选择适当粒度。

要求：

- 保留父子关联。
- 支持查询任务树。
- 支持父任务进度汇总。
- 支持父任务取消向子任务传播。
- 支持关键子任务失败后停止后续流程。
- 支持非关键子任务失败后产生 PARTIAL。
- 禁止循环父子关系。
- 禁止跨项目错误关联。

---

# 15. Task Dependency

实现任务依赖管理。

例如：

- AST 分析依赖 Git 比较结果。
- Dependency 分析依赖 AST 结果。
- RAG 检索依赖可用知识索引。
- 风险评估依赖 Agent 分析结果。
- 补丁应用依赖有效人工授权。
- 测试执行依赖已批准测试计划及补丁。
- 修复验证依赖真实测试结果和风险复评。

任务依赖至少包含：

- task_id。
- depends_on_task_id。
- dependency_type。
- required_status。
- created_at。

支持：

- REQUIRED。
- OPTIONAL。

要求：

- 必要依赖失败时不得继续执行。
- 可选依赖失败时可以产生部分结果。
- 使用已有业务资源时，应验证实际资源状态。
- 检测循环依赖。
- 不允许无限等待无法满足的依赖。
- 不允许通过任务依赖配置绕过审批权限。

---

# 16. Task Progress

建立统一进度追踪器。

```python
class TaskProgress(BaseModel):
    task_id: str
    current_stage: str
    completed_units: int | None
    total_units: int | None
    progress_percent: float | None
    message: str
    updated_at: datetime
```

支持两种进度模式：

## 16.1 Determinate

当任务总工作量可知时：

```text
Progress = Completed Units / Total Units × 100%
```

适用：

- 文档索引。
- 已知文件数量的 AST 分析。
- 已知批次数量的 Embedding。
- 已知步骤数量的任务。

## 16.2 Indeterminate

当实际总工作量未知时：

- progress_percent 返回 null。
- 前端展示不确定进度动画。
- 同时展示当前阶段和已完成工作量。

适用：

- LLM 等待响应。
- 未知长度的模型输出。
- 尚未完成收集的测试任务。

禁止使用前端计时器模拟真实完成百分比。

## 16.3 Weighted Progress

父任务可以使用阶段权重计算总体进度。

例如：

| 阶段 | 示例权重 |
|---|---:|
| 数据准备 | 10% |
| Git 分析 | 10% |
| AST 分析 | 15% |
| 依赖分析 | 15% |
| 多 Agent 分析 | 30% |
| 风险评估 | 15% |
| 结果持久化 | 5% |

权重必须版本化，并明确为阶段完成度估计。

不能将阶段权重解释为准确剩余执行时间。

要求：

- 单次执行中进度变化具有明确规则。
- 重试时以新的 attempt_id 区分进度。
- 未执行的步骤不能算作完成。
- 未成功持久化结果前不得标记完整成功。
- PARTIAL 状态必须显示未完成步骤。

---

# 17. Task Cancellation

建立统一取消机制。

支持：

- 取消排队任务。
- 请求取消运行任务。
- 取消父任务。
- 取消相关子任务。
- 停止模型流式响应。
- 停止允许取消的 Embedding 请求。
- 停止外部进程。
- 停止 Sandbox 容器。

取消流程：

```text
用户提交取消请求
    ↓
身份和权限校验
    ↓
任务状态检查
    ↓
标记 CANCELLING
    ↓
发出取消信号
    ↓
Handler 停止操作
    ↓
清理资源
    ↓
保存部分结果
    ↓
标记 CANCELLED
```

要求：

- 使用协作式取消优先。
- 必要时停止受控外部进程。
- Windows 环境考虑子进程树清理。
- 不允许仅取消 asyncio Task 而不检查外部进程是否继续运行。
- 不允许仅终止 Docker CLI 后就认为测试容器已停止。
- 不允许取消后删除历史审计记录。
- 不允许删除用户原始仓库。
- 不允许删除仍被其他任务引用的文件。
- 取消已经完成的任务应返回明确结果。

人工审批任务的取消必须通过 Phase 11 审批业务服务处理。

不得单方面取消任务状态，却留下可继续使用的有效操作授权。

---

# 18. Task Timeout

支持：

- 单个步骤超时。
- 单个 Agent 超时。
- 单次模型请求超时。
- 整个任务执行超时。
- 外部进程执行超时。
- Sandbox 超时。

区分：

- active_execution_timeout。
- queue_wait_timeout。
- approval_deadline。

等待人工审批的时间不能简单计入模型或计算执行超时。

审批期限仍由 Phase 11 策略管理。

超时后：

1. 记录超时原因。
2. 停止能够停止的执行资源。
3. 清理进程和容器。
4. 保存已有部分结果。
5. 更新状态。
6. 根据策略决定是否允许重试。

如果底层资源无法确认已经停止，应记录清理失败并阻止不安全的重复执行。

---

# 19. Task Retry

建立统一重试策略。

支持：

- 自动重试。
- 手动重试。
- 指数退避。
- 随机抖动。
- 最大重试次数。
- 重试原因。
- 重试历史。

建议可重试错误：

- 临时网络错误。
- API 限流。
- 临时模型服务异常。
- 临时数据库锁竞争。
- 可确认未产生副作用的短暂资源错误。

默认不自动重试：

- 权限不足。
- 审批拒绝。
- 授权过期。
- 参数错误。
- 补丁 Hash 不匹配。
- 真实测试失败。
- Sandbox 安全检查失败。
- 不确定是否已执行的有副作用操作。

每次重试必须创建独立 TaskAttempt。

重试不得删除之前的错误信息。

不能让 Task Scheduler、LLMService 和 Agent Runtime 的多层重试相乘而导致失控请求。

必须设置统一重试预算。

对于补丁应用、测试执行等操作，重试前必须重新检查审批范围、授权状态和工作区实际状态。

---

# 20. Task Idempotency

建立任务幂等机制。

建议支持：

- idempotency_key。
- request_fingerprint。
- operation_key。
- execution_attempt_id。

应用场景：

- 用户重复点击开始分析。
- 网络超时后重新提交。
- SSE 断线重连。
- 服务重启。
- LangGraph 节点恢复。
- 重复提交审批恢复请求。
- 重复创建 Sandbox。
- 重复应用补丁。

要求：

- 相同幂等键和相同请求返回已有任务。
- 相同幂等键但不同请求内容应拒绝。
- 数据库唯一约束防止并发重复创建。
- 不以任务名称作为唯一标识。
- 不以 Commit SHA 单独判断任务重复。
- 用户主动重新分析应允许创建新任务。
- 幂等判断必须包含项目、任务类型和必要的输入版本。

对于外部副作用，建立执行意图记录和实际结果对账。

不得仅依赖一个数据库布尔字段就宣称实现了严格的 exactly-once 执行。

---

# 21. Task Recovery

实现任务恢复机制。

## 21.1 服务启动恢复

FastAPI 服务启动时检查：

- PENDING。
- QUEUED。
- RUNNING。
- WAITING_DEPENDENCY。
- WAITING_APPROVAL。
- PAUSED。
- RETRY_WAITING。
- CANCELLING。

处理原则：

### PENDING / QUEUED

重新进入调度流程。

### RUNNING

判断实际执行资源是否存在，并根据 Handler 恢复能力进行处理。

不能简单重新执行全部任务。

### WAITING_APPROVAL

保留审批等待状态。

检查审批结果和有效期限。

不得自动批准。

### PAUSED

保留暂停状态，等待授权恢复。

### RETRY_WAITING

恢复重试计划。

### CANCELLING

继续进行必要的资源清理和状态对账。

### 无法恢复的任务

标记 INTERRUPTED 或 FAILED，并保留真实原因。

## 21.2 LangGraph 恢复

必须复用 Phase 09 Checkpoint。

要求：

- 使用原 thread_id。
- 验证 workflow_run_id。
- 验证项目归属。
- 验证 Graph 版本兼容性。
- 验证任务状态。
- 验证审批决定。
- 防止重复 Resume。
- 不重新执行已确认完成的非幂等操作。
- 对需要重新执行的节点明确记录。

## 21.3 Sandbox 恢复

服务重启时检查 AgentGuard 创建的容器和临时工作区。

要求：

- 根据明确的资源所有权标识进行查询。
- 不清理其他 Docker 容器。
- 不删除用户原始 Worktree。
- 识别遗留容器。
- 识别异常终止测试。
- 保留可用测试日志。
- 记录资源清理结果。
- 禁止将未完成测试标记为通过。

---

# 22. Unified Event Bus

建立统一任务事件总线。

定义事件模型：

```python
class TaskEvent(BaseModel):
    event_id: str
    sequence: int
    task_id: str
    project_id: int | None
    event_type: str
    attempt_id: str | None
    stage: str | None
    status: str | None
    progress: float | None
    message: str
    payload: dict
    created_at: datetime
```

事件类型：

- task_created。
- task_queued。
- task_started。
- task_stage_changed。
- task_progress。
- task_log。
- task_waiting_dependency。
- task_waiting_approval。
- task_paused。
- task_resumed。
- task_retry_scheduled。
- task_retry_started。
- task_cancel_requested。
- task_cancelled。
- task_completed。
- task_partial。
- task_failed。
- task_blocked。
- task_timeout。
- task_interrupted。
- task_resource_released。

要求：

- 统一事件格式。
- 统一 UTC 时间。
- 每个任务事件具有稳定顺序。
- 支持事件去重。
- 支持订阅和取消订阅。
- 支持多个前端客户端。
- 支持关键事件持久化。
- 支持事件回放。
- 不推送敏感数据。

状态变化与关键事件应尽可能在同一个数据库事务中保存。

如果使用事务外发布，必须有可靠的对账或 Outbox 机制，防止任务状态已变化但事件丢失。

---

# 23. SSE 实时推送

整合 Phase 08、09、11、12 的 SSE 基础设施。

本期建立统一 Task Event Stream。

建议接口：

```http
GET /api/v1/tasks/{task_id}/stream
```

以及：

```http
GET /api/v1/tasks/stream
```

第二个接口用于当前用户有权访问的任务全局事件。

## 23.1 SSE 格式

```text
id: 1024
event: task_progress
data: {"task_id":"TASK-001","progress":45,"stage":"AST_ANALYSIS"}
```

要求：

- Content-Type 为 text/event-stream。
- 使用标准 SSE 消息格式。
- 支持事件 ID。
- 支持心跳。
- 支持客户端断开检测。
- 支持连接资源释放。
- 支持事件回放。
- 支持 Last-Event-ID。
- 支持重连。
- 支持权限过滤。

心跳事件不需要全部写入数据库。

高频日志和进度事件需要限流或合并，避免大量写入 SQLite。

## 23.2 SSE 断线重连

前端重新连接时：

1. 获取最后接收的事件 ID。
2. 验证当前用户权限。
3. 查询缺失事件。
4. 按顺序回放事件。
5. 继续订阅实时事件。
6. 对重复事件去重。

必须处理回放与实时订阅之间的竞争条件。

如果历史事件已经过期或清理，应返回明确提示，并要求前端重新读取任务快照。

## 23.3 认证

复用现有认证机制。

如果当前使用 Bearer Token，应采用兼容认证头的 SSE 客户端方案。

不得为了方便 EventSource 而将长期有效的访问令牌放入 URL。

不得向无权用户推送其他项目任务。

关闭浏览器或断开 SSE 连接，不应默认取消已经启动的后台业务任务。

---

# 24. Task Logging

建立统一任务日志管理。

日志级别：

- DEBUG。
- INFO。
- WARNING。
- ERROR。

日志记录：

- task_id。
- attempt_id。
- project_id。
- stage。
- log_level。
- message。
- timestamp。
- source_module。
- request_id。

要求：

- 使用 UTF-8。
- 支持日志分页。
- 支持日志级别过滤。
- 支持按任务查询。
- 支持实时日志推送。
- 支持日志文件轮转。
- 支持日志大小限制。
- 支持日志保留周期。
- 支持敏感信息脱敏。

禁止记录：

- DeepSeek API Key。
- Embedding API Key。
- 用户访问令牌。
- 完整认证请求头。
- 系统密码。
- 私钥。
- 未经授权的完整源码。
- 模型隐藏推理内容。

Sandbox 标准输出和标准错误应视为不可信文本。

前端不得直接使用未经转义的 HTML 展示日志。

审计日志与普通任务日志必须区分。

普通日志清理不得破坏 Phase 11 的审批审计记录。

---

# 25. 前十二期模块整合

这是本期核心开发任务。

## 25.1 Phase 04 Git 分析

适配：

- Git 比较任务。
- Git 文件差异分析。
- Git 分析进度。
- 超时。
- 结果引用。

保留已有 Git Compare API 兼容性。

不重新实现 Git Diff。

## 25.2 Phase 05 AST 分析

适配：

- AST 分析任务。
- 文件级进度。
- 已完成文件数。
- 失败文件数。
- 跳过文件数。
- 部分结果。
- 取消。

## 25.3 Phase 06 Dependency 分析

适配：

- 依赖图构建。
- 影响范围分析。
- 图分析状态。
- 图资源限制。
- 结果持久化。

不得因为接入任务系统而降低原有图分析覆盖范围。

重点检查是否能扫描未修改但依赖变更符号的文件，以及是否能分析被删除符号在 Base 版本中的调用方。

如果存在缺失，应记录并进行必要兼容性修复。

## 25.4 Phase 07 RAG

适配：

- 首次索引。
- 增量索引。
- 索引重建。
- Embedding 批次。
- 索引进度。
- 取消。
- 失败恢复。
- SQLite 与 ChromaDB 对账。

检查 PDF、TXT、Markdown 文档导入是否满足原软件说明书的知识库要求。

缺失能力不得继续作为已完成展示。

## 25.5 Phase 08 LLM

适配：

- 模型请求状态。
- 调用超时。
- 调用取消。
- Token Usage。
- 统一重试。
- 模型并发资源管理。

不重复创建 DeepSeek 客户端。

不重复统计同一个模型请求的 Token。

## 25.6 Phase 09 Agent Workflow

适配：

- Workflow Run。
- Agent 执行状态。
- Agent 并行进度。
- Checkpoint。
- Thread ID。
- Interrupt。
- Resume。
- Agent 执行日志。

统一任务 ID 与原 workflow_run_id 建立稳定关联。

不得覆盖 LangGraph 的业务状态。

## 25.7 Phase 10 Risk Engine

适配：

- 风险评估任务。
- 风险规则执行阶段。
- 风险评分阶段。
- 证据关联阶段。
- 报告生成阶段。

风险等级和任务执行状态必须分开。

## 25.8 Phase 11 Approval

适配：

- 等待人工审批。
- 审批结果。
- 审批拒绝。
- 修订要求。
- 审批过期。
- 授权恢复。

人工审批不占用常驻运行 Worker。

所有 Resume 继续由审批服务执行授权校验。

统一任务系统不得直接绕过 Phase 11。

## 25.9 Phase 12 Remediation

适配：

- 修复计划生成。
- 补丁生成。
- 补丁校验。
- 人工审批。
- Worktree 创建。
- Sandbox 执行。
- 自动化测试。
- 风险复评。
- 验证报告。
- 任务取消和资源清理。

必须确保 Worktree 只是文件工作区隔离，不是安全执行沙箱。

不可信项目代码只能在满足安全要求的运行环境中执行。

若当前 Worktree 实现会修改用户原始仓库的共享 Git 元数据，应优先调整为从可信 Git 对象构建独立临时仓库或其他真正独立的快照方案。

必须保留：

- 原始仓库保护。
- Patch Hash 校验。
- Test Plan Hash 校验。
- 人工授权。
- Sandbox 安全边界。
- 真实测试结果。

## 25.10 原始测试规划能力补齐

检查 Phase 12 的测试计划是否只能针对修复任务生成。

如果是，补充独立于代码修复的测试计划与执行入口，使用户可以直接对指定 Git Comparison 生成测试计划。

至少支持：

- P0、P1、P2、P3 测试优先级。
- 测试目标。
- 测试依据。
- 关联风险。
- 影响文件。
- 测试前置条件。
- 预期结果。
- 执行状态。
- 实际结果。
- 人工授权。
- 测试结果持久化。

测试计划必须能够区分：

- 已存在测试。
- AI 建议测试。
- AI 生成但尚未执行的测试。
- 实际执行测试。

不得将测试建议冒充测试通过结果。

复用现有 Test Agent、Remediation Test Plan 和 Sandbox Runner，不重新建设完整测试执行体系。

---

# 26. 数据库设计

优先检查已有任务相关数据表。

在现有基础上新增或扩展：

## 26.1 tasks

主要字段：

- id。
- task_id。
- task_type。
- task_name。
- project_id。
- parent_task_id。
- business_resource_type。
- business_resource_id。
- comparison_id。
- commit_sha。
- requested_by。
- status。
- priority。
- progress。
- current_stage。
- input_parameters。
- result_reference。
- retry_count。
- max_retries。
- idempotency_key。
- request_fingerprint。
- version。
- created_at。
- queued_at。
- started_at。
- completed_at。
- updated_at。

## 26.2 task_attempts

字段：

- id。
- attempt_id。
- task_id。
- attempt_number。
- execution_status。
- started_at。
- completed_at。
- duration_ms。
- error_code。
- error_message。
- resource_reference。
- recovery_information。

## 26.3 task_events

字段：

- id。
- event_id。
- task_id。
- project_id。
- attempt_id。
- sequence。
- event_type。
- stage。
- status。
- progress。
- message。
- payload。
- created_at。

## 26.4 task_dependencies

字段：

- id。
- task_id。
- depends_on_task_id。
- dependency_type。
- required_status。
- created_at。

## 26.5 task_logs

字段：

- id。
- task_id。
- attempt_id。
- log_level。
- source_module。
- message。
- log_file_reference。
- created_at。

数据库要求：

- 使用 SQLAlchemy 2.x。
- 使用现有 Alembic 迁移。
- 保留已有业务数据。
- 建立任务 ID 唯一约束。
- 建立幂等键必要约束。
- 建立任务状态索引。
- 建立项目索引。
- 建立事件顺序索引。
- 建立父任务索引。
- 建立创建时间索引。
- 明确历史任务保留策略。
- 防止重复创建任务。
- 使用事务或乐观锁控制状态竞争。

SQLite 并发写入需要控制事务长度。

根据实际部署验证 WAL、busy_timeout 等配置是否适用。

不得认为开启 WAL 就可以解决所有并发写入问题。

---

# 27. FastAPI API

复用现有 /api/v1 前缀。

建议接口：

| 方法 | 路径 | 用途 |
|---|---|---|
| POST | /tasks | 创建允许的任务 |
| GET | /tasks | 任务列表 |
| GET | /tasks/{id} | 任务详情 |
| GET | /tasks/{id}/status | 任务状态 |
| GET | /tasks/{id}/progress | 执行进度 |
| GET | /tasks/{id}/children | 子任务列表 |
| GET | /tasks/{id}/dependencies | 任务依赖 |
| GET | /tasks/{id}/attempts | 执行历史 |
| GET | /tasks/{id}/events | 事件历史 |
| GET | /tasks/{id}/logs | 任务日志 |
| GET | /tasks/{id}/result | 业务结果引用 |
| POST | /tasks/{id}/cancel | 请求取消 |
| POST | /tasks/{id}/retry | 请求重试 |
| POST | /tasks/{id}/pause | 请求暂停 |
| POST | /tasks/{id}/resume | 请求恢复 |
| GET | /tasks/{id}/stream | 单任务 SSE |
| GET | /tasks/stream | 全局任务 SSE |
| GET | /tasks/statistics | 任务统计 |
| GET | /tasks/resources | 资源状态 |
| GET | /tasks/types | 支持的任务类型 |

创建任务接口只接受注册且允许用户主动创建的任务类型。

高权限操作继续通过专用业务 API 处理。

不得通过通用任务创建接口直接启动未经授权的补丁应用或代码执行。

## 27.1 创建任务响应

对于成功接收的异步任务，建议返回 HTTP 202。

```json
{
  "task_id": "TASK-001",
  "task_type": "AST_ANALYSIS",
  "status": "QUEUED",
  "progress": 0,
  "status_url": "/api/v1/tasks/TASK-001"
}
```

以上为结构示例。

实际响应必须遵循现有 API 契约。

## 27.2 查询过滤

支持：

- project_id。
- task_type。
- status。
- priority。
- parent_task_id。
- created_from。
- created_to。
- page。
- page_size。

历史任务列表必须分页。

不允许一次性返回全部日志和事件。

## 27.3 兼容性

已有业务 API 不应无说明地改变响应结构。

对同步接口转换为异步任务的情况：

- 提供明确的新接口或版本。
- 更新对应前端。
- 保留必要兼容路径。
- 更新 OpenAPI。
- 记录迁移说明。

---

# 28. 前端开发

复用 Vue 3、Element Plus、Pinia、Axios 和 ECharts。

建议新增：

```text
frontend/src/
├── api/
│   └── tasks.js
├── stores/
│   └── tasks.js
├── composables/
│   ├── useTaskStream.js
│   └── useTaskProgress.js
├── views/
│   └── tasks/
│       ├── TaskCenter.vue
│       ├── TaskDetail.vue
│       ├── TaskHistory.vue
│       └── TaskStatistics.vue
└── components/
    └── tasks/
        ├── TaskStatusTag.vue
        ├── TaskProgressBar.vue
        ├── TaskList.vue
        ├── TaskTimeline.vue
        ├── TaskTree.vue
        ├── TaskLogViewer.vue
        ├── TaskAttemptList.vue
        ├── TaskDependencyPanel.vue
        ├── TaskResourcePanel.vue
        ├── TaskActionDialog.vue
        ├── GlobalTaskIndicator.vue
        └── TaskNotification.vue
```

优先整合已有任务进度组件。

不得在每个业务页面重新实现一套 SSE 客户端。

---

# 29. TaskCenter.vue

建立统一任务中心。

顶部统计：

- 任务总数。
- 排队任务。
- 运行中任务。
- 等待人工审批。
- 已完成任务。
- 失败任务。
- 已取消任务。
- 部分完成任务。

任务表格展示：

- 任务名称。
- 任务类型。
- 所属项目。
- Commit SHA。
- 优先级。
- 当前状态。
- 当前阶段。
- 进度。
- 创建时间。
- 已执行时间。
- 操作按钮。

支持：

- 按项目筛选。
- 按任务类型筛选。
- 按状态筛选。
- 按时间筛选。
- 分页。
- 查看详情。
- 请求取消。
- 请求重试。
- 查看业务结果。
- 跳转人工审批。

所有数据必须来自真实后端。

---

# 30. TaskDetail.vue

任务详情页面包含以下区域：

## 30.1 基本信息

- Task ID。
- Task Type。
- Project。
- Commit SHA。
- Comparison ID。
- 创建时间。
- 开始时间。
- 完成时间。
- 执行耗时。
- 当前状态。

## 30.2 执行进度

- 总体进度。
- 当前阶段。
- 子任务进度。
- 阶段状态。
- 业务提示。
- 未完成原因。

## 30.3 任务树

展示：

- 父任务。
- 子任务。
- 任务依赖。
- 各节点状态。
- 各节点进度。

## 30.4 执行时间线

展示：

- 创建。
- 入队。
- 开始。
- 阶段切换。
- 人工暂停。
- 恢复。
- 重试。
- 失败。
- 完成。

## 30.5 实时日志

支持：

- 日志级别过滤。
- 自动滚动。
- 暂停自动滚动。
- 分页加载历史。
- 复制日志。
- 安全下载任务日志。
- 显示错误原因。

## 30.6 业务结果

根据 TaskType 跳转至：

- Git Diff。
- AST 分析。
- 依赖图。
- 知识库。
- Agent Workflow。
- 风险报告。
- 审批任务。
- 测试结果。
- 修复验证报告。

不得将全部业务详情复制到任务详情页面。

---

# 31. Global Task Indicator

在现有应用顶部导航栏增加全局任务指示器。

展示：

- 正在执行任务数量。
- 等待审批任务数量。
- 最近失败任务数量。
- 最近任务进度。

用户可以：

- 展开最近任务。
- 查看任务状态。
- 跳转任务详情。
- 打开完整任务中心。

切换页面不能导致后台任务停止。

关闭任务详情页面不能导致任务状态丢失。

避免每个组件创建重复 SSE 连接。

优先使用全局共享连接或按需建立连接。

---

# 32. Task Statistics

统计：

- 各类任务数量。
- 各状态任务数量。
- 成功率。
- 失败率。
- 部分完成率。
- 取消率。
- 平均执行耗时。
- 平均排队耗时。
- 重试次数。
- 各任务类型耗时。
- 各项目任务数量。
- 每日任务趋势。
- LLM Token 使用量。
- Sandbox 执行次数。

明确统计口径。

任务成功率不能将正在运行、等待审批的任务直接算作失败。

测试通过率与测试任务完成率必须分开。

Token Usage 使用已有真实模型调用记录，避免重复聚合。

缺失数据使用 null 或明确标注未知。

使用 ECharts 展示任务趋势和状态分布。

---

# 33. 环境变量

所有运行环境配置通过 Windows 系统环境变量读取。

禁止创建 .env 和 .env.example。

建议配置：

| 环境变量 | 建议默认值 |
|---|---:|
| AGENTGUARD_TASK_MAX_CONCURRENT | 6 |
| AGENTGUARD_TASK_QUEUE_CAPACITY | 100 |
| AGENTGUARD_TASK_MAX_RETRIES | 2 |
| AGENTGUARD_TASK_DEFAULT_TIMEOUT | 600 |
| AGENTGUARD_TASK_MAX_PER_PROJECT | 2 |
| AGENTGUARD_TASK_RECOVERY_ENABLED | true |
| AGENTGUARD_TASK_SHUTDOWN_TIMEOUT | 30 |
| AGENTGUARD_TASK_LOG_RETENTION_DAYS | 30 |
| AGENTGUARD_TASK_LOG_MAX_BYTES | 10485760 |
| AGENTGUARD_TASK_EVENT_RETENTION_DAYS | 30 |
| AGENTGUARD_SSE_HEARTBEAT_SECONDS | 15 |
| AGENTGUARD_SSE_MAX_CONNECTIONS | 50 |
| AGENTGUARD_SSE_REPLAY_LIMIT | 1000 |

现有 Phase 04～12 的资源限制配置应统一接入 ResourceManager。

避免同一参数出现多个相互冲突的环境变量。

所有配置必须：

- 集中管理。
- Pydantic 校验。
- 具有合理默认值。
- 具有有效范围。
- 不包含硬编码密钥。

不得擅自修改用户 Windows 系统环境变量。

---

# 34. 性能与安全

## 34.1 性能

- 限制任务队列大小。
- 限制运行任务数量。
- 限制单项目并发。
- 限制数据库写入频率。
- 限制 SSE 连接数量。
- 限制单个订阅者的缓冲队列。
- 限制日志大小。
- 限制事件回放数量。
- 避免高频进度事件阻塞主任务。
- 避免慢速 SSE 客户端拖慢所有任务。
- 避免频繁读取完整报告。
- 使用分页查询历史数据。

## 34.2 安全

- 必须验证当前用户身份。
- 必须验证项目归属。
- 必须验证任务归属。
- 必须验证业务资源归属。
- 禁止跨项目查询任务。
- 禁止任意 Python 执行。
- 禁止任意 Shell 执行。
- 禁止模型自行注册 TaskHandler。
- 禁止任务调度绕过审批。
- 禁止未经授权的 LangGraph Resume。
- 禁止日志泄露密钥。
- 禁止下载任意本地文件。
- 禁止不可信内容直接渲染 HTML。
- 禁止直接修改用户源代码。

任务中心只是统一操作入口，不能成为绕过原有业务安全检查的通道。

---

# 35. 自动化测试

使用 pytest、unittest.mock、Ruff。

## 35.1 Task Registry

测试：

- 正常注册。
- 重复注册。
- 未知任务类型。
- 非法任务参数。
- Handler 能力声明。
- 未授权任务。

## 35.2 Scheduler

测试：

- 调度器启动。
- 调度器关闭。
- 任务入队。
- 任务执行。
- 队列容量。
- 优先级排序。
- 同优先级顺序。
- 并发限制。
- 同项目限制。
- 资源释放。
- Worker 异常。

## 35.3 State Machine

测试：

- 合法状态转换。
- 非法状态转换。
- 终止状态保护。
- 等待审批。
- 暂停。
- 恢复。
- 取消。
- 超时。
- 重试。

## 35.4 Parent / Child Tasks

测试：

- 创建父子任务。
- 任务树查询。
- 必要依赖。
- 可选依赖。
- 循环依赖。
- 父任务取消。
- 子任务失败。
- 资源死锁防护。

## 35.5 Progress

测试：

- 确定进度。
- 不确定进度。
- 阶段权重。
- 父任务进度。
- 重试进度。
- 部分完成。
- 空任务。
- 未知总工作量。

## 35.6 Cancellation

测试：

- 取消排队任务。
- 取消运行任务。
- 重复取消。
- 取消父任务。
- 模型请求取消。
- 外部进程终止。
- Sandbox 容器停止。
- 取消后资源释放。

## 35.7 Retry

测试：

- 临时错误重试。
- 指数退避。
- 最大重试次数。
- 不可重试错误。
- 授权过期。
- 重试历史。
- 多层重试预算。
- 不确定外部副作用。

## 35.8 Persistence and Recovery

测试：

- 任务保存。
- 执行记录保存。
- 事件保存。
- 状态持久化。
- 服务重启恢复。
- 排队任务恢复。
- 中断任务恢复。
- LangGraph Checkpoint 恢复。
- 审批等待状态恢复。
- 遗留 Sandbox 对账。

## 35.9 SSE

测试：

- 正常连接。
- 事件推送。
- 心跳。
- 断线。
- 重连。
- Last-Event-ID。
- 事件回放。
- 事件去重。
- 回放与实时事件交接。
- 多客户端订阅。
- 慢速客户端。
- 过期事件。
- 未授权订阅。

## 35.10 Security

测试：

- 跨项目访问。
- 跨用户访问。
- 越权取消。
- 越权重试。
- 越权恢复。
- 任务参数注入。
- 任意命令注入。
- 审批绕过。
- 路径穿越。
- 日志密钥泄露。
- 重复提交。
- 资源竞争。

执行全部已有后端测试：

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
```

如果项目已经配置 pytest-cov，则执行覆盖率统计。

不得为提高覆盖率伪造业务行为。

---

# 36. 前端自动化测试

覆盖：

- Task Center 加载。
- 任务列表。
- 状态筛选。
- 项目筛选。
- 任务详情。
- 任务树。
- 执行进度。
- 不确定进度。
- 实时日志。
- 任务取消。
- 任务重试。
- 审批跳转。
- 结果页面跳转。
- SSE 实时事件。
- SSE 重连。
- 重复事件过滤。
- Global Task Indicator。
- 请求失败。
- 权限限制。
- 不可信日志安全渲染。

执行：

```powershell
npm run test
npm run build
```

实际命令以现有 package.json 为准。

确保前十二期已有前端功能不出现回归。

---

# 37. 真实端到端联调

必须使用独立临时 Git 测试仓库和测试数据库。

真实模型联调只发送经过授权的测试数据，并使用现有系统环境变量配置。

## 测试一：普通分析任务

1. 注册测试仓库。
2. 创建真实 Git Comparison。
3. 提交 AST 分析任务。
4. 查询任务状态。
5. 观察实时进度。
6. 查询真实分析结果。
7. 检查任务历史。

## 测试二：完整 Agent 任务

1. 启动多 Agent 工作流。
2. 查看父任务状态。
3. 查看 Agent 执行进度。
4. 查看子任务。
5. 查看实时日志。
6. 验证 Token Usage。
7. 生成风险报告。
8. 跳转业务结果。

## 测试三：并发任务

同时提交多个合法任务。

验证：

- 队列运行正常。
- 并发上限有效。
- 任务优先级有效。
- 不发生数据覆盖。
- 不发生资源泄露。

## 测试四：任务取消

分别取消：

- 排队任务。
- 运行中的分析任务。
- 正在流式输出的模型请求。
- 已授权且正在运行的 Sandbox 测试任务。

验证真实资源停止及最终状态。

## 测试五：人工审批

1. 启动需要审批的工作流。
2. 工作流进入 WAITING_APPROVAL。
3. 验证运行资源释放。
4. 使用真实授权用户提交审批。
5. 验证通过原业务服务恢复。
6. 验证重复恢复被阻止。

## 测试六：服务重启

构造：

- 排队任务。
- 等待审批任务。
- 已保存 Checkpoint 的工作流。
- 中断执行的测试任务。

重启后端。

验证：

- 任务记录仍存在。
- 排队任务正确恢复。
- 人工审批不被自动批准。
- 工作流使用原 Thread ID。
- 已确认完成的外部操作不被错误重复。
- 未完成测试不被标记为通过。

## 测试七：SSE 断线

1. 启动任务。
2. 接收部分事件。
3. 断开连接。
4. 保留最后事件 ID。
5. 重新连接。
6. 回放缺失事件。
7. 验证无重复状态覆盖。
8. 验证最终任务状态一致。

## 测试八：修复任务

通过 Phase 12 完整修复流程验证：

- 修复计划。
- 补丁审批。
- 授权检查。
- 隔离工作区。
- Sandbox 测试。
- 任务进度。
- 风险复评。
- 验证报告。
- 任务取消。
- 资源清理。

必须确认原始 Git 仓库未被修改。

如果 Docker 或其他真实安全隔离环境不可用，Sandbox 联调标记 BLOCKED。

不得降级到宿主机执行不可信仓库代码。

## 测试九：前端真实联调

验证：

- 全局任务指示器。
- 任务中心。
- 任务详情。
- 实时进度。
- 实时日志。
- 任务历史。
- 任务树。
- 审批跳转。
- 结果页面跳转。

无法使用真实浏览器时，应记录 BLOCKED 或 NOT RUN。

---

# 38. 验收标准

| 编号 | 验收项目 |
|---|---|
| AC-01 | 前十二期工程检查 |
| AC-02 | 统一任务数据模型 |
| AC-03 | TaskType |
| AC-04 | TaskStatus |
| AC-05 | Task State Machine |
| AC-06 | TaskRegistry |
| AC-07 | BaseTaskHandler |
| AC-08 | TaskContext |
| AC-09 | TaskScheduler |
| AC-10 | Async Task Queue |
| AC-11 | Task Priority |
| AC-12 | 队列容量限制 |
| AC-13 | 并发任务管理 |
| AC-14 | ResourceManager |
| AC-15 | 项目级并发限制 |
| AC-16 | Parent / Child Tasks |
| AC-17 | Task Dependency |
| AC-18 | 循环依赖防护 |
| AC-19 | 任务进度管理 |
| AC-20 | 阶段加权进度 |
| AC-21 | 不确定进度 |
| AC-22 | 排队任务取消 |
| AC-23 | 运行任务取消 |
| AC-24 | 外部进程停止 |
| AC-25 | Sandbox 停止 |
| AC-26 | Task Timeout |
| AC-27 | 自动重试 |
| AC-28 | 手动重试 |
| AC-29 | Retry Policy |
| AC-30 | TaskAttempt |
| AC-31 | 幂等键 |
| AC-32 | 重复执行防护 |
| AC-33 | 任务状态持久化 |
| AC-34 | 服务重启恢复 |
| AC-35 | LangGraph Checkpoint 集成 |
| AC-36 | Human Approval 集成 |
| AC-37 | 审批等待资源释放 |
| AC-38 | Sandbox 资源对账 |
| AC-39 | Unified Event Bus |
| AC-40 | TaskEvent Schema |
| AC-41 | 关键事件持久化 |
| AC-42 | 单任务 SSE |
| AC-43 | 全局任务 SSE |
| AC-44 | SSE 心跳 |
| AC-45 | SSE 重连 |
| AC-46 | Event Replay |
| AC-47 | 事件去重 |
| AC-48 | 订阅权限隔离 |
| AC-49 | Task Logging |
| AC-50 | 日志分页 |
| AC-51 | 日志大小限制 |
| AC-52 | 日志敏感信息脱敏 |
| AC-53 | Git 模块集成 |
| AC-54 | AST 模块集成 |
| AC-55 | Dependency 模块集成 |
| AC-56 | RAG 模块集成 |
| AC-57 | LLM 模块集成 |
| AC-58 | Agent Workflow 集成 |
| AC-59 | Risk Engine 集成 |
| AC-60 | Approval Engine 集成 |
| AC-61 | Remediation 集成 |
| AC-62 | Test Execution 集成 |
| AC-63 | 独立测试计划能力检查与补齐 |
| AC-64 | Report Generation 集成 |
| AC-65 | 数据库迁移 |
| AC-66 | Task API |
| AC-67 | Task Statistics API |
| AC-68 | Task Resource API |
| AC-69 | TaskCenter |
| AC-70 | TaskDetail |
| AC-71 | TaskHistory |
| AC-72 | TaskTimeline |
| AC-73 | TaskTree |
| AC-74 | TaskLogViewer |
| AC-75 | GlobalTaskIndicator |
| AC-76 | TaskStatistics |
| AC-77 | 前端 SSE 集成 |
| AC-78 | 任务权限验证 |
| AC-79 | 审批绕过防护 |
| AC-80 | 原始仓库保护 |
| AC-81 | 后端单元测试 |
| AC-82 | 后端集成测试 |
| AC-83 | 前端自动化测试 |
| AC-84 | Ruff 检查 |
| AC-85 | 前端构建 |
| AC-86 | 真实任务调度联调 |
| AC-87 | 真实 Agent 任务联调 |
| AC-88 | 真实取消联调 |
| AC-89 | 真实重启恢复联调 |
| AC-90 | 真实 SSE 重连联调 |
| AC-91 | 真实审批恢复联调 |
| AC-92 | 真实 Sandbox 任务联调 |
| AC-93 | 前十二期回归测试 |
| AC-94 | 开发文档更新 |
| AC-95 | Phase 13 总结生成 |

验收状态：

- PASS。
- FAIL。
- BLOCKED。
- NOT RUN。

每项 PASS 必须具有实际测试依据。

不能将 Mock 测试通过冒充真实业务联调成功。

---

# 39. 文档交付

新增：

```text
docs/
├── architecture/
│   ├── task-management-design.md
│   ├── task-scheduler-design.md
│   ├── task-recovery-design.md
│   └── unified-sse-design.md
├── development/
│   ├── Phase-13.md
│   └── Phase-13-implementation-plan.md
└── acceptance/
    └── Phase-13-summary.md
```

更新：

- README.md。
- 数据库设计文档。
- 系统总体架构文档。
- Multi-Agent 架构文档。
- Approval 系统文档。
- Remediation 架构文档。
- Sandbox 安全文档。
- API 文档。
- Windows 启动和运行说明。

文档必须明确当前部署限制。

不得将单进程 asyncio 调度器描述为分布式任务平台。

---

# 40. Codex 最终执行指令

现在正式开始 AgentGuard Phase 13 开发。

完整检查前十二期实际工程代码，不得仅依赖开发总结判断功能已经实现。

检查完成后生成：

docs/development/Phase-13-implementation-plan.md

然后连续执行以下批次，无需等待用户逐批确认。

## Batch 13-A：任务基础模型

- TaskType。
- TaskStatus。
- TaskSchema。
- TaskStateMachine。
- TaskContext。
- TaskRegistry。
- BaseTaskHandler。

## Batch 13-B：异步调度

- TaskScheduler。
- TaskQueue。
- Worker。
- Priority。
- ResourceManager。
- FastAPI Lifespan。
- 并发控制。

## Batch 13-C：任务生命周期

- Parent / Child Tasks。
- Task Dependency。
- Cancellation。
- Timeout。
- Retry。
- Idempotency。
- TaskAttempt。

## Batch 13-D：持久化与恢复

- SQLAlchemy Models。
- Alembic Migration。
- TaskRepository。
- TaskRecovery。
- Checkpoint Integration。
- Approval Integration。
- Sandbox Recovery。

## Batch 13-E：事件与实时进度

- ProgressTracker。
- ProgressCalculator。
- EventBus。
- EventPersistence。
- SSE Publisher。
- EventReplay。
- Heartbeat。
- Reconnection。

## Batch 13-F：日志与统计

- TaskLogger。
- LogStore。
- Sensitive Information Sanitizer。
- Log Rotation。
- TaskStatistics。
- Resource Statistics。

## Batch 13-G：现有业务整合

依次整合：

1. Git。
2. AST。
3. Dependency。
4. RAG。
5. LLM。
6. LangGraph Agent。
7. Risk Engine。
8. Approval。
9. Remediation。
10. Test Execution。
11. Report Generation。

检查原始项目说明书中的独立测试计划及测试执行能力，补齐前期遗漏。

## Batch 13-H：FastAPI 接口

- Task API。
- Task Status API。
- Task Progress API。
- Task Events API。
- Task Logs API。
- Task Statistics API。
- Task Resource API。
- Cancel API。
- Retry API。
- Pause / Resume API。

## Batch 13-I：前端

- Task Center。
- Task Detail。
- Task History。
- Task Timeline。
- Task Tree。
- Task Logs。
- Task Statistics。
- Global Task Indicator。
- 统一 SSE 客户端。

## Batch 13-J：测试与验收

- 后端单元测试。
- 后端集成测试。
- 并发测试。
- 取消测试。
- 重试测试。
- 恢复测试。
- SSE 测试。
- 权限测试。
- Sandbox 安全测试。
- 前端自动化测试。
- Ruff。
- Frontend Build。
- 真实端到端联调。
- 前十二期回归测试。

## Batch 13-K：文档交付

生成全部设计文档和：

docs/acceptance/Phase-13-summary.md

完成 AC-01 至 AC-95 验收。

---

# 41. 开发约束

1. 不重复实现前十二期业务能力。
2. 不擅自推翻现有工程架构。
3. 不删除已有数据库数据。
4. 不创建 .env 或 .env.example。
5. 所有运行配置使用系统环境变量。
6. 不引入不必要的分布式中间件。
7. 不允许无限任务并发。
8. 不允许无限队列。
9. 不允许无限重试。
10. 不允许无限日志。
11. 不允许模拟任务进度冒充真实进度。
12. 不允许任务状态覆盖真实业务结果。
13. 不允许任务系统绕过人工审批。
14. 不允许未经授权恢复工作流。
15. 不允许未经授权执行测试。
16. 不允许宿主机直接执行不可信代码。
17. 不允许取消任务后遗留失控进程。
18. 不允许错误删除用户原始仓库。
19. 不允许重复应用补丁。
20. 不允许旧审批授权新补丁。
21. 不允许跨项目访问任务。
22. 不允许记录 API Key。
23. 不允许伪造模型 Token Usage。
24. 不允许伪造测试结果。
25. 不允许擅自 Git Commit 或 Push。
26. 所有数据库变更通过 Alembic。
27. 所有新接口必须进行参数和权限校验。
28. 所有阶段验收必须保留真实证据。

每批完成后执行相关测试，修复问题，再进入下一批。

若前置功能缺失：

- 记录具体问题。
- 标记 BLOCKED。
- 尽可能完成独立功能。
- 不允许用静态假数据掩盖问题。

---

# 42. 最终交付目标

Phase 13 完成后，AgentGuard 必须能够：

1. 将耗时业务操作提交为统一任务。
2. 使用 asyncio 调度任务。
3. 限制任务并发数量。
4. 管理任务优先级。
5. 管理任务依赖。
6. 管理父子任务。
7. 保存任务运行状态。
8. 实时展示任务进度。
9. 实时展示执行日志。
10. 支持取消和受控重试。
11. 支持服务重启后的任务恢复。
12. 复用 LangGraph Checkpoint。
13. 支持人工审批等待和授权恢复。
14. 管理 Sandbox 生命周期。
15. 支持 SSE 断线重连和事件回放。
16. 提供统一任务中心。
17. 查看历史任务及业务结果。
18. 统计任务状态和执行耗时。
19. 保证前十二期核心功能正常运行。
20. 保证项目数据、审批授权和执行资源安全。

最终生成：

docs/acceptance/Phase-13-summary.md

总结必须包含：

- 实际工程检查结果。
- 新增及修改文件。
- 任务调度架构。
- 状态机设计。
- 任务类型清单。
- 各业务模块集成情况。
- 并发资源控制。
- 任务恢复机制。
- SSE 协议设计。
- 数据库迁移结果。
- API 清单。
- 前端功能。
- 自动化测试数量。
- 通过、失败和跳过数量。
- 真实联调结果。
- AC-01 至 AC-95 验收结果。
- 已知问题。
- 原始需求遗漏检查结果。
- Phase 14 后续建议。

Phase 13 完成后停止开发，不得提前进入 Phase 14。

现在开始实际执行 AgentGuard Phase 13 开发任务，必须修改真实工程代码、运行测试、完成前后端联调并生成验收总结。