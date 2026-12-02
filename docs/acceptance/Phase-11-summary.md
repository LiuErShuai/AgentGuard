# AgentGuard Phase 11 验收总结

验收日期为 2026-12-01。本期对接 Phase 09 持久化工作流和 Phase 10 风险报告，交付人工复核、审批决策、版本化策略、项目角色、委托、到期、审计和通知。保留各阶段现有数据。

## 交付内容

- `backend/app/approvals/` 提供身份目录、策略、状态机、审批引擎、审计及 LangGraph 恢复协调。请求绑定项目、比较、目标提交、原工作流、评估、报告版本与哈希。
- `backend/app/models/approval.py`、`backend/app/api/approvals.py`、`0009_approval_governance` 提供九张业务表和审批 API。决定与审计禁止原地修改。两条投票唯一约束与 SQLite 串行写事务保护并发。
- `frontend/src/views/approvals/ApprovalDashboard.vue` 和相关路由、接口及 Pinia 提供审批记录、我的待办、风险复核、审批策略、审计及通知。
- 复用已有 FastAPI、SQLAlchemy、LangGraph、Vue 及本地 SQLite 依赖。验收使用随机临时审批凭据。当前项目运行所需人工身份需由操作者通过 Windows 环境变量配置。 [审批权限与 API](../architecture/approval-security-design.md)

## 实际验证

| 方法 | 结果 |
| --- | --- |
| `python -m alembic upgrade head`、`current`、`check` | 默认库到达 `0009_approval_governance`，模型与数据库一致 |
| 临时库升级、回到 `0008_risk_engine`、再升级 | 原项目、风险、工作流和报告数据保留，外键和四个不可变触发器通过 |
| `python -m pytest -q` | 141 项通过 |
| `python -m ruff check .` 与 `python -m ruff format --check .` | lint 和格式检查通过 |
| `npm.cmd test`、`npm.cmd run build` | Vitest 54 项通过，生产构建通过 |
| Uvicorn、Vite 和 Edge 的实际联合运行 | 普通审批、风险复核、待办、跨浏览器 SSE、站内通知、审计及策略界面 |
| 实际 Phase 10 评估与报告 | HIGH 普通审批、CRITICAL 双人批准、拒绝、修订与同线程恢复 |
| 并发取消与最终批准 | 一个请求提交，另一个返回 409，审计链保持有效 |
| 凭据扫描、任务书哈希、无 dotenv | 日志、联调业务库与检查点库无原始凭据，临时原始凭据已清除 |

## 架构决策和限制

审批阶段复用 Phase 09 的 SQLite Checkpointer，使用独立的 `approval:<id>` 线程，并绑定原分析运行 ID。Phase 10 输入已是终态，因此恢复的对象是审批阶段。CRITICAL 样本来自实际依赖分析和 Phase 10 引擎，验收进程使用明确的测试权重；日常默认权重并未改动。策略、通知和审计在本地作用域执行。项目角色由环境配置，未接入组织账户、邮件或外部审计锚点。人工批准仅写入授权结果。 [审批架构](../architecture/approval-system-architecture.md) · [审批策略](../architecture/approval-policy-design.md)

## 逐项验收

