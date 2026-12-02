# AgentGuard V1.0 — Phase 11 人工审查、风险审批与安全操作授权系统开发任务书

**项目名称：** AgentGuard  
**开发阶段：** Phase 11  
**阶段名称：** Human-in-the-loop & Approval Governance  
**前置阶段：** Phase 01～10  
**核心技术：** LangGraph 1.x、LangChain 1.x、FastAPI、SQLAlchemy、Vue 3  
**开发目标：** 建立具有人工审查、审批策略、权限控制、工作流暂停恢复和完整审计能力的安全审批系统。

---

# 1. 项目背景

AgentGuard 是一个基于 AI Agent 的代码变更安全分析平台。

前十期已经建立：

- Git Diff 代码变更分析。
- Python AST 代码结构分析。
- NetworkX 模块依赖分析。
- ChromaDB RAG 知识库。
- DeepSeek 大模型接入。
- LangChain 1.x LLM 基础设施。
- LangGraph 1.x 多 Agent 工作流。
- Supervisor Agent。
- 专业分析 Agent。
- Evidence 证据管理。
- Risk Assessment 风险评估。
- Risk Scoring 风险评分。
- Risk Policy Engine。
- Risk Confidence 可信度评估。
- Evidence Graph。
- 风险解释和修复建议。
- JSON、Markdown、HTML 分析报告。
- 历史风险比较。

Phase 11 不重复实现这些功能。

本期重点建立人类参与的风险治理机制。

当 AgentGuard 完成代码变更安全分析后，系统应当能够根据风险等级、项目策略和审批规则，创建人工审查任务。

审批人员可以：

- 查看风险分析报告。
- 查看风险证据。
- 确认风险。
- 驳回风险结论。
- 要求补充分析。
- 要求修改分析报告。
- 批准分析结果。
- 拒绝分析结果。
- 留下审批意见。

系统必须记录所有操作，并确保审批决定无法被 AI Agent 绕过。

# 2. 本期核心目标

必须实现：

1. Human Review Management。
2. Approval Workflow Engine。
3. Approval Policy Engine。
4. Approval State Machine。
5. Reviewer Management。
6. Role-Based Access Control。
7. Permission Management。
8. Multi-level Approval。
9. Sequential Approval。
10. Parallel Approval。
11. Approval Quorum。
12. Separation of Duties。
13. Approval Assignment。
14. Approval Delegation（受限委托）。
15. Approval Timeout。
16. Approval Expiration。
17. Risk Review。
18. Risk Confirmation。
19. Risk Rejection。
20. Revision Request。
21. Additional Analysis Request。
22. LangGraph Interrupt Integration。
23. LangGraph Resume Integration。
24. Checkpoint Integration。
25. Approval History。
26. Immutable Audit Log。
27. Approval Notification。
28. SSE Real-time Updates。
29. Frontend Review Dashboard。
30. Approval Detail。
31. Review History。
32. Approval Statistics。
33. Automated Tests。

# 3. 本期开发边界

本期不开发：

- 自动修改源代码。
- 自动 Git Commit。
- 自动 Git Push。
- 自动合并 Pull Request。
- 自动部署。
- 自动执行修复脚本。
- 自动执行任意 Shell。
- 自动修改数据库业务数据。
- 完整 CI/CD 集成。

本期审批的对象是代码变更安全分析结果、风险发现和后续操作授权申请。

**审批通过只表示授权或确认，不代表已经执行了代码修改。**

Phase 12 才进一步建设受控修复、补丁生成和安全验证闭环。

---

# 4. 整体系统架构

```text
             Phase 09 Multi-Agent
                      |
                      v
             Phase 10 Risk Engine
                      |
                      v
              Risk Analysis Report
                      |
                      v
             Approval Policy Engine
                      |
                      v
              Approval Workflow
                      |
           +----------+----------+
           |                     |
           v                     v
      Auto Pass             Human Review
           |                     |
           |                     v
           |               Approval Request
           |                     |
           |                     v
           |                Reviewer UI
           |                     |
           |            +--------+--------+
           |            |        |        |
           |            v        v        v
           |          Approve  Reject  Revision
           |            |        |        |
           +------------+--------+--------+
                        |
                        v
                 Decision Validator
                        |
                        v
                 Approval Service
                        |
                        v
                LangGraph Resume
                        |
                        v
                Workflow Continuation
                        |
                        v
                 Audit Persistence
                        |
                        v
                   Vue 3 UI
```

要求：

- 审批规则由后端决定。
- Agent 不拥有审批权限。
- 模型不能批准自己的分析结果。
- 前端不能直接修改审批状态。
- 审批结果必须经过后端权限校验。
- LangGraph 恢复必须经过审批服务。
- 每次审批必须留下审计记录。
- 所有审批必须绑定具体项目、Commit 和报告版本。

---

# 5. Approval Workflow Engine

建立统一审批工作流引擎。

建议目录：

```text
backend/app/approval/
├── __init__.py
├── engine.py
├── manager.py
├── service.py
├── schemas.py
├── exceptions.py
├── state_machine.py
├── transition.py
├── policy.py
├── assignment.py
├── reviewer.py
├── delegation.py
├── expiration.py
├── notification.py
├── audit.py
├── authorization.py
│
├── workflows/
│   ├── __init__.py
│   ├── base.py
│   ├── sequential.py
│   ├── parallel.py
│   └── quorum.py
│
├── policies/
│   ├── __init__.py
│   ├── registry.py
│   ├── evaluator.py
│   ├── schemas.py
│   └── defaults.py
│
├── decisions/
│   ├── __init__.py
│   ├── validator.py
│   └── processor.py
│
└── integrations/
    ├── __init__.py
    └── langgraph.py
```

目录以实际工程架构为准。

## 5.1 ApprovalEngine

统一入口：

```python
class ApprovalEngine:

    async def create_approval(
        self,
        assessment_id: str,
        project_id: int,
        requested_by: str,
    ):
        raise NotImplementedError

    async def submit_decision(
        self,
        approval_id: str,
        reviewer_id: str,
        decision: str,
        comment: str,
    ):
        raise NotImplementedError

    async def get_approval(
        self,
        approval_id: str,
    ):
        raise NotImplementedError

    async def cancel_approval(
        self,
        approval_id: str,
        operator_id: str,
    ):
        raise NotImplementedError
```

职责：

