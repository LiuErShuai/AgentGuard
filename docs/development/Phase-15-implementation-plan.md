# Phase 15 实施计划

基线为 Phase 14 的 `0012_reports` 与 Windows 本地单进程运行。后端按 `api → services / domain → repositories / models` 组织。前端由 Vue Router、Pinia、Axios 和 ECharts 连接工作台、项目、Git、AST、依赖、知识库、模型、工作流、风险、审批、修复、任务与报告。模块清单以 `backend/app/api/`、`frontend/src/router/navigation.js` 和 `frontend/src/stores/` 为准。

接口清单由实际 OpenAPI 生成。数据库表以 Alembic 历史及 `backend/app/models/` 为准。组别为项目、Commit/Comparison/Diff、AST、依赖、知识库、模型记录、Agent 与证据、风险、审批、修复、异步任务和报告。关键入口是 `agents/graph.py` 的 StateGraph、`llm/tools.py` 的只读工具目录、`tasks/handlers.py` 的任务注册及 `api/tasks.py` 和 `api/workflows.py` 的事件流。工作流事件用于真实节点和 Agent 的启动、结束、暂停和恢复。任务通过持久化游标与状态恢复。

前十四期的覆盖以现有验收记录与 [覆盖矩阵](../acceptance/requirement-coverage-matrix.md) 为起点。Phase 12 的隔离 Worktree 用于静态验证，当前没有可执行不可信代码的沙箱。独立测试计划和报告展示 `NOT_RUN`。Phase 14 的目录、源快照、三种导出、摘要与权限校验已接入任务服务。已知前置缺口包括独立原始说明书及动态执行记录。

依次检查模块边界、实际 API 与输入范围，先处理可复现的缺陷。复核工具权限、授权与静态执行边界。对隔离 SQLite 验证迁移、备份、恢复、SSE 与故障状态。测量真实服务及查询负载，检查前端构建和页面资源释放。最后记录真实回归结果、局限和 AC-01 至 AC-105。

实际清点为 51 张 SQLite 表、200 个 OpenAPI 路径、220 个操作、13 个 LangGraph 节点、20 个工具和 17 种任务。另核对 127 个 Python 模块与 90 个 Vue/JS 模块的静态引用。生成的入口、表及运行时目录见 [系统集成检查](../architecture/system-integration-review.md)。
