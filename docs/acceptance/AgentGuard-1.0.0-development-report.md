# AgentGuard 1.0.0 全程开发与交付审查报告

- **汇总日期** 2026-12-02
- **范围** Phase 01–16，从工程初始化到 Windows 本地源码交付
- **用途** 供第三方对照源码、任务书、阶段验收和运行记录审查

## 1. 交付结论

AgentGuard 已形成可独立安装、启动、维护和恢复的 Windows 单用户本地应用。主要业务流程为登记 Git 仓库、比较历史提交、分析 Git Diff 和 Python AST、计算依赖影响、可选运行 Agent 与知识库检索、生成风险和证据、人工审批、静态修复验证、跟踪异步任务和导出报告。

Phase 16 的 75 项验收中 **73 项通过、1 项受阻、1 项未执行**。最终记录为 **158 项后端测试通过、87% 后端覆盖率，58 项前端测试通过**。Ruff、pip check、Vite 生产构建及 Windows Edge 联调通过。测试计数是各阶段全量回归的快照，包含重复执行的历史用例。

发布版适用回环单用户环境。Agent 在前期有真实模型运行记录，Phase 16 复验的是缺少模型配置时的降级行为。动态执行需要可信隔离环境，当前独立测试报告保留 `NOT_RUN`，测试通过率和覆盖率为空。

## 2. 分期开发过程与证据

每期先核对前置工程与任务边界，再复用现有服务完成代码、数据库迁移或 UI，最后执行对应自动化和联调。下表的验收计数来自各期 AC 表。代码与行为应结合原任务书及分期记录核对。

| 阶段 | 开发内容与相应验证 | AC 结果 |
| --- | --- | --- |
| [01 后端初始化](Phase-01-summary.md) | 搭建 FastAPI、Pydantic Settings、统一异常、SQLite 会话、日志与生命周期。验证六个 HTTP 入口和释放资源，pytest 30 项。 | 23 通过 |
| [02 前端初始化](Phase-02-summary.md) | 搭建 Vue、Vite、Router、Pinia 与 Axios，接通实际健康指标并处理超时、断联和取消。后端 30 项、前端 22 项，真实代理及 Edge 路由验证。 | 29 通过 |
| [03 项目与数据库](Phase-03-summary.md) | 建立项目表和 Alembic，处理 Git 工作区校验、项目登记、CRUD、状态和统计。隔离 SQLite 与 Edge 实测，后端 45 项、前端 28 项。 | 35 通过 |
| [04 Git 变更](Phase-04-summary.md) | 使用 GitPython 读取分支、Commit、父提交和指定版本比较，解析 Diff Hunk、文件统计并保存快照。Edge 核对真实 Diff、历史及重启持久化，后端 56 项、前端 34 项。 | 48 通过 |
| [05 Python AST](Phase-05-summary.md) | 分析历史源码，提取符号、签名、类、导入、调用及指纹，将符号变更关联 Diff。验证文件与行号导航、符号树和重启，后端 74 项、前端 38 项。 | 54 通过 |
| [06 依赖与影响](Phase-06-summary.md) | 用 NetworkX 建立依赖图、直接与间接影响、路径和循环分析，标识静态未知与覆盖缺口。后端 79 项、前端 41 项，有实际图和浏览器持久化验证。 | 54 通过 |
| [07 知识库](Phase-07-summary.md) | 从历史提交索引 PDF、TXT、Markdown，在项目与提交范围内使用 Chroma 检索并保留出处。实测 Git、Chroma 和本地 ONNX，后端 116 项、前端 44 项。 | 54 通过 |
| [08 模型基础设施](Phase-08-summary.md) | 兼容既有 Windows 配置，接入 DeepSeek、LangChain、版本化提示、结构化输出、只读工具、SSE 与审计。实际验证对话、Tool Calling 和 RAG。合成文本另验证远程 Embedding，工作台完整 RAG 使用本地向量模式。后端 128 项、前端 47 项。 | 57 通过 |
| [09 LangGraph 工作流](Phase-09-summary.md) | 实现专家分发、证据校验、人工暂停、SQLite Checkpoint、恢复和取消。真实模型的两次工作流为 `PARTIAL`，证据及限制均保存。自动化另外覆盖完整成功场景，后端 133 项、前端 49 项。 | 76 通过 |
| [10 风险与报告](Phase-10-summary.md) | 加入确定性规则、指纹去重、评分和可信度、证据图、历史对比及三格式报告。复用真实工作流和 Git 样本，验证可选模型解释与规则证据，后端 137 项、前端 52 项。 | 70 通过 |
| [11 人工审批](Phase-11-summary.md) | 实现项目角色、版本与摘要绑定、审批策略、到期、委托、通知、审计与同线程恢复。UI 核对通过、拒绝及双人审批，并发冲突回归通过，后端 141 项、前端 54 项。 | 79 通过 |
| [12 修复与验证](Phase-12-summary.md) | 创建受控补丁、审批和历史 Worktree，校验摘要、文件范围和静态复评。随后按用户确认的个人本地范围改用静态验证。最终本地流程后端 145 项、前端 54 项，Edge 验证审批到静态报告。首次验收后端曾记录 148 项，两个数字属于不同范围。 | 首次记录 83 通过、12 部分完成、11 受阻 |
| [13 任务与 SSE](Phase-13-summary.md) | 增加持久化队列、依赖、限流、幂等、重试、取消和事件回放，并接入独立测试规划。实际验证重启、游标回放、审批等待及 DeepSeek 工作流到风险报告，后端 150 项、前端 55 项。 | 91 通过、4 未运行 |
| [14 统一报告](Phase-14-summary.md) | 实现七类报告、不可变快照、三格式导出、项目概览、风险及依赖可视化。Edge 验证版本切换、证据到 Diff、项目与比较上下文。后端 152 项、前端 58 项。 | 95 通过、2 受阻 |
| [15 集成与安全](Phase-15-summary.md) | 加固请求体、CORS、日志脱敏、健康检查、SQLite 备份恢复和报告目录查询。测真实 HTTP、SSE 游标、升级、历史产物恢复和大 Diff。后端 156 项、前端 58 项。 | 86 通过、1 失败、9 受阻、9 未运行 |
| [16 Windows 交付](Phase-16-summary.md) | 增加正式和开发模式、进程管理、首次迁移、状态页、组合备份、锁定依赖、完整手册和源码 ZIP。解包安装实测。修复并行构建覆盖正式产物的问题，复验自定义 API 前缀和 Edge 流程。后端 158 项、前端 58 项。 | 73 通过、1 受阻、1 未运行 |