- 创建审批任务。
- 加载审批策略。
- 计算审批人。
- 生成审批步骤。
- 维护审批状态。
- 验证审批权限。
- 处理审批决定。
- 判断审批是否完成。
- 触发 LangGraph Resume。
- 记录审批历史。
- 生成审计事件。

所有审批业务逻辑必须由后端 Service 执行。

禁止在 FastAPI Router 中直接操作数据库审批状态。

# 6. Approval State Machine

必须建立严格的审批状态机。

## 6.1 审批主状态

```python
class ApprovalStatus(str, Enum):

    PENDING = "PENDING"

    IN_REVIEW = "IN_REVIEW"

    APPROVED = "APPROVED"

    REJECTED = "REJECTED"

    NEEDS_REVISION = "NEEDS_REVISION"

    CANCELLED = "CANCELLED"

    EXPIRED = "EXPIRED"

    BLOCKED = "BLOCKED"
```

## 6.2 状态流转

```text
                 PENDING
                    |
                    v
                 IN_REVIEW
                    |
       +------------+-------------+
       |            |             |
       v            v             v
   APPROVED      REJECTED    NEEDS_REVISION
       |            |             |
       v            v             v
  COMPLETED      REJECTED     REVISION_PENDING
                                  |
                                  v
                              IN_REVIEW

其他终止状态：
CANCELLED
EXPIRED
BLOCKED
```

具体以现有审批状态模型设计为准。

要求：

- 只允许合法状态转换。
- 已终止的审批不能直接恢复。
- 过期审批不能被普通审批操作覆盖。
- 拒绝审批不能通过修改数据库状态重新变成批准。
- 修改申请必须创建新的审批版本或重新进入受控修订流程。
- 所有状态转换必须记录操作者和时间。
- 并发审批必须防止重复处理。

## 6.3 状态转换白名单

例如：

| 当前状态 | 操作 | 目标状态 |
|---|---|---|
| PENDING | 开始审查 | IN_REVIEW |
| IN_REVIEW | 批准 | APPROVED |
| IN_REVIEW | 拒绝 | REJECTED |
| IN_REVIEW | 要求修改 | NEEDS_REVISION |
| PENDING | 取消 | CANCELLED |
| IN_REVIEW | 取消 | CANCELLED |
| PENDING | 到期 | EXPIRED |
| IN_REVIEW | 到期 | EXPIRED |

必须由 StateMachine 统一管理。

不能让 API 接口直接传入任意目标状态。

---

# 7. Approval Policy Engine

建立独立审批策略引擎。

负责根据项目、风险等级、风险类型和操作类型决定审批流程。

## 7.1 默认策略

建议初始规则：

| 风险等级 | 审批要求 |
|---|---|
| LOW | 可自动完成分析确认，允许抽查 |
| MEDIUM | 至少一名 Reviewer 审查 |
| HIGH | 至少一名具备高级审查权限的 Reviewer 批准 |
| CRITICAL | 两名不同 Reviewer 审批 |
| UNKNOWN | 不允许自动批准，必须人工复核 |

注意：

以上为初始策略模板，必须支持项目级配置。

CRITICAL 风险如果缺少必要证据，应进入 BLOCKED 或 NEEDS_REVISION，而不是直接批准。

## 7.2 ApprovalPolicy

```python
class ApprovalPolicy(BaseModel):

    policy_id: str

    policy_name: str

    enabled: bool

    applicable_risk_levels: list[str]

    approval_mode: str

    required_approvals: int

    reviewer_roles: list[str]

    require_distinct_reviewers: bool

    allow_self_approval: bool

    timeout_minutes: int

    require_comment_on_rejection: bool

    require_comment_on_revision: bool
```

## 7.3 审批模式

必须支持：

### SEQUENTIAL

顺序审批。

例如：

```text
Developer Review
      |
      v
Security Review
      |
      v
Final Approval
```

前一个步骤完成后才能进入下一步骤。

### PARALLEL

并行审批。

例如：

```text
        +--> Security Reviewer --+
        |                         |
Request +--> Technical Reviewer -+--> Result
        |                         |
        +--> Project Owner -------+
```

必须等待策略要求的审批结果。

### QUORUM

达到规定数量的有效批准后完成。

例如：

- 需要 3 名审批人中的 2 人批准。
- 任意一名审批人拒绝时，根据策略决定是否终止。
- 必须防止同一用户重复投票。
- 必须记录所有投票。

## 7.4 Policy Registry

提供：

```python
register_policy()
get_policy()
list_policies()
enable_policy()
disable_policy()
validate_policy()
evaluate_policy()
```

要求：

- 策略 ID 唯一。
- 策略版本可追踪。
- 策略修改需要权限。
- 已创建审批任务使用策略快照。
- 修改当前策略不能改变历史审批规则。
- 策略执行过程必须记录。
- 禁止通过 AI Prompt 动态生成并执行审批策略。

---

# 8. Reviewer 与角色权限管理

优先复用现有用户认证和权限体系。

如果现有项目没有完整 RBAC，则实现最小可用 RBAC，不要重复建立用户认证系统。

## 8.1 角色设计

建议角色：

| 角色 | 权限 |
|---|---|
| ADMIN | 系统管理、审批策略管理 |
| PROJECT_OWNER | 项目审批管理 |
| DEVELOPER | 发起分析、查看授权范围内的结果 |
| REVIEWER | 普通风险审查 |
| SECURITY_REVIEWER | 高风险及安全审查 |
| APPROVER | 审批授权 |
| AUDITOR | 只读审计 |
| VIEWER | 只读查看 |

角色可以通过现有项目角色系统实现。

## 8.2 权限设计

建议权限：

```text
approval:create
approval:view
approval:review
approval:approve
approval:reject
approval:request_revision
approval:cancel
approval:assign
approval:delegate
approval:policy:read
approval:policy:write
approval:audit:read
approval:admin
```

要求：

- 后端必须验证权限。
- 不允许只通过前端隐藏按钮实现权限控制。
- 必须验证项目归属。
- 必须验证 Reviewer 是否在审批任务分配范围内。
- 必须验证用户账号状态。
- 必须验证审批任务是否有效。
- 不允许普通开发人员修改自己的审批权限。

## 8.3 Separation of Duties

必须实现职责分离。

建议：

