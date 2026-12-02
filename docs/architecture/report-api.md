# Phase 14 API

以下路径使用 `/api/v1` 前缀，并要求本地审批身份。涉及工作流和报告的访问同时沿用工作流所有者标识。

| 方法 | 路径 | 用途 |
| --- | --- | --- |
| GET | /reports/types | 报告类型与来源类型 |
| GET | /reports/sources | 项目内可见的历史比较、分析、风险、计划、审批和修复来源 |
| GET | /reports | 分页查询，可按项目、比较、类型、标题或来源查找 |
| POST | /reports/generate | 提交生成任务，返回 202 和任务 ID |
| GET | /reports/{id} | 目录元数据 |
| GET | /reports/{id}/content | 校验摘要并读取已保存内容 |
| GET | /reports/{id}/versions | 读取同来源的历史版本 |
| POST | /reports/{id}/export | 提交导出任务，格式为 json、markdown 或 html |
| GET | /reports/{id}/artifacts | 已保存导出信息 |
| GET | /reports/{id}/download | 按固定格式下载校验通过的附件 |
| GET | /dashboard/overview | 可见项目的全局统计 |
| GET | /projects/{id}/dashboard | 单项目统计 |
| GET | /dashboard/activities | 分页读取授权范围的最近活动 |
| GET | /statistics/{metric} | 分类统计，可按项目和天数约束 |

生成和导出复用 `REPORT_GENERATION` 队列，客户端通过 `/tasks/{id}` 与既有任务 SSE 订阅跟踪。报告找不到或超出所有者范围返回 404，越权项目概览返回 403，损坏的下载产物返回 409，格式或来源范围无效返回 422。后台任务失败时保留业务错误码供任务详情查询。

[统一报告设计](unified-reporting-design.md) · [统计](statistics-design.md) · [SSE](unified-sse-design.md)

Phase 15 的列表和版本查询只读取目录字段。正文与下载会核对原始快照摘要。可通过 `/api/v1/health/dependencies` 检查报告存储目录状态。