| 编号 | 验收项目 | 结果 | 实际依据 |
| --- | --- | --- | --- |
| AC-01 | ApprovalEngine | PASS | 真实创建并处理 Phase 10 报告。 |
| AC-02 | ApprovalService | PASS | 服务层验证身份、有效期、报告和分配。 |
| AC-03 | ApprovalManager | PASS | 协调器处理审批状态、到期、通知和检查点。 |
| AC-04 | Approval State Machine | PASS | 真实流程覆盖待审、审查中、批准、拒绝和需修订。 |
| AC-05 | 状态转换白名单 | PASS | 终态和错误步骤请求被拒绝。 |
| AC-06 | Approval Policy Engine | PASS | 真实报告按风险等级和项目选择策略。 |
| AC-07 | Policy Registry | PASS | 真实 API 与 Edge 创建项目策略。 |
| AC-08 | Policy Version | PASS | 策略发布后旧任务继续绑定旧版本。 |
| AC-09 | LOW 风险策略 | PASS | 单测验证风险结果允许自动确认，后续授权需要人工。 |
| AC-10 | MEDIUM 风险策略 | PASS | 单测验证默认一人审查。 |
| AC-11 | HIGH 风险策略 | PASS | 真实 HIGH 报告使用高级或安全审查角色。 |
| AC-12 | CRITICAL 双人审批 | PASS | 真实 CRITICAL 报告需两名独立批准者。 |
| AC-13 | UNKNOWN 强制人工审查 | PASS | 单测验证 UNKNOWN 强制人工。 |
| AC-14 | Sequential Approval | PASS | 后端集成测试验证先后步骤及非活动步骤拒绝。 |
| AC-15 | Parallel Approval | PASS | 真实 CRITICAL 测试同一时段开放两位审批人。 |
| AC-16 | Quorum Approval | PASS | 后端集成测试通过替代席位和非否决型法定人数。 |
| AC-17 | Reviewer Management | PASS | 真实界面查看配置身份及角色。 |
| AC-18 | RBAC | PASS | 后端根据 Bearer 和项目角色授权。 |
| AC-19 | Permission Validation | PASS | 越权、无认证、错误项目和过期请求被拒绝。 |
| AC-20 | Separation of Duties | PASS | 真实管理身份无席位时拒绝批准；接口拒绝重复席位。 |
| AC-21 | Approval Assignment | PASS | 一般流程和 CRITICAL 流程使用有效人工席位。 |
| AC-22 | Reviewer Reassignment | PASS | 后端集成验证重新分配及保留原因。 |
| AC-23 | Approval Delegation | PASS | 集成测试验证同等角色代理和席位重叠拒绝。 |
| AC-24 | APPROVE | PASS | 真实 Edge 提交人工批准。 |
| AC-25 | REJECT | PASS | 真实 API 提交并查询拒绝。 |
| AC-26 | REQUEST_REVISION | PASS | 真实提交文字修订，生成新版报告。 |
| AC-27 | REQUEST_ADDITIONAL_ANALYSIS | PASS | 集成验证要求补充分析并要求新评估。 |
| AC-28 | Risk Finding Review | PASS | Edge 选择条目，写入人工意见和历史。 |
| AC-29 | Revision Management | PASS | 真实生成新版报告、继承 SHA 并关联原审批。 |
| AC-30 | Report Version Binding | PASS | 拒绝使用旧报告版本继续投票。 |
| AC-31 | Commit Binding | PASS | 同项目、比较和目标 SHA 持久化校验。 |
| AC-32 | LangGraph Interrupt | PASS | 真实 LangGraph 审批线程进入 PAUSED。 |
| AC-33 | LangGraph Resume | PASS | 重启后实际提交后台验证的恢复命令。 |
| AC-34 | Checkpoint Integration | PASS | 复用 AsyncSqliteSaver，真实重启后读出检查点。 |
| AC-35 | Thread ID Validation | PASS | 恢复节点核对原分析 ID 和审批线程绑定。 |
| AC-36 | Resume Authorization | PASS | 真实旧分析恢复路径和提前恢复均拒绝。 |
| AC-37 | Idempotent Resume | PASS | 两次恢复请求仅保留一条恢复事件。 |
| AC-38 | Approval Expiration | PASS | 后端集成模拟到期并拒绝之后的决定。 |
| AC-39 | Approval Reminder | PASS | 集成触发一小时内提醒并验证站内记录。 |
| AC-40 | Immutable Audit Log | PASS | SQLite 触发器拒绝更新审计和删除决定。 |
| AC-41 | Audit Hash Chain | PASS | 真实两项目校验各自哈希链。 |
| AC-42 | Audit Tampering Detection | PASS | 集成测试更改内存事件副本后检测不匹配。 |
| AC-43 | Approval Notification | PASS | 真实 Edge 显示批准通知，集成测试标记已读。 |
| AC-44 | SSE Approval Events | PASS | 真实事件回放以及 Edge 实时状态通过。 |
| AC-45 | approval_requests 数据表 | PASS | Alembic 创建 approval_requests，真实请求持久化。 |
| AC-46 | approval_steps 数据表 | PASS | 顺序和并行步骤均已读写。 |
| AC-47 | approval_assignments 数据表 | PASS | 人工分配和重新分配完成。 |
| AC-48 | approval_decisions 数据表 | PASS | 投票和风险复核写入并受不可变触发器保护。 |
| AC-49 | approval_policies 数据表 | PASS | 项目策略保存历史版本。 |
| AC-50 | approval_revisions 数据表 | PASS | 真实修订记录保存后继任务 ID。 |
| AC-51 | approval_audit_logs 数据表 | PASS | 实际验证审计记录、事件链和数据库触发器。 |
| AC-52 | FastAPI Approval API | PASS | 真实工作台调用审批路由。 |
| AC-53 | Reviewer API | PASS | 真实授权项目的人员目录可查询。 |
| AC-54 | Approval Policy API | PASS | 真实创建配置；测试验证开发人员无修改权限。 |
| AC-55 | Audit API | PASS | 授权审计员核对真实项目审计链。 |
| AC-56 | Approval Dashboard | PASS | Edge 展示审批统计、待办和筛选。 |
| AC-57 | My Pending Approvals | PASS | 真实 Edge 以分配身份查看待办。 |
| AC-58 | Approval Detail | PASS | Edge 查询报告、期限、策略与 Checkpoint 状态。 |
| AC-59 | Risk Review | PASS | Edge 保存风险证据意见并回读。 |
| AC-60 | Approval Policy Management | PASS | 项目负责人在 Edge 发布策略。 |
| AC-61 | Audit Log UI | PASS | Edge 读取审计并显示完整性结果。 |
| AC-62 | Notification Center | PASS | Edge 查看站内通知及只读状态。 |
| AC-63 | SSE 前端联调 | PASS | 真实 Edge 接收审批和通知 SSE。 |
| AC-64 | 后端单元测试 | PASS | 后端策略、类型、转换及哈希检测测试。 |
| AC-65 | 后端集成测试 | PASS | 后端审批、风险报告、并发及权限集成测试。 |
| AC-66 | 前端测试 | PASS | Vitest 54 项通过。 |
| AC-67 | Ruff Check | PASS | Ruff lint 与格式检查通过。 |
| AC-68 | Frontend Build | PASS | Vite 生产构建通过。 |
| AC-69 | 普通审批真实联调 | PASS | 真实报告在 Edge 创建、复核和批准。 |
| AC-70 | CRITICAL 双人审批联调 | PASS | 从实际评分引擎得到 CRITICAL 并通过双人审批。 |
| AC-71 | 拒绝审批真实联调 | PASS | 真实拒绝后恢复被阻止。 |
| AC-72 | 修订审批真实联调 | PASS | 真实修订报告重新发起和关联旧记录。 |
| AC-73 | Interrupt / Resume 真实联调 | PASS | 真实已暂停审批跨重启，恢复只记录一次。 |
| AC-74 | 越权安全测试 | PASS | 真实拒绝未分配管理身份和提前恢复。 |
| AC-75 | 并发审批测试 | PASS | 后端验证并发投票和重复提交。真实 API 验证并发批准与取消只有一项生效。 |
| AC-76 | 审计完整性测试 | PASS | 两个真实项目的审计链校验，集成防篡改测试。 |
| AC-77 | 数据库迁移测试 | PASS | 生产默认库增量迁移至 0009，独立库升级回滚验证。 |
| AC-78 | 文档更新 | PASS | 任务书与架构、权限、策略、数据库文档已更新。 |
| AC-79 | Phase 11 总结生成 | PASS | 本文件逐项登记验收、限制与实际命令。 |

开发停在 Phase 11。未提交或推送 Git，也未修改系统级环境变量。