- 审批发起人默认不能批准自己的审批申请。
- 报告生成 Agent 不能作为审批人。
- 系统服务账号不能伪装成人工审批人。
- CRITICAL 审批必须由不同用户完成。
- 委托审批不能绕过不同审批人的要求。
- 管理员修改审批策略不能自动获得该审批任务的批准权。

特殊情况下的例外必须由明确的策略配置控制，并写入审计日志。

---

# 9. Approval Assignment

建立审批人分配服务。

支持：

1. 手动指定审批人。
2. 根据项目角色自动分配。
3. 根据风险等级分配。
4. 根据风险类别分配。
5. 根据审批策略分配。
6. 顺序审批人分配。
7. 并行审批人分配。

例如：

```text
SECURITY_CHANGE
      |
      v
Security Reviewer

API_CHANGE
      |
      v
Technical Reviewer

CRITICAL
      |
      v
Security Reviewer
      +
Senior Approver
```

要求：

- 所有审批人必须是真实有效用户。
- 审批人必须具有对应权限。
- 不能把 AI Agent 分配为人工审批人。
- 不能因为找不到审批人就自动批准。
- 找不到审批人时进入 BLOCKED。
- 审批人离职或账号禁用时需要重新分配。
- 重新分配必须记录原因和操作者。

---

# 10. Approval Decision

建立统一审批决定模型。

## 10.1 Decision 类型

```python
class ApprovalDecision(str, Enum):

    APPROVE = "APPROVE"

    REJECT = "REJECT"

    REQUEST_REVISION = "REQUEST_REVISION"

    REQUEST_ADDITIONAL_ANALYSIS = (
        "REQUEST_ADDITIONAL_ANALYSIS"
    )
```

## 10.2 Decision Schema

```python
class ApprovalDecisionRequest(BaseModel):

    decision: ApprovalDecision

    comment: str | None = None

    selected_findings: list[str] = []

    revision_requirements: list[str] = []

    additional_analysis_scope: list[str] = []
```

## 10.3 决策验证

必须验证：

- 用户是否具有审批权限。
- 用户是否是当前审批人。
- 当前审批状态是否合法。
- 当前步骤是否允许该操作。
- 是否已经提交过决定。
- 是否超过审批期限。
- 必要意见是否填写。
- 是否满足多人审批条件。
- 当前报告版本是否仍然有效。
- 当前 Commit 是否与审批绑定一致。

## 10.4 风险复核

Reviewer 可以针对单条 Risk Finding 执行：

- CONFIRM。
- DISPUTE。
- REQUEST_MORE_EVIDENCE。
- MARK_FALSE_POSITIVE。
- REQUEST_REANALYSIS。

注意：

人工驳回风险发现不意味着删除原始 Agent Finding。

必须保留：

- 原始 AI Finding。
- 人工判断。
- 判断原因。
- 判断人。
- 时间。
- 相关证据。
- 最终状态。

---

# 11. Approval Revision

建立修订申请机制。

Reviewer 可以要求：

- 补充 Evidence。
- 重新运行特定 Agent。
- 重新执行某项风险规则。
- 修改分析报告说明。
- 补充测试影响分析。
- 重新评估风险等级。

Revision Request 必须结构化。

```python
class RevisionRequest(BaseModel):

    revision_id: str

    approval_id: str

    requested_by: str

    revision_type: str

    target_findings: list[str]

    required_actions: list[str]

    reason: str

    status: str
```

要求：

- 修订申请必须关联原审批任务。
- 修订不得覆盖原始报告。
- 新报告必须生成新版本。
- 新报告必须保留原始 Commit。
- 修订完成后必须重新验证证据。
- 必要时重新触发审批策略。
- 历史审批记录不能删除。

---

# 12. LangGraph Interrupt / Resume 集成

这是本期最重要的技术集成部分。

复用 Phase 09 Checkpoint 和 LangGraph Runtime。

## 12.1 工作流设计

```text
Risk Assessment
      |
      v
Risk Report Generated
      |
      v
Approval Policy Evaluation
      |
      +----------------------+
      |                      |
      v                      v
Auto Pass               Human Approval
      |                      |
      |                      v
      |                 interrupt()
      |                      |
      |                      v
      |                 Checkpoint
      |                      |
      |                      v
      |                Reviewer Decision
      |                      |
      |                      v
      |                 Decision Check
      |                      |
      |              +-------+-------+
      |              |       |       |
      |              v       v       v
      |           Approve  Reject  Revision
      |              |       |       |
      +--------------+-------+-------+
                     |
                     v
               Workflow Result
```

## 12.2 Approval Interrupt Node

实现：

```python
from langgraph.types import interrupt


async def approval_interrupt_node(state):

    approval_context = {
        "approval_id": state["approval_id"],
        "report_id": state["report_id"],
        "project_id": state["project_id"],
        "commit_sha": state["commit_sha"],
        "approval_status": "PENDING",
    }

    decision = interrupt(approval_context)

    return {
        "approval_decision": decision
    }
```

以上为结构示例。

实际实现必须：

- 通过现有 LangGraph Runtime 执行。
- 使用原有 Checkpointer。
- 使用唯一 workflow_run_id。
- 使用原 thread_id。
- 将审批上下文序列化。
- 将审批结果写入业务数据库。
- 由审批服务验证结果。
- 防止重复 Resume。

## 12.3 Resume

批准后：

```python
from langgraph.types import Command

await graph.ainvoke(
    Command(
        resume={
            "decision": "APPROVE",
            "approval_id": approval_id,
        }
    ),
    config={
        "configurable": {
            "thread_id": thread_id
        }
    }
)
```

实际参数必须由后端审批服务生成，不能直接信任前端提交的 Resume Payload。

## 12.4 重要安全约束

- 前端不能直接调用 LangGraph Resume。
- Resume 必须经过 ApprovalService。
- Resume 必须经过权限验证。
- Resume 必须经过状态机验证。
- Resume 必须检查审批版本。
- Resume 必须检查 Thread ID 与 Approval ID 的绑定。
- 不能通过猜测 Thread ID 恢复其他工作流。
- 不能重复提交相同审批结果。
- 不允许直接修改 Checkpoint 绕过审批服务。
- interrupt 之前不能执行不可重复的外部副作用。
- 恢复节点可能从节点开头重新执行，必须保证幂等。
- interrupt 不能被普通 try/except 意外吞掉。

特别注意：

LangGraph 的 interrupt 在恢复时会从所在节点的开头重新执行，因此审批记录创建、通知发送等外部副作用必须采用幂等设计，不能放在会因恢复而重复执行的非幂等代码路径中。

