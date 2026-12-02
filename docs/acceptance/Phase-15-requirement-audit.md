# Phase 15 需求追溯

当前工作区未找到独立的原始软件说明书。先沿 [Phase 14 十四项矩阵](requirement-coverage-matrix.md) 和 Phase 15 第 24 节完成工程追溯。

| 已提供需求 | 代码与实测 | 状态 |
| --- | --- | --- |
| 项目、Git、Diff、AST、依赖 | `api/projects.py`、`api/git_history.py`、`api/structures.py`、`api/dependencies.py`，真实 HTTP 流程和 pytest | PASS |
| 知识库、文档、向量 | `services/knowledge_indexer.py`，历史文档索引回归和 Chroma 冷副本。独立外部文档上传仍缺失 | 部分覆盖 |
| Agent、DeepSeek、证据、风险 | `agents/graph.py` 与 `risk_engine/` 的回归测试和历史证据保存。本轮未重新发真实模型调用 | 部分验证 |
| 人工审批、智能修复 | `approvals/` 与 `remediation/` 的权限、审计、批准补丁及静态验证回归 | PASS |
| 独立测试计划、独立报告 | `tasks/handlers.py` 与 `reports/adapters.py`，真实 HTTP 生成计划及 NOT_RUN 报告 | PASS |
| 隔离测试和动态结果 | 当前本地配置缺少可信执行环境 | BLOCKED |
| 任务、SSE、报告和概览 | `api/tasks.py`、`api/reports.py`，真实 HTTP、游标续读、三格式导出与 Edge | PASS |
| 独立说明书逐条对照 | 原文件缺失 | BLOCKED |
