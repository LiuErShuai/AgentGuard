# AgentGuard Phase 10 验收总结

验收日期为 2026-11-30。本期检查了 Phase 01–09 的工程、迁移和前后端入口，尤其是 WorkflowRun、Risk Assessment Agent、Review Agent、Evidence 与现有 Git、AST 和依赖结构。

## 实际交付

- `backend/app/risk_engine/` 实现规范化、指纹去重、六项确定性规则、评分、可信度、政策校准、NetworkX 证据图、解释与建议、历史比较及三格式报告。
- `backend/app/api/risk.py` 与应用生命周期提供现有工作流权限下的评估、规则、风险、历史和报告 API。
- `backend/app/models/risk.py` 和 Alembic `0008_risk_engine` 持久化评估、风险、规则执行、建议、证据关系、报告与历史。Phase 09 的原始 Agent 候选继续保存在 `agent_findings`。
- `frontend/src/views/risk/RiskDashboard.vue`、Pinia、ECharts 组件和 API 封装提供评分维度、风险分类、趋势、证据图、历史与沙盒报告预览。
- 新增后端风险单元与集成测试、前端单元测试和真实 Edge 验收脚本。沿用已有依赖。 [风险引擎架构](../architecture/risk-engine-architecture.md) · [风险 API](../architecture/risk-api.md)

## 执行和结果

| 命令或流程 | 实际结果 |
| --- | --- |
| `python -m alembic upgrade head`、`current`、`check` | 默认业务库至 `0008_risk_engine`，无迁移漂移 |
| 复制已有 Phase 09 库，升级、回滚到 0007、再升级 | 项目、工作流、原始风险和证据保留，外键完整性通过 |
| `python -m pytest -q` | 137 项通过 |
| `python -m ruff check .`、`python -m ruff format --check .` | lint 和格式通过 |
| `npm.cmd test`、`npm.cmd run build` | 52 项通过，生产构建通过 |
| 真实 Uvicorn、Vite、Edge，`node tests/risk-browser.mjs` | 启动评估、图表、风险证据、历史对比、沙盒 HTML 和下载通过 |
| 真实 Phase 09、Git、AST、NetworkX、Chroma 与 HTTP | 验证证据、评分、六项规则、历史、三个格式及缓存 |
| Git 快照、无 dotenv、凭据扫描与任务书哈希 | 验收仓库只读，执行标记未出现，任务书与附件一致 |

## 实际样本和限制

复用前期联调生成的真实 Phase 09 工作流、Chroma 和 Git 快照，创建了同项目的新历史提交与独立依赖场景。当前已有模型凭据通过进程级 `DEEPSEEK_MODEL=deepseek-flash` 调用。可选 AI 解释只发送风险类别、等级、编号和证据来源类型，共返回 5 个经过引用校验的复核重点。

同项目的两个真实提交分别获得 53.24 和 63.95。第二个提交为 HIGH、PARTIAL，保存 12 项风险和 39 项证据。历史显示新增、持续及本次未观察到。独立依赖场景的证据图包含 40 个节点和 7 条传播路径。缓存基准是在小型临时项目上测得，未进行高并发负载测试。

Phase 09 的测试影响仅提供静态候选，Phase 10 将测试覆盖维度保留为未知。已不再出现的风险记录为 `NOT_OBSERVED`，解决状态保留为 `UNKNOWN`。工作流仍需原浏览器访问凭据。三种报告保存在 SQLite。系统环境变量未修改，未在项目中创建 dotenv 文件，未提交或推送 Git。

## 逐项验收