---

# 13. 审批任务超时与过期

实现 ApprovalExpirationService。

支持：

- 审批超时。
- 审批任务过期。
- 审批人长期未处理。
- 超时提醒。
- 管理员重新分配。
- 过期任务关闭。

要求：

- 不能因为审批超时自动批准。
- CRITICAL 审批超时必须保持未批准状态。
- 超时任务必须记录原因。
- 超时任务必须可以查询。
- 重新分配必须记录历史。
- 过期审批不能直接 Resume 为 APPROVED。
- 重新发起审批必须建立新版本或新任务。

后台调度优先复用项目已有任务机制。

如果没有调度框架，可以实现轻量异步调度，但必须考虑进程重启后的任务恢复。

---

# 14. 审批委托

本期实现受限的审批委托。

支持：

- 临时委托。
- 指定代理人。
- 委托开始时间。
- 委托结束时间。
- 委托范围。
- 委托撤销。

委托必须满足：

1. 原审批人具有委托权限。
2. 代理人具有相应审批角色。
3. 不能通过委托突破 CRITICAL 双人审批。
4. 不能委托给自己。
5. 不能形成循环委托。
6. 委托必须记录原始审批人和代理人。
7. 代理人的决定以代理身份记录。
8. 委托过期后立即失效。

本期不实现复杂组织架构和自动排班。

---

# 15. Immutable Audit Log

这是 AgentGuard 安全治理能力的重要部分。

新增不可变审计日志。

记录：

- 审批任务创建。
- 审批策略命中。
- 审批人分配。
- 审批人重新分配。
- 审批开始。
- 风险确认。
- 风险驳回。
- 审批通过。
- 审批拒绝。
- 修订请求。
- 审批委托。
- 审批取消。
- 审批过期。
- 工作流暂停。
- 工作流恢复。
- 权限拒绝。
- 管理员操作。

## 15.1 AuditLog Schema

```python
class ApprovalAuditEvent(BaseModel):

    event_id: str

    approval_id: str

    actor_id: str

    actor_type: str

    action: str

    previous_status: str | None

    new_status: str | None

    reason: str | None

    resource_type: str

    resource_id: str

    timestamp: datetime

    request_id: str | None

    metadata: dict
```

## 15.2 审计安全

- 审计日志只允许追加。
- 普通用户不能修改。
- 普通用户不能删除。
- 审批管理员不能修改历史决定。
- 不允许记录 API Key。
- 不允许记录完整敏感代码。
- 记录来源 IP 时遵循现有隐私策略。
- 记录请求 ID。
- 记录操作人。
- 记录操作时间。
- 记录前后状态。
- 记录失败操作。
- 支持按审批 ID 查询。
- 支持按用户查询。
- 支持按项目查询。

可选实现哈希链：

```text
Event 001
    |
    v
Event 002
    |
    v
Event 003
    |
    v
Event 004
```

每条记录可以保存：

- previous_hash。
- current_hash。
- event_payload_hash。

验证审计记录是否被篡改。

注意：

哈希链可以检测部分篡改，但如果攻击者可以同时重写整条链及其锚点，就不能单独保证防篡改。必须限制数据库写权限，并保留独立的审计备份策略。

---

# 16. Approval Notification

建立通知服务。

通知类型：

- APPROVAL_CREATED。
- APPROVAL_ASSIGNED。
- APPROVAL_REMINDER。
- APPROVAL_APPROVED。
- APPROVAL_REJECTED。
- APPROVAL_REVISION_REQUESTED。
- APPROVAL_EXPIRED。
- APPROVAL_CANCELLED。

本期优先实现站内通知。

如果项目已经有邮件通知服务，可以复用；没有则不强制新增第三方服务。

要求：

- 通知记录可查询。
- 支持已读和未读。
- 通知失败不改变审批结果。
- 通知发送必须幂等。
- 不在通知中泄露敏感代码。
- 通知必须绑定 approval_id。
- 支持前端实时刷新。

---

# 17. SSE 实时审批进度

复用 Phase 08、Phase 09 已有 SSE 基础设施。

建议事件：

```text
approval_created
approval_assigned
approval_started
reviewer_joined
finding_confirmed
finding_disputed
approval_decision_submitted
approval_step_completed
approval_approved
approval_rejected
revision_requested
approval_expired
approval_cancelled
workflow_paused
workflow_resumed
```

事件字段：

- event_id。
- approval_id。
- workflow_run_id。
- project_id。
- actor_id（按权限展示）。
- event_type。
- current_status。
- timestamp。
- message。

要求：

- 前端能够实时显示审批状态。
- 只向有权限的用户推送。
- 不暴露其他项目的审批信息。
- 支持客户端断开。
- 支持重连。
- 支持通过事件 ID 查询后续事件。
- 不把 SSE 当作审批数据的唯一存储。
- 数据库状态为最终可信来源。

---

# 18. 数据库设计

复用现有 SQLAlchemy Base、Alembic 和用户认证体系。

新增或扩展以下表。

## 18.1 approval_requests

字段：

- id。
- approval_id。
- project_id。
- assessment_id。
- report_id。
- workflow_run_id。
- thread_id。
- commit_sha。
- report_version。
- approval_type。
- approval_status。
- policy_id。
- policy_version。
- requested_by。
- requested_at。
- expires_at。
- completed_at。
- version。
- created_at。
- updated_at。

要求：

report_id、report_version、commit_sha 必须绑定审批任务，防止审批对象在审批过程中被替换。

## 18.2 approval_steps

字段：

- id。
- approval_id。
- step_order。
- step_name。
- approval_mode。
- required_approvals。
- step_status。
- started_at。
- completed_at。

## 18.3 approval_assignments

字段：

- id。
- approval_id。
- step_id。
- reviewer_id。
- assignment_status。
- assigned_by。
- assigned_at。
- due_at。

## 18.4 approval_decisions

字段：

- id。
- approval_id。
- step_id。
- reviewer_id。
- decision。
- comment。
- decision_payload。
- submitted_at。
- request_id。

必须建立唯一约束，防止同一审批步骤同一用户重复投票。

## 18.5 approval_policies

字段：

- id。
- policy_id。
- policy_name。
- policy_version。
- policy_data。
- enabled。
- created_by。
- created_at。
- updated_at。

## 18.6 approval_revisions

字段：