任务书位于 `docs/development/Phase-01.md` 至 `Phase-16.md`。Phase 11 实际按阶段任务书实现审批授权，Phase 12 实现修复和静态验证，独立测试计划于 Phase 13 落地。全局路线表与具体阶段任务书的标题存在差异，审查时以对应阶段任务书和交付代码为准。

## 3. 当前架构与源码入口

| 层面 | 审查入口与数据关系 |
| --- | --- |
| 应用与配置 | `backend/app/application.py` 组装 FastAPI 生命周期与路由，`backend/app/core/config.py` 统一读取系统环境变量。托管运行在 `backend/app/local_runtime.py`。 |
| Git、AST 与依赖 | `backend/app/services/git_history.py`、`services/structure_service.py`、`analyzer/` 与 `services/dependency_service.py`。证据使用项目、历史比较和提交关联。 |
| 知识库、模型与 Agent | `backend/app/knowledge/`、`llm/`、`agents/`。SQLite 保存业务记录与工作流关联，Chroma 保存向量，另有 LangGraph 检查点库。 |
| 风险、审批与修复 | `backend/app/risk_engine/`、`approvals/`、`remediation/`。风险报告版本与摘要是审批和修复的重要输入。 |
| 任务、SSE 与报告 | `backend/app/tasks/`、`api/tasks.py`、`reports/`、`api/reports.py`。事件游标支持重放，报告版本固化源业务快照，三种产物可校验。 |
| 前端与部署 | `frontend/src/router/`、`stores/`、`views/` 和 `scripts/`。正式模式以 FastAPI 同源提供 Vue 产物、API 与 SSE，开发模式运行独立 Vite。 |

