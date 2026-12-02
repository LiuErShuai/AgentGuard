# Phase 10 风险 API

默认前缀为 `/api/v1`，Swagger 标签为 Risk assessments。评估与报告端点使用 Phase 09 的 `X-AgentGuard-Workflow-Owner`，资源归属通过工作流验证。

| 方法 | 路径 | 用途 |
| --- | --- | --- |
| POST | `/risk-assessments` | 以 `workflow_run_id` 创建或复用评估。可同时指定 `project_id`、`comparison_id`、`commit_sha` 进行范围确认 |
| GET | `/risk-assessments` | 分页及按项目过滤 |
| GET | `/risk-assessments/{id}` | 预存分数、来源与快照详情 |
| GET | 评估下的 `/findings`、`/findings/{finding_id}`、`/statistics`、`/score` | 风险条目、统计和评分细节 |
| GET | 评估下的 `/evidence`、`/recommendations`、`/rules`、`/history` | 可追溯证据、验证建议、规则记录及指定历史基线 |
| POST | 评估下的 `/reports` | 创建对应模板版本的报告 |
| GET | `/risk-reports`、`/risk-reports/{report_id}` | 分页或单项报告元数据 |
| GET | 报告下的 `/preview`、`/download` | 格式为 `json`、`markdown` 或 `html` |
| GET | `/risk-rules`、`/risk-rules/{rule_id}` | 获取内置只读规则目录 |

风险 API 与现有项目权限模型一致，浏览器通过 `/agents` 创建的工作流可在 `/risks` 使用。AI 复核通过请求选项 `allow_ai_explanation` 单独授权。报告下载只读取已授权报告 ID 对应的数据库载荷。
