# Phase 11 审批身份与审计

## 本地审批身份

项目已有工作流浏览器凭据，审批新增后端配置的最小项目角色目录。用 Windows 环境变量 `AGENTGUARD_APPROVAL_PRINCIPALS` 提供 JSON 数组。每项含 `user_id`、`token_hash`、`active` 和 `projects`。哈希是独立的高熵审批凭据的 SHA-256 十六进制值。项目映射的键为项目 ID、值为角色数组。运行时不提供默认账户。令牌仅由操作者输入，浏览器会话退出时移除。实际部署应使用 HTTPS 或回环服务。

```json
[
  {"user_id":"reviewer1","token_hash":"<64 位小写 SHA-256 十六进制值>","active":true,
   "projects":{"1":["SECURITY_REVIEWER"]}}
]
```

后端根据 Authorization Bearer 解析角色和项目。请求体不携带有效操作者身份。创建和修订报告同时校验 Phase 09 浏览器资源访问权。审核者须属于有效的当前分配或委托席位。管理员可管理策略、分配及审计，投票仍需角色和席位。AI、工具与 RAG 没有审批凭据或审批 API。

## 事务和审计

SQLite BEGIN IMMEDIATE 串行化写入，判断状态、期限、版本、持有同一席位的人和重复决定后统一提交。两条唯一约束防止投票人和席位重复。相同决定重试返回最新状态。审批审计与决定表有 UPDATE 和 DELETE 拒绝触发器。

审计按项目串联 SHA-256 哈希，覆盖事件内容、操作者、时间及前后状态。路由保护内已认证的拒绝记录为安全事件。校验 API 可检测链内修改及断链。尾部截断的检测需要独立锚点。数据库管理员仍控制本地文件和触发器，生产审计应将哈希锚点与备份保存在独立位置。应用日志不记录原始 Bearer 或报告源码。

## API

默认前缀为 `/api/v1`。OpenAPI 的 Approvals 标签列出请求字段和类型。

| 路径 | 支持的操作 |
| --- | --- |
| `/approval-session` | 当前身份及项目角色 |
| `/approvals`、`/approvals/my-pending` | 创建、分页查询、待办 |
| `/approvals/{id}` 下的 `/status`、`/history`、`/stream` | 查询状态、历史和 SSE |
| 审批下的 `/decisions`、`/revisions`、`/revision-report` | 决定、修订、新报告 |
| 审批下的 `/findings/{finding_id}/review`、`/assignments`、`/cancel`、`/resume` | 风险复核、分配、取消、受控恢复 |
| `/approval-policies`、`/reviewers`、`/approval-delegations` | 策略与审批人、临时委托 |
| `/approval-audit-logs`、`/approval-audit-logs/verify`、`/notifications`、`/notifications/stream` | 审计、哈希校验、已读管理、通知 SSE |