- id。
- revision_id。
- approval_id。
- requested_by。
- revision_type。
- requirements。
- revision_status。
- created_at。
- completed_at。

## 18.7 approval_delegations

字段：

- id。
- delegation_id。
- delegator_id。
- delegate_id。
- scope。
- starts_at。
- expires_at。
- status。
- created_at。

## 18.8 approval_audit_logs

字段：

- id。
- event_id。
- approval_id。
- project_id。
- actor_id。
- actor_type。
- action。
- previous_status。
- new_status。
- reason。
- event_payload。
- previous_hash。
- current_hash。
- request_id。
- created_at。

## 18.9 user_notifications

如果项目已有通知表，优先复用。

否则创建：

- id。
- user_id。
- notification_type。
- title。
- content。
- resource_type。
- resource_id。
- is_read。
- created_at。

要求：

- 业务表和审计表建立索引。
- 审批决定具有唯一约束。
- 支持数据库事务。
- 支持乐观锁或行级并发保护。
- 所有数据库修改通过 Alembic。
- 不删除前十期历史数据。
- 审批策略必须保留历史版本。

---

# 19. FastAPI API 设计

所有接口复用现有认证和权限体系。

建议接口：

## 审批任务

| 方法 | 路径 | 功能 |
|---|---|---|
| POST | /approvals | 创建审批任务 |
| GET | /approvals | 审批任务列表 |
| GET | /approvals/{approval_id} | 审批详情 |
| GET | /approvals/{approval_id}/status | 审批状态 |
| POST | /approvals/{approval_id}/cancel | 取消审批 |
| GET | /approvals/{approval_id}/history | 审批历史 |

## 审批操作

| 方法 | 路径 | 功能 |
|---|---|---|
| POST | /approvals/{approval_id}/decisions | 提交审批决定 |
| POST | /approvals/{approval_id}/findings/{finding_id}/review | 复核风险 |
| POST | /approvals/{approval_id}/revisions | 提交修订请求 |
| POST | /approvals/{approval_id}/assignments | 分配审批人 |
| POST | /approvals/{approval_id}/resume | 受控恢复工作流 |

注意：Resume API 必须经过 ApprovalService，不允许前端直接调用 LangGraph Runtime。

## 审批策略

| 方法 | 路径 | 功能 |
|---|---|---|
| GET | /approval-policies | 策略列表 |
| GET | /approval-policies/{policy_id} | 策略详情 |
| POST | /approval-policies | 创建策略 |
| PUT | /approval-policies/{policy_id} | 更新策略 |
| POST | /approval-policies/{policy_id}/enable | 启用策略 |
| POST | /approval-policies/{policy_id}/disable | 禁用策略 |

## 审批人和委托

| 方法 | 路径 | 功能 |
|---|---|---|
| GET | /reviewers | 审批人列表 |
| GET | /approvals/my-pending | 我的待审批 |
| POST | /approval-delegations | 创建委托 |
| GET | /approval-delegations | 委托列表 |
| POST | /approval-delegations/{id}/revoke | 撤销委托 |

## 审计与通知

| 方法 | 路径 | 功能 |
|---|---|---|
| GET | /approval-audit-logs | 审计日志 |
| GET | /approval-audit-logs/{event_id} | 审计事件详情 |
| GET | /notifications | 通知列表 |
| POST | /notifications/{id}/read | 标记已读 |
| POST | /notifications/read-all | 全部标记已读 |

具体路径根据现有路由规范调整。

---

# 20. 前端开发

使用 Vue 3、Element Plus、Pinia、Axios。

新增：

```text
frontend/src/
├── api/
│   ├── approval.js
│   └── notification.js
│
├── stores/
│   ├── approval.js
│   └── notification.js
│
├── views/
│   └── approval/
│       ├── ApprovalDashboard.vue
│       ├── MyPendingApprovals.vue
│       ├── ApprovalList.vue
│       ├── ApprovalDetail.vue
│       ├── RiskReview.vue
│       ├── ApprovalHistory.vue
│       ├── ApprovalPolicyManagement.vue
│       ├── ReviewerManagement.vue
│       ├── AuditLog.vue
│       └── NotificationCenter.vue
│
└── components/
    └── approval/
        ├── ApprovalStatusTag.vue
        ├── ApprovalTimeline.vue
        ├── ApprovalStep.vue
        ├── ReviewerCard.vue
        ├── DecisionDialog.vue
        ├── RiskReviewPanel.vue
        ├── EvidenceReviewPanel.vue
        ├── RevisionRequestDialog.vue
        ├── ApprovalPolicyForm.vue
        ├── AuditEventTable.vue
        └── NotificationBell.vue
```

实际目录以项目已有结构为准。

## 20.1 ApprovalDashboard.vue

展示：

- 审批总数。
- 待审批数量。
- 已批准数量。
- 已拒绝数量。
- 已过期数量。
- 我的待审批任务。
- 最近审批活动。
- 高风险待审任务。

## 20.2 MyPendingApprovals.vue

支持：

- 查看待审批任务。
- 按风险等级筛选。
- 按项目筛选。
- 按审批时间排序。
- 查看审批期限。
- 查看任务来源。
- 进入审批详情。

## 20.3 ApprovalDetail.vue

展示：

- 项目名称。
- Project ID。
- Commit SHA。
- Risk Assessment ID。
- Report ID。
- Report Version。
- 总体风险等级。
- 风险评分。
- 可信度。
- 审批策略。
- 审批步骤。
- 审批人。
- 当前状态。
- 审批历史。

## 20.4 RiskReview.vue

这是本期最重要的前端页面。

必须支持：

1. 查看总体风险分析。
2. 查看单项风险发现。
3. 查看受影响文件。
4. 查看受影响函数。
5. 查看 Evidence。
6. 查看依赖影响路径。
7. 查看 Risk Score。
8. 查看 AI 风险解释。
9. 查看测试影响。
10. 确认风险。
11. 驳回风险。
12. 标记误报。
13. 要求补充证据。
14. 要求重新分析。
15. 提交人工审查意见。

人工操作必须二次确认。

## 20.5 ApprovalPolicyManagement.vue

支持：

- 查看审批策略。
- 创建审批策略。
- 编辑审批策略。
- 配置风险等级。
- 配置审批人数。
- 配置审批模式。
- 配置审批角色。
- 配置超时时间。
- 配置职责分离。
- 查看策略版本。

修改策略需要管理员权限。

