# 统一任务管理

任务中心在 Windows 上使用 AgentGuard 现有 SQLite 数据库。任务元数据、尝试、依赖、事件及日志增量迁移为 `0011_tasks`。任务记录指向原业务结果，独立测试计划保存在 `comparison_test_plans`。已有业务 API 保持原契约。

`POST /api/v1/tasks` 使用 Phase 11 Bearer 身份、项目角色和工作流所有者请求头。后端只接受已注册任务及相应 Pydantic 参数。任务表只保存浏览器所有者摘要。查看、修改、SSE 和依赖关系都验证任务范围。项目管理员可管理本项目任务，工作流与风险报告仍各自校验业务所有权。

支持 Git、AST、依赖、知识索引与重建、Agent 工作流、风险评估、修复计划、补丁生成与校验、静态复评、测试计划及风险报告。模型调用、审批和已发起的 Worktree 操作可以绑定到任务进行跟踪。工作流恢复、审批决定和补丁应用仍使用原专用入口。

独立测试计划可关联 Git 比较和可访问的同一比较风险评估。现有 Python 测试文件为静态识别，建议依据风险和变更范围生成。每项记录优先级、目标、依据、影响文件、前置条件及预期结果。个人本地流程记录 `NOT_RUN` 和空实际结果。

Phase 14 的报告生成与三种格式导出沿用 `REPORT_GENERATION`，复用队列、任务进度、取消和 SSE。产物通过报告目录下载。 [报告 API](report-api.md)

[调度与并发](task-scheduler-design.md) · [重启恢复](task-recovery-design.md) · [事件协议](unified-sse-design.md)
