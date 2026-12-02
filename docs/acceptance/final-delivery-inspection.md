# AgentGuard 1.0.0 最终工程检查

检查日期为 2026-12-02，平台为 Windows x64。真实前端目录为 `frontend/`，自动化目录为 `backend/tests/` 与 `frontend/tests/`。运行样本和本地测试日志位于被忽略的 `data/temp/`，发布产物位于 `release/`。

| 项目 | 实际检查结果 |
| --- | --- |
| 历史 | Phase 01–16 的 16 份任务书和 16 份阶段总结均可读取。原需求矩阵沿用已提供任务书。Phase 12 首次验收与修改为本地静态范围后的测试数分别保留。 |
| 后端 | 应用工厂、API Router、SQLAlchemy、Alembic、Git、AST、NetworkX、Chroma、LangGraph、风险、审批、修复、调度、SSE、报告和健康入口在工程中。 |
| 前端 | Vue Router、Pinia 与 Axios 连接实际后端。Edge 实测系统状态和项目列表。报告、工作流、审批与独立测试的入口见 Phase 16 和本次回归。 |
| 运行时清点 | localhost 的 OpenAPI 返回 200 个路径、220 个操作。角色目录 8 项，只读工具目录 20 项。 |
| 数据库 | Alembic `0012_reports`。独立库初始化后用于本次联调。 |
| 测试 | 本轮后端 158 项、前端 58 项。覆盖率 87%。同一后端集合的两次运行分别保留结果。 |
| 初始 Git | `main`、`origin/main` 及远程查询均为 `f5ab770a0c298f7c341a84dfdac2500782f0ceb1`，提交为总报告。初始暂存区为空，后续阶段有未提交源码及文档。远程查询时无 `v1.0.0` 标签，本地同名标签查询为空。 |
| 原发布包 | 447 个条目。CRC、校验文件 SHA-256、独立解包及包内对应工作区文件逐字节核对通过。此前 SHA-256 为 `e4ccd11d1b2e3116ebaaa6fb0f1828d74890bade81a12484419414bf6c8cd8b2`。 |
| 本次边界 | 真实模型可用，三个样本均因复核限制保留 `PARTIAL`。动态测试维持静态交付范围。提交和标签等待候选清单确认。 |

交付顺序为隔离回归、真实模型工作流、安全检查、候选归档验证和展示提交清单。确认后才能建立正式本地 Git 提交与注释标签。 [历史开发审查](AgentGuard-1.0.0-development-report.md) · [候选文件清单](final-delivery-candidate-files.md)