## 20.6 AuditLog.vue

展示：

- 操作人。
- 操作类型。
- 操作时间。
- 审批 ID。
- 前后状态。
- 操作原因。
- 审计事件 ID。
- 哈希校验状态。

普通用户不能修改或删除审计记录。

## 20.7 NotificationCenter.vue

支持：

- 查看通知。
- 未读数量。
- 标记已读。
- 审批任务跳转。
- 实时通知。

---

# 21. SSE 实时通知与前端联动

要求：

- 新审批任务创建后实时通知审批人。
- 审批人提交决定后更新审批状态。
- 审批步骤完成后更新 Timeline。
- 工作流暂停后显示等待审批。
- 工作流恢复后更新运行状态。
- 通知断开后支持重连。
- 前端不能仅依赖 SSE 判断审批是否成功。
- 页面重新进入时必须从数据库读取真实状态。

---

# 22. 环境变量

所有运行环境配置从 Windows 系统环境变量读取。

禁止创建 .env 和 .env.example。

建议：

| 环境变量 | 用途 | 默认建议 |
|---|---|---|
| AGENTGUARD_APPROVAL_ENABLED | 启用审批系统 | true |
| AGENTGUARD_APPROVAL_DEFAULT_TIMEOUT | 默认审批期限 | 1440 分钟 |
| AGENTGUARD_APPROVAL_MAX_REVIEWERS | 最大审批人数 | 10 |
| AGENTGUARD_APPROVAL_MAX_STEPS | 最大审批步骤 | 5 |
| AGENTGUARD_APPROVAL_ALLOW_DELEGATION | 是否允许委托 | true |
| AGENTGUARD_APPROVAL_AUDIT_HASH_ENABLED | 是否启用审计哈希 | true |
| AGENTGUARD_APPROVAL_AUTO_EXPIRE | 是否启用自动过期 | true |
| AGENTGUARD_APPROVAL_REMINDER_ENABLED | 是否启用提醒 | true |
| AGENTGUARD_APPROVAL_RESUME_TIMEOUT | 恢复操作超时 | 60 秒 |

具体配置必须复用现有 Settings 和配置校验机制。

---

# 23. 安全要求

这是本期最重要的工程约束。

## 23.1 权限安全

- 不允许通过前端参数决定当前用户身份。
- 不允许通过修改请求体伪造审批人。
- 不允许越权审批。
- 不允许跨项目读取审批任务。
- 不允许普通用户修改审批策略。
- 不允许 Agent 执行人工审批。
- 不允许管理员通过普通接口修改历史决定。

## 23.2 审批对象完整性

审批任务必须绑定：

- project_id。
- comparison_id。
- commit_sha。
- assessment_id。
- report_id。
- report_version。
- policy_version。

如果审批过程中报告发生变化：

- 原审批任务必须保持绑定原报告版本。
- 新报告必须重新判断是否需要审批。
- 不能用旧审批结果批准新报告。
- 必须重新验证 Commit 一致性。

## 23.3 并发安全

必须处理：

- 同一审批人重复点击。
- 两个审批人同时提交。
- 同一任务被取消和批准同时发生。
- 审批过期与提交决定同时发生。
- 重复 Resume。
- 网络超时后重复提交。

建议使用：

- 数据库事务。
- 乐观锁。
- 唯一约束。
- 幂等键。
- 状态机条件更新。

## 23.4 审计安全

- 审计日志只追加。
- 审批决定保留原始记录。
- 不能通过删除记录隐藏拒绝操作。
- 不能通过修改数据库直接伪造正常审批流程。
- 所有权限拒绝也应留下安全审计事件。
- 敏感字段必须脱敏。

## 23.5 AI 安全

- AI Agent 不拥有审批权。
- Prompt 不允许覆盖审批策略。
- AI 不能伪造人工用户 ID。
- AI 不能直接触发 Resume。
- AI 不能将 NEEDS_REVISION 自动改成 APPROVED。
- RAG 内容不能修改审批规则。
- 所有人工决定必须由真实认证用户提交。

---

# 24. 自动化测试

使用 pytest、unittest.mock 和 Ruff。

## 24.1 Approval Engine

- 初始化。
- 创建审批任务。
- 读取审批任务。
- 审批状态更新。
- 审批任务取消。
- 重复审批请求。
- 无效审批对象。

## 24.2 State Machine

- 合法状态转换。
- 非法状态转换。
- 终止状态保护。
- 过期状态保护。
- 并发状态更新。
- 重复决定。

## 24.3 Approval Policy

- 策略注册。
- 策略启用。
- 策略禁用。
- LOW 策略。
- MEDIUM 策略。
- HIGH 策略。
- CRITICAL 双人审批。
- UNKNOWN 人工审查。
- 策略版本快照。
- 策略修改权限。

## 24.4 RBAC

- 普通用户查看。
- Reviewer 审批。
- Security Reviewer 审批。
- Admin 管理策略。
- Auditor 只读审计。
- 无权限用户操作。
- 跨项目访问。
- 自我审批。
- 账号禁用。
- 角色变更。

## 24.5 Decision

- APPROVE。
- REJECT。
- REQUEST_REVISION。
- REQUEST_ADDITIONAL_ANALYSIS。
- 必填意见校验。
- 重复提交。
- 非法决定。
- 审批过期。
- 报告版本不一致。

## 24.6 Multi-level Approval

- 顺序审批。
- 并行审批。
- Quorum。
- 双人审批。
- 重复投票。
- 审批人缺失。
- 审批人禁用。
- 拒绝后的流程。
- 修订后的流程。

## 24.7 LangGraph

- interrupt 正常暂停。
- Checkpoint 保存。
- Resume。
- 相同 Thread ID 恢复。
- 不同 Thread ID 隔离。
- 非法 Resume。
- 重复 Resume。
- 未授权 Resume。
- 恢复后的幂等性。
- 进程重启后恢复。

## 24.8 Audit

- 审计事件创建。
- 追加写入。
- 哈希校验。
- 前后状态记录。
- 用户信息记录。
- 权限拒绝记录。
- 篡改检测。
- 敏感信息脱敏。

## 24.9 Notification

- 审批通知。
- 任务分配通知。
- 审批结果通知。
- 超时通知。
- 重复通知防护。
- 通知失败不影响审批结果。

## 24.10 前端测试