Alembic 从 `0001_projects` 演进至 `0012_reports`。Phase 15 和 16 保持同一迁移头。Phase 16 已在独立库验证空库初始化及从 `0011_tasks` 保留项目记录升级；组合备份恢复后重新启动并读取原报告。

## 4. 范围变更、失败项与审查边界

| 项目 | 实际状态 |
| --- | --- |
| 动态测试 | 用户将交付范围调整为 Windows 本地静态流程。独立 Worktree 用于补丁核验和静态复评，现有阶段证据没有可信动态执行、运行时行为验证或实际覆盖率。Phase 16 AC-63 因完整端到端链路仍缺真实动态结果和当期模型运行而受阻。 |
| 真实模型 | Phase 08、09、10 和 13 有实际调用记录，Phase 09 实际运行曾为部分完成。Phase 16 AC-34 的外部模型运行未重做。模型替身回归与先前真实证据各自保留。 |
| 多用户隔离 | Phase 15 AC-12 记录失败。项目、Git 和部分静态 API 仍按本地单用户信任模型运行。任务、审批和报告有各自的后端权限检查，正式启动增加回环监听及本机 Host 检查。 |
| 独立原始软件说明书 | 工作区未发现。覆盖审计根据已提供的阶段任务书和十四项矩阵完成，原始说明书逐条追溯受阻。 |
| 知识库与静态分析 | 已支持历史 Git 文档及来源检索。独立外部文档上传和完整来源管理仍有限。动态分派、反射和静态分析截断可能保留未知。 |
| 性能、安全和恢复证据 | Phase 15 实测为本机独立样本。Windows Junction 专项、长连接压力、完整全业务审计、长时资源回收和真实模型并发仍有未验项。报告目录优化验证了减少 SQL 字段投影，性能报告保留优化后的本机延时波动。 |

## 5. 审查材料和复现方法

### 版本与发布物

- 源码包为 `release/AgentGuard-v1.0.0-windows-x64.zip`，含 447 个条目。汇总时复核 ZIP CRC，且包内所有文件与当前工作区对应源码逐字节一致。
- SHA-256 为 `e4ccd11d1b2e3116ebaaa6fb0f1828d74890bade81a12484419414bf6c8cd8b2`。校验文件位于 ZIP 同目录。发布包按白名单包含源码、锁文件、脚本和既有阶段文档。此总报告在 ZIP 构建后另行生成。
- 汇总时本地 `HEAD` 和本地跟踪引用 `origin/main` 指向 `c95cb01ddd775e5fe784941e6fb3e3b991c31948`，提交标题为 `feat: deliver AgentGuard Phases 02-08`。工作区还有后续修改及未跟踪文件。审查完整交付应使用此 ZIP 或工作区源码，远程跟踪引用属于本地记录。

### 建议复核顺序

1. 先阅读 [最终逐项验收](Phase-16-summary.md) 与 [十四项覆盖矩阵](requirement-coverage-matrix.md)，区分功能实现、替身测试、历史真实联调和本轮真实联调。
2. 以独立目录解包并按 [Windows 安装](../user-guide/02-installation.md) 安装锁定依赖。后端在 `backend` 执行 `python -m pytest --cov=app --cov-report=term`、`python -m ruff check .`、`python -m ruff format --check .` 和 `python -m pip check`。前端在 `frontend` 执行 `npm test` 和 `npm run build`。
3. 用独立 SQLite、合成 Git 仓库和临时端口执行 PowerShell 启动、状态和停止。核对 `/docs`、`/openapi.json` 和健康接口，验证 Git → AST → 依赖 → 任务与报告，并核对原仓库的文件、HEAD 和暂存区。
4. 复核 [安全报告](Phase-15-security-report.md)、[性能报告](Phase-15-performance-report.md)、[恢复验证](Phase-15-recovery-test.md) 和 [需求审计](Phase-15-requirement-audit.md)。用备份恢复到新目录验证历史可读，按报告边界评价通过和受阻项。

本次汇总核对了已有阶段记录、Git 引用和 ZIP 完整性。阶段表及测试数字沿用原验收记录。