| 编号 | 验收项目 | 结果 | 验证证据 |
| --- | --- | --- | --- |
| AC-01 | RiskEngine 初始化 | PASS | FastAPI 生命周期创建 RiskService 和 RiskEngine，真实 API 创建评估。 |
| AC-02 | Phase 09 数据集成 | PASS | 真实读取先前 Phase 09 工作流和本期生成的两个工作流。 |
| AC-03 | FindingNormalizer | PASS | 工作流候选逐条校验范围、路径与引用，集成测试保留真实候选原始 ID。 |
| AC-04 | Finding Schema | PASS | Pydantic 验证风险、评分、证据和报告结构。 |
| AC-05 | Finding Fingerprint | PASS | 同项目不同提交时，稳定规则风险保持指纹。 |
| AC-06 | Finding Deduplication | PASS | 单测验证同指纹合并原始 ID、来源和有效证据。 |
| AC-07 | BaseRiskRule | PASS | 规则基类运行已注册的固定 evaluator，失败状态有记录。 |
| AC-08 | Rule Registry | PASS | 真实规则 API 返回六条规则，单测验证注册与停用。 |
| AC-09 | Rule Loader | PASS | Pydantic 校验规则阈值和停用列表；真实进程使用 JSON 阈值配置。 |
| AC-10 | Rule Evaluator | PASS | 真实记录包含规则版本、计时、理由及命中引用，异常单测留存 FAILED。 |
| AC-11 | CHANGE-001 | PASS | 真实两个提交满足文件阈值并产出变更证据。 |
| AC-12 | DEP-001 | PASS | 真实额外依赖场景包含直接与传递影响，DEP-001 命中。 |
| AC-13 | SEC-001 | PASS | 真实 auth 文件的 Git 和 AST 证据触发安全敏感复核。 |
| AC-14 | TEST-001 | PASS | 真实工作流产生静态测试线索，覆盖仍为未知。 |
| AC-15 | API-001 | PASS | 真实订单服务公开签名变化触发 API-001。 |
| AC-16 | DATA-001 | PASS | 真实迁移路径变化触发 DATA-001。 |
| AC-17 | Risk Scoring Engine | PASS | 单测核算加权分数，真实场景分数为 63.95。 |
| AC-18 | Scoring Version | PASS | 结果、报告和缓存包含配置的评分版本及权重。 |
| AC-19 | Risk Severity Classification | PASS | 单测覆盖 0、20、40、70、100 边界。 |
| AC-20 | UNKNOWN 处理 | PASS | 单测覆盖主维度未知；真实测试覆盖维度保留空值。 |
| AC-21 | Confidence Assessment | PASS | 使用实际校验来源和维度覆盖率，真实报告展示独立可信度。 |
| AC-22 | Evidence Quality Assessment | PASS | Git、AST、依赖来源在证据质量及说明中可追溯。 |
| AC-23 | Risk Policy Engine | PASS | 单测验证证据不足时严重风险校准和模型候选降级。 |
| AC-24 | Risk Correlation | PASS | 实际图根据已有共同引用及同一静态影响范围关联风险。 |
| AC-25 | Evidence Graph | PASS | 真实 ECharts 和 API 输出可定位风险、证据及静态路径。 |
| AC-26 | Evidence Relationship | PASS | 关系表保存端点和类型，真实 API 重建后校验外连端点。 |
| AC-27 | Dependency Impact | PASS | 真实目标侧分析返回 7 条静态传播路径。 |
| AC-28 | Risk Explanation | PASS | 每项生成可回溯解释，实际 DeepSeek 返回 5 个已校验复核重点。 |
| AC-29 | Recommendation Engine | PASS | 真实报告包含可核查建议，关联原有风险和证据 ID。 |
| AC-30 | Finding Evidence Validation | PASS | 跨项目、跨 SHA、路径和分块发布范围校验已测试。 |
| AC-31 | Risk Assessment Persistence | PASS | SQLite 持久化评估。并发集成测试重复请求返回同一 ID。 |
| AC-32 | Risk Rule Execution Persistence | PASS | 每次评估保存六条规则记录并可从 API 分页读取结果。 |
| AC-33 | Recommendation Persistence | PASS | 建议实体按评估和建议 ID 持久化，真实报告读取。 |
| AC-34 | Report Builder | PASS | 报告构建八章，真实三种格式均包含目标提交与评估。 |
| AC-35 | JSON Report | PASS | 真实 JSON 下载经 Pydantic 验证，分数与结果一致。 |
| AC-36 | Markdown Report | PASS | 真实 Markdown 预览和附件通过。 |
| AC-37 | HTML Report | PASS | 真实 HTML 在沙盒中预览，下载保留安全响应头。 |
| AC-38 | Report Version Management | PASS | 同模板版本幂等；集成测试更换模板版本后递增。 |
| AC-39 | Historical Risk Comparison | PASS | 同项目两次真实评估匹配不同提交。 |
| AC-40 | Risk Fingerprint History | PASS | 真实观察到新增、持续及本次未观察到，复现与等级变化单测通过。 |
| AC-41 | Risk Dashboard | PASS | 真实 Edge 打开评分、各维度与趋势首页。 |
| AC-42 | Risk Statistics | PASS | 真实页面显示按等级、类别及文件聚合的数据。 |
| AC-43 | Risk Category Chart | PASS | 真实 Edge 渲染 ECharts 类别分布。 |
| AC-44 | Risk Finding Detail | PASS | 真实 Edge 聚焦单条风险并查看证据编号。 |
| AC-45 | Evidence Graph Visualization | PASS | 真实 Edge 构建证据图并展开节点详情。 |
| AC-46 | Risk Recommendation UI | PASS | 真实 Edge 展示风险相关验证建议。 |
| AC-47 | Report Viewer | PASS | 真实 Edge 查看报告版本并切换 Markdown 和 HTML。 |
| AC-48 | Report Download | PASS | 真实 Edge 下载 HTML；真实 HTTP 下载三种格式。 |
| AC-49 | Risk Rule API | PASS | 真实调用规则列表，规则状态和版本可查。 |
| AC-50 | Risk Assessment API | PASS | 真实 API 创建、读取、评分、证据、建议和历史接口。 |
| AC-51 | Risk Report API | PASS | 真实 API 创建、列表、预览和下载报告。 |
| AC-52 | Database Migration | PASS | 默认库升至 0008，独立复制库升降级保留旧工作流数据。 |
| AC-53 | Backend Unit Tests | PASS | pytest 137 项通过，包含评分、规则、历史和图。 |
| AC-54 | Backend Integration Tests | PASS | 集成测试真实 Git 输入、隔离、并发幂等和报告。 |
| AC-55 | Frontend Tests | PASS | Vitest 52 项通过。 |
| AC-56 | Ruff Check | PASS | Ruff lint 与格式均通过。 |
| AC-57 | Frontend Build | PASS | Vite 生产构建通过。 |
| AC-58 | Risk Rule Real Integration | PASS | 两条真实场景覆盖全部六条确定性规则。 |
| AC-59 | Risk Scoring Real Integration | PASS | 真实评估核对权重、分数、分类和缺失维度。 |
| AC-60 | Evidence Graph Real Integration | PASS | 真实传播图 40 个节点，7 条传播路径，所有边端点可用。 |
| AC-61 | Report Real Integration | PASS | 真实导出 JSON、Markdown、HTML，内容与目标提交和分数一致。 |
| AC-62 | Historical Comparison Real Integration | PASS | 真实跨提交历史包含 NEW、PERSISTING、NOT_OBSERVED。 |
| AC-63 | HTML Security Test | PASS | HTML 转义用例、CSP 和无同源权限的 iframe 校验。 |
| AC-64 | Cross-project Isolation | PASS | 跨项目评估拒绝，假冒归属使用真实工作流测试。 |
| AC-65 | Cross-Commit Isolation | PASS | 真实证据集仅包含目标 SHA，错误 SHA 与报告不一致测试通过。 |
| AC-66 | API Permission Test | PASS | 错误浏览器权限不能查询或生成资源。 |
| AC-67 | Report Download Security | PASS | 报告路径参数只接受格式枚举，越权和目录穿越请求被拒绝。 |
| AC-68 | Performance Test | PASS | 20 次真实缓存命中，中位 33.2 ms，最大 148.4 ms。图节点上限经单测。 |
| AC-69 | Documentation Update | PASS | 归档任务书、README、架构、评分、证据图及 API 文档已更新。 |
| AC-70 | Phase 10 Summary | PASS | 本文件记录全部 70 项验收、真实结果和限制。 |

## 后续接入

Phase 11 可从风险、证据和验证建议生成测试计划。已确认覆盖、真实测试执行或解决状态应使用后续阶段的实际验证记录。本期停在 Phase 10。