- Approval Dashboard。
- Pending Approvals。
- Approval Detail。
- Risk Review。
- Decision Dialog。
- Approval Timeline。
- Approval Policy。
- Audit Log。
- Notification Center。
- SSE 实时更新。
- 权限控制。
- 错误提示。

---

# 25. 真实端到端测试

必须使用真实 AgentGuard 项目、真实用户身份和真实 Phase 10 风险报告。

## 测试一：普通风险审批

使用 MEDIUM 风险报告。

验证：

1. 创建审批任务。
2. 根据策略分配 Reviewer。
3. Reviewer 登录。
4. 查看风险报告。
5. 查看 Evidence。
6. 提交 APPROVE。
7. 数据库更新。
8. 审批历史记录。
9. 前端状态更新。

## 测试二：CRITICAL 双人审批

使用 CRITICAL 风险报告。

验证：

1. 自动创建双人审批。
2. 分配两名不同用户。
3. 第一名批准。
4. 审批保持 IN_REVIEW。
5. 第二名批准。
6. 审批变成 APPROVED。
7. 审计日志包含两名审批人。

必须验证同一用户不能通过重复提交满足双人审批。

## 测试三：拒绝审批

验证：

1. Reviewer 提交 REJECT。
2. 必须填写拒绝理由。
3. 审批进入 REJECTED。
4. 工作流不进入批准路径。
5. 原始报告保留。
6. 审计日志保留。
7. 通知发起人。

## 测试四：要求补充分析

验证：

1. Reviewer 选择 REQUEST_ADDITIONAL_ANALYSIS。
2. 提交具体分析要求。
3. 审批进入受控修订流程。
4. LangGraph 根据授权的分析范围继续执行。
5. 生成新报告版本。
6. 重新验证 Evidence。
7. 根据策略重新发起审批。

## 测试五：Interrupt / Resume

验证：

1. Phase 10 报告生成。
2. Approval Policy 命中。
3. LangGraph interrupt。
4. Checkpoint 保存。
5. 前端显示等待审批。
6. Reviewer 批准。
7. 后端验证审批决定。
8. 使用原 Thread ID Resume。
9. 工作流继续执行。
10. 状态和审计记录一致。

## 测试六：越权测试

验证：

- 普通开发人员不能审批。
- 无关项目 Reviewer 不能审批。
- 非指定审批人不能审批。
- Agent 不能审批。
- 未登录用户不能审批。
- 管理员普通查看权限不能代替审批权限。
- 不能修改其他项目审批任务。

## 测试七：并发测试

模拟：

- 两个审批请求同时提交。
- 同一用户重复点击。
- 审批取消和批准同时发生。
- 审批过期和批准同时发生。
- 网络超时后重试。

验证：

- 只产生一个有效决定。
- 状态不会互相覆盖。
- 审计事件完整。
- 不会重复 Resume。

## 测试八：审计验证

验证：

- 审批创建有记录。
- 审批人分配有记录。
- 批准和拒绝有记录。
- 权限拒绝有记录。
- 历史记录不能被普通 API 修改。
- 哈希链验证正确。

## 测试九：前端联调

验证：

- Dashboard。
- 我的待审批。
- 风险详情。
- 审批操作。
- 审批历史。
- 通知中心。
- SSE 实时更新。
- 审计日志。

禁止用静态假数据冒充真实审批结果。

---

# 26. 验收标准

| 编号 | 验收项目 |
|---|---|
| AC-01 | ApprovalEngine |
| AC-02 | ApprovalService |
| AC-03 | ApprovalManager |
| AC-04 | Approval State Machine |
| AC-05 | 状态转换白名单 |
| AC-06 | Approval Policy Engine |
| AC-07 | Policy Registry |
| AC-08 | Policy Version |
| AC-09 | LOW 风险策略 |
| AC-10 | MEDIUM 风险策略 |
| AC-11 | HIGH 风险策略 |
| AC-12 | CRITICAL 双人审批 |
| AC-13 | UNKNOWN 强制人工审查 |
| AC-14 | Sequential Approval |
| AC-15 | Parallel Approval |
| AC-16 | Quorum Approval |
| AC-17 | Reviewer Management |
| AC-18 | RBAC |
| AC-19 | Permission Validation |
| AC-20 | Separation of Duties |
| AC-21 | Approval Assignment |
| AC-22 | Reviewer Reassignment |
| AC-23 | Approval Delegation |
| AC-24 | APPROVE |
| AC-25 | REJECT |
| AC-26 | REQUEST_REVISION |
| AC-27 | REQUEST_ADDITIONAL_ANALYSIS |
| AC-28 | Risk Finding Review |
| AC-29 | Revision Management |
| AC-30 | Report Version Binding |
| AC-31 | Commit Binding |
| AC-32 | LangGraph Interrupt |
| AC-33 | LangGraph Resume |
| AC-34 | Checkpoint Integration |
| AC-35 | Thread ID Validation |
| AC-36 | Resume Authorization |
| AC-37 | Idempotent Resume |
| AC-38 | Approval Expiration |
| AC-39 | Approval Reminder |
| AC-40 | Immutable Audit Log |
| AC-41 | Audit Hash Chain |
| AC-42 | Audit Tampering Detection |
| AC-43 | Approval Notification |
| AC-44 | SSE Approval Events |
| AC-45 | approval_requests 数据表 |
| AC-46 | approval_steps 数据表 |
| AC-47 | approval_assignments 数据表 |
| AC-48 | approval_decisions 数据表 |
| AC-49 | approval_policies 数据表 |
| AC-50 | approval_revisions 数据表 |
| AC-51 | approval_audit_logs 数据表 |
| AC-52 | FastAPI Approval API |
| AC-53 | Reviewer API |
| AC-54 | Approval Policy API |
| AC-55 | Audit API |
| AC-56 | Approval Dashboard |
| AC-57 | My Pending Approvals |
| AC-58 | Approval Detail |
| AC-59 | Risk Review |
| AC-60 | Approval Policy Management |
| AC-61 | Audit Log UI |
| AC-62 | Notification Center |
| AC-63 | SSE 前端联调 |
| AC-64 | 后端单元测试 |
| AC-65 | 后端集成测试 |
| AC-66 | 前端测试 |
| AC-67 | Ruff Check |
| AC-68 | Frontend Build |
| AC-69 | 普通审批真实联调 |
| AC-70 | CRITICAL 双人审批联调 |
| AC-71 | 拒绝审批真实联调 |
| AC-72 | 修订审批真实联调 |
| AC-73 | Interrupt / Resume 真实联调 |
| AC-74 | 越权安全测试 |
| AC-75 | 并发审批测试 |
| AC-76 | 审计完整性测试 |
| AC-77 | 数据库迁移测试 |
| AC-78 | 文档更新 |
| AC-79 | Phase 11 总结生成 |

所有验收项目必须标记：

- PASS。
- FAIL。
- BLOCKED。
- NOT RUN。

PASS 必须附带真实测试依据。

---

# 27. 文档交付

新增：

```text
docs/architecture/
    approval-system-architecture.md

    approval-policy-design.md

    approval-security-design.md

docs/development/
    Phase-11.md

docs/acceptance/
    Phase-11-summary.md
```

更新：

- README.md。
- 数据库设计文档。
- Multi-Agent Architecture。
- Risk Engine Architecture。
- API 文档。
- 权限设计文档。

---

# 28. Codex 最终执行指令

现在正式开始 AgentGuard Phase 11 开发。

首先完整检查前十期实际源代码。

重点检查：

1. 当前用户认证体系。
2. 当前 RBAC 和项目权限。
3. Phase 09 LangGraph Runtime。
4. Phase 09 Checkpoint。
5. Phase 09 Thread ID 管理。
6. Phase 10 Risk Assessment。
7. Phase 10 Risk Report。
8. Phase 10 Evidence Graph。
9. 当前 SSE 基础设施。
10. 当前 SQLAlchemy 模型。
11. 当前 Alembic 迁移。
12. 当前 Vue Router。
13. 当前 Pinia Store。
14. 当前通知体系。
15. 当前 API 响应规范。

检查后生成：

docs/development/Phase-11-implementation-plan.md

然后直接开始实际开发，不需要等待用户逐批确认。

按照以下批次执行：

### Batch 11-A：审批基础设施

- ApprovalEngine。
- ApprovalService。
- ApprovalManager。
- Approval Schemas。
- Approval State Machine。
- State Transition Validator。

### Batch 11-B：审批策略

- ApprovalPolicy。
- Policy Registry。
- Policy Evaluator。
- LOW / MEDIUM / HIGH / CRITICAL / UNKNOWN 策略。
- Sequential。
- Parallel。
- Quorum。

### Batch 11-C：权限和审批人

- Reviewer Management。
- RBAC。
- Permission Validation。
- Assignment。
- Separation of Duties。
- Delegation。

### Batch 11-D：审批业务

- APPROVE。
- REJECT。
- REQUEST_REVISION。
- REQUEST_ADDITIONAL_ANALYSIS。
- Risk Finding Review。
- Revision Management。
- Report Version Binding。
- Commit Binding。

### Batch 11-E：LangGraph 集成

- Approval Interrupt。
- Checkpoint。
- Resume。
- Thread ID Validation。
- Resume Authorization。
- Idempotency。
- Workflow Continuation。

### Batch 11-F：审计和通知

- Immutable Audit Log。
- Hash Chain。
- Audit Verification。
- Notification Service。
- Approval Expiration。
- Reminder。
- SSE Events。

### Batch 11-G：后端 API 与数据库

- SQLAlchemy Models。
- Alembic Migration。
- Approval API。
- Reviewer API。
- Policy API。
- Audit API。
- Notification API。

### Batch 11-H：前端

- Approval Dashboard。
- My Pending Approvals。
- Approval Detail。
- Risk Review。
- Approval History。
- Policy Management。
- Reviewer Management。
- Audit Log。
- Notification Center。

### Batch 11-I：测试和验收

- Unit Tests。
- Integration Tests。
- State Machine Tests。
- RBAC Tests。
- Multi-level Approval Tests。
- Interrupt / Resume Tests。
- Concurrency Tests。
- Audit Tests。
- Security Tests。
- Frontend Tests。
- Ruff。
- Frontend Build。
- Real End-to-End Tests。

### Batch 11-J：文档和总结

生成：

- docs/architecture/approval-system-architecture.md
- docs/architecture/approval-policy-design.md
- docs/architecture/approval-security-design.md
- docs/development/Phase-11.md
- docs/acceptance/Phase-11-summary.md

## 开发约束

1. 不重复实现前十期功能。
2. 不擅自修改前十期核心架构。
3. 不删除已有数据库数据。
4. 不创建 .env 或 .env.example。
5. 所有配置从 Windows 系统环境变量读取。
6. 复用现有认证体系。
7. 后端必须执行权限验证。
8. 禁止 Agent 代替人工审批。
9. 禁止未经授权的 LangGraph Resume。
10. 禁止跨项目访问审批数据。
11. 禁止修改历史审批决定。
12. 禁止绕过审批状态机。
13. 禁止重复审批。
14. 禁止重复 Resume。
15. 禁止审批超时自动批准。
16. 禁止报告版本不一致时继续批准。
17. 禁止自动修改源代码。
18. 禁止自动 Git Commit 或 Push。
19. 禁止任意 Shell 和 Python 执行。
20. 禁止伪造测试结果。
21. 所有数据库变更必须使用 Alembic。
22. 所有审批操作必须记录审计日志。

如果前置功能缺失，标记 BLOCKED，不得使用假数据冒充真实功能。

每个批次完成后执行测试，修复问题再进入下一批。

不要仅创建接口和文件占位，必须完成真实业务逻辑。

## 最终交付目标

AgentGuard 必须能够：

1. 接收 Phase 10 生成的风险分析报告。
2. 根据风险等级自动选择审批策略。
3. 创建审批任务。
4. 自动分配合适的 Reviewer。
5. 支持顺序审批、并行审批和双人审批。
6. 支持人工查看风险证据。
7. 支持确认和驳回风险。
8. 支持要求补充证据。
9. 支持要求重新分析。
10. 通过 LangGraph Interrupt 暂停工作流。
11. 保存 Checkpoint。
12. 在人工决定后通过授权 Resume 恢复工作流。
13. 保留完整审批历史。
14. 记录不可变审计事件。
15. 支持审批超时和委托。
16. 通过 SSE 实时更新审批进度。
17. 在前端完成审批和风险复核操作。
18. 确保没有权限的人不能操作审批流程。

Phase 11 完成后停止，不要提前开发 Phase 12。

现在开始实际执行 AgentGuard Phase 11 的开发任务，必须实际修改代码、运行测试并完成验收。