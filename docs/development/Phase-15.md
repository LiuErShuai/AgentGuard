# AgentGuard V1.0 — Phase 15 系统集成、全面质量保障与安全加固开发任务书

**项目名称：** AgentGuard  
**开发阶段：** Phase 15  
**阶段名称：** System Integration, Quality Assurance & Security Hardening  
**前置阶段：** Phase 01～14  
**开发环境：** Windows  
**后端：** Python 3.11+、FastAPI、SQLAlchemy、SQLite  
**AI Agent：** LangChain 1.x、LangGraph、DeepSeek API  
**向量数据库：** ChromaDB  
**代码分析：** GitPython、AST、NetworkX  
**前端：** Vue 3、JavaScript ES6+、Vite、Pinia、Element Plus、ECharts  
**测试：** pytest、unittest.mock、pytest-cov（如已安装）、Ruff  
**开发目标：** 对 AgentGuard 全部业务模块开展系统级集成、安全审计、性能测试、异常恢复和全面回归，达到 V1.0 交付质量要求。

---

# 1. 项目背景

AgentGuard 是一个基于 AI Agent 的代码变更安全分析、风险治理和智能修复验证平台。

前十四期已经建设或规划了以下能力：

1. 项目管理。
2. Git 仓库管理。
3. Commit 管理。
4. Git Diff 代码变更分析。
5. Python AST 静态分析。
6. NetworkX 模块依赖分析。
7. ChromaDB RAG 知识库。
8. DeepSeek API 模型接入。
9. LangChain 1.x。
10. LangGraph 多 Agent 工作流。
11. Evidence 证据管理。
12. 智能风险评估。
13. 风险评分和风险规则。
14. 人工审查与审批。
15. 智能修复计划。
16. 代码补丁生成。
17. 隔离测试执行。
18. 修复验证。
19. 异步任务管理。
20. SSE 实时进度推送。
21. 统一报告系统。
22. Dashboard 数据可视化。
23. 独立测试计划与测试结果报告。
24. 报告历史与版本管理。
25. 前后端业务导航与集成。

Phase 15 不再重点增加新的业务功能。

本期主要检查这些功能是否真正形成稳定、可靠、安全的完整系统。

特别注意：

之前各期完成开发，不代表所有功能已经通过真实集成测试。

必须以当前工程代码、数据库、接口和实际测试结果为依据。

---

# 2. 开发前置检查

开始编码前，完整检查：

- AGENTS.md。
- README.md。
- Phase 01～Phase 14 开发文档。
- Phase 01～Phase 14 阶段总结。
- Phase 14 requirement-coverage-matrix.md。
- 所有架构设计文档。
- 所有数据库迁移文件。
- 所有后端 API。
- 所有前端路由。
- 所有 Pinia Store。
- 所有 Agent Tools。
- 所有 LangGraph Workflow。
- 所有异步任务 Handler。
- 所有 SSE 接口。
- 所有测试执行入口。
- 所有报告生成入口。
- 所有审批入口。

如果部分阶段总结不存在，直接检查实际工程代码。

禁止假设某个模块已经实现。

## 2.1 生成现状检查报告

新增：

docs/development/Phase-15-implementation-plan.md

必须包含：

1. 当前项目结构。
2. 后端模块清单。
3. 前端模块清单。
4. 数据库表清单。
5. API 接口清单。
6. Agent 节点清单。
7. Agent Tool 清单。
8. 异步任务类型。
9. SSE 事件类型。
10. 测试执行方式。
11. 报告生成方式。
12. 已有安全措施。
13. 已有性能优化。
14. 历史遗留问题。
15. 前十四期功能覆盖情况。
16. 本期实施计划。

检查后直接开始开发，不需要等待用户逐项确认。

---

# 3. Phase 15 总体开发目标

本期分为十二个开发批次：

| 批次 | 开发内容 |
|---|---|
| 15-A | 全系统代码审查与架构质量检查 |
| 15-B | 后端安全加固 |
| 15-C | AI Agent 与 Tool Calling 安全 |
| 15-D | Git 和代码执行安全 |
| 15-E | 数据库与数据一致性 |
| 15-F | 异步任务与 SSE 稳定性 |
| 15-G | API 性能与数据库性能优化 |
| 15-H | AI Agent 工作流性能与稳定性 |
| 15-I | 前端性能与交互质量优化 |
| 15-J | 全系统集成与端到端测试 |
| 15-K | 故障注入、异常恢复和回归测试 |
| 15-L | 最终质量验收与文档交付 |

必须依次完成。

如果某项前置功能缺失，记录 BLOCKED，不得用 Mock 成功结果代替真实功能。

---

# 4. Batch 15-A：全系统代码审查与架构质量检查

## 4.1 后端代码审查

检查：

- FastAPI Router。
- Service。
- Repository。
- SQLAlchemy Model。
- Pydantic Schema。
- Dependency Injection。
- Exception Handler。
- Middleware。
- Agent Service。
- LangGraph Workflow。
- Tool Registry。
- RAG Service。
- Git Service。
- AST Analyzer。
- Dependency Analyzer。
- Risk Engine。
- Approval Service。
- Remediation Service。
- Test Execution Service。
- Task Manager。
- SSE Service。
- Report Service。
- Statistics Service。

重点发现：

1. 重复业务逻辑。
2. 循环依赖。
3. 不合理的跨模块直接调用。
4. Service 直接操作其他模块内部数据库实现。
5. 过长函数。
6. 不合理的全局状态。
7. 未关闭的数据库 Session。
8. 未关闭的文件句柄。
9. 未处理的 asyncio Task。
10. 未捕获的后台任务异常。
11. 资源泄漏。
12. 错误的异常吞噬。
13. 缺少输入校验。
14. 不一致的 API 返回结构。
15. 过度使用同步阻塞操作。
16. 不合理的数据库查询。
17. 过度复杂的状态管理。

不要为了统一形式进行无意义的大规模重构。

## 4.2 前端代码审查

检查：

- Vue Router。
- Pinia。
- API 封装。
- 页面组件。
- 公共组件。
- ECharts。
- Vue Flow（如果使用）。
- SSE 客户端。
- 项目上下文。
- Commit 上下文。
- 报告预览。
- 错误处理。

重点发现：

1. 重复 API 请求。
2. 组件重复。
3. 无用状态。
4. 过长组件。
5. 内存泄漏。
6. 未销毁的 ECharts 实例。
7. 未取消的请求。
8. 过期请求覆盖新数据。
9. 页面切换后旧数据残留。
10. 不一致的 Loading State。
11. 不一致的 Empty State。
12. 不一致的 Error State。
13. 路由权限遗漏。
14. 长列表渲染性能问题。

## 4.3 代码质量

执行：

```powershell
.\.venv\Scripts\python.exe -m ruff check .

.\.venv\Scripts\python.exe -m ruff format --check .

.\.venv\Scripts\python.exe -m pytest -v

.\.venv\Scripts\python.exe -m pip check

npm run build
```

如果项目使用不同的虚拟环境路径或 npm 脚本，以实际工程为准。

修复新增问题时，不得掩盖原有问题。

建立历史问题清单，区分：

- 本期新增问题。
- 历史遗留问题。
- 已修复问题。
- 暂缓修复问题。
- BLOCKED 问题。

---

# 5. Batch 15-B：后端安全加固

对 FastAPI 后端开展系统性安全检查。

## 5.1 身份认证

如果项目已有认证机制，检查：

- 登录验证。
- Token 验证。
- Token 过期。
- Token 撤销。
- 用户身份解析。
- 无效 Token。
- 过期 Token。
- 未授权请求。
- 敏感接口保护。

如果原项目是本地单用户模式，不要为了增加技术复杂度直接引入完整用户管理体系。

但必须明确本地访问边界和安全假设。

## 5.2 权限控制

检查：

- 项目访问权限。
- Git 仓库访问权限。
- 报告访问权限。
- 任务访问权限。
- 测试执行权限。
- 修复执行权限。
- 审批权限。
- 系统管理权限。

关键要求：

权限验证必须由后端执行。

前端隐藏按钮不等于权限控制。

必须防止：

- 修改 project_id 越权。
- 修改 report_id 越权。
- 修改 task_id 越权。
- 访问其他项目的 Evidence。
- 下载其他项目的报告。
- 通过直接请求 API 绕过审批。

## 5.3 输入验证

检查所有外部输入：

- project_id。
- comparison_id。
- commit_sha。
- file_path。
- branch_name。
- report_id。
- task_id。
- query。
- document_id。
- tool_arguments。
- test_command。
- patch_content。

使用 Pydantic 验证结构、长度、类型和取值范围。

对资源 ID 进行归属验证。

不能只验证数据格式，还必须验证用户是否有权操作对应资源。

## 5.4 文件安全

所有涉及文件系统的模块必须检查：

- Path Traversal。
- 非法文件路径。
- Windows 盘符绕过。
- UNC 路径。
- 符号链接。
- Junction。
- 文件覆盖。
- 非法扩展名。
- 超大文件。
- 临时文件泄漏。
- 文件删除越权。

使用安全的路径解析和资源根目录限制。

不能只使用字符串前缀判断路径是否位于允许目录内。

对 Windows Reparse Point 和目录链接进行专门测试。

## 5.5 API 安全

检查：

- CORS。
- 请求体大小。
- 请求频率。
- 超时。
- 异常返回。
- 敏感字段。
- 错误堆栈。
- 文件下载。
- SSE 访问权限。
- 重复请求。
- 请求参数边界。

CORS 只能配置明确需要的来源。

不得为了方便直接设置为允许所有来源并携带凭据。

对高成本接口建立合理限制：

- Agent 分析。
- RAG 检索。
- 报告生成。
- 测试执行。
- 修复执行。
- 文件导入。

## 5.6 敏感信息保护

禁止在以下位置输出：

- DeepSeek API Key。
- Authorization Header。
- 用户 Token。
- 数据库连接敏感参数。
- 完整私有代码。
- 未授权的测试日志。
- 敏感环境变量。

建立统一日志脱敏函数。

检查异常日志、HTTP 请求日志、Agent 日志和报告导出。

---

# 6. Batch 15-C：AI Agent 与 Tool Calling 安全

这是 AgentGuard 的核心安全模块。

必须重点审查 LangChain 1.x、LangGraph 和 DeepSeek Tool Calling 的实际实现。

## 6.1 Agent Tool Registry

建立或完善统一 Tool Registry。

每个工具必须定义：

- tool_name。
- description。
- input_schema。
- permission_scope。
- risk_level。
- timeout。
- execution_mode。
- enabled。
- audit_required。

工具风险级别：

- READ_ONLY。
- RESTRICTED.
- APPROVAL_REQUIRED。
- BLOCKED。

具体名称应与现有项目枚举风格保持一致。

工具权限必须由服务端控制。

不能因为模型请求调用某个 Tool 就直接执行。

## 6.2 工具参数验证

所有模型生成的 Tool Arguments 必须经过：

1. JSON 解析。
2. Pydantic Schema 验证。
3. 资源归属检查。
4. 权限检查。
5. 参数范围检查。
6. 执行策略检查。
7. 超时检查。

禁止直接执行模型生成的任意 Python 代码。

禁止使用：

- eval。
- exec。
- 任意动态 import。
- 任意 shell 命令。
- 任意文件读写。

除非属于经过严格设计和隔离的专用执行模块。

## 6.3 Prompt Injection 防护

检查：

- Git Commit Message。
- Git Diff。
- 源代码注释。
- README。
- RAG 文档。
- 外部网页。
- 测试输出。
- Agent Tool 返回结果。

以上内容均视为不可信数据。

要求：

- 不可信内容不能覆盖系统权限。
- 不可信内容不能改变 Agent 工具授权。
- 不可信内容不能绕过 Human-in-the-loop。
- 不可信内容不能直接触发高风险工具。
- 不可信内容不能修改系统 Prompt。
- 不可信内容不能泄露 API Key。

对 RAG 文档中的指令性文本，必须作为被分析内容，而不是系统指令执行。

## 6.4 Agent 状态与 Checkpoint

检查：

- StateGraph。
- Nodes。
- Edges。
- Conditional Edges。
- Checkpoint。
- Resume。
- Interrupt。
- Human-in-the-loop。

重点验证：

1. 工作流状态保存正确。
2. 工作流恢复后不会重复执行危险操作。
3. 人工审批后恢复的是正确节点。
4. Checkpoint 与项目、任务绑定。
5. 不同任务的 State 不会混合。
6. 任务取消后不能继续执行。
7. 失败节点具有清晰错误信息。
8. 工具调用记录可以追溯。

## 6.5 Agent 执行预算

增加或完善可配置限制：

- 最大 Agent 执行时间。
- 最大节点执行次数。
- 最大 Tool Calling 次数。
- 最大重试次数。
- 最大输入 Token。
- 最大输出 Token。
- 最大并发任务数。

如果现有模型 API 没有返回真实 Token 使用量，不得伪造统计数据。

超出限制必须安全终止工作流并保存任务状态。

---

# 7. Batch 15-D：Git 与代码执行安全

这是 AgentGuard 最重要的安全检查之一。

## 7.1 Git 命令安全

检查 GitPython 和 subprocess 的使用。

要求：

- 优先使用 GitPython API。
- 必须使用 subprocess 时传入参数列表。
- 禁止通过 shell=True 执行不可信字符串。
- 限制允许执行的 Git 子命令。
- 校验仓库根目录。
- 校验 Commit SHA。
- 校验分支名称。
- 限制 Git 命令执行时间。
- 限制输出大小。
- 记录执行审计。

不得直接将用户输入拼接成 Shell 命令。

## 7.2 测试命令执行安全

所有测试执行必须明确：

- 执行目标。
- 执行目录。
- 执行命令。
- 允许环境变量。
- 执行超时。
- 资源限制。
- 输出限制。
- 执行状态。

禁止自动执行：

- 未经授权的任意脚本。
- 用户提供的任意 Shell 命令。
- 不可信代码中的安装脚本。
- 未经审核的构建命令。

## 7.3 隔离执行环境

检查 Phase 12 的 Sandbox。

必须明确：

- Sandbox 是否真正隔离。
- 是否存在宿主机目录挂载。
- 是否存在宿主机敏感文件访问。
- 是否能够访问用户主目录。
- 是否能够读取系统环境变量。
- 是否能够访问网络。
- 是否能够启动其他进程。
- 是否能够修改仓库外文件。
- 是否能够逃逸执行目录。

如果当前实现只是使用临时目录和 subprocess，不能直接将其描述为安全沙箱。

必须明确其实际安全边界。

对不可信代码执行，应使用真正的隔离机制。

如果当前 Windows 环境没有可靠 Sandbox 能力，必须将执行状态标记为 BLOCKED，并明确提示，不得静默退化为宿主机执行。

## 7.4 Patch 安全

检查：

- Patch 路径。
- Patch 内容。
- Patch Hash。
- 修改文件范围。
- 删除文件。
- 新增文件。
- 二进制文件。
- 路径穿越。
- 符号链接。
- 补丁覆盖。
- 补丁回滚。

Patch 应限制在指定工作区。

禁止补丁修改仓库以外的文件。

修复前必须保存可恢复的原始状态。

---

# 8. Batch 15-E：数据库与数据一致性

检查 SQLite 和 SQLAlchemy。

## 8.1 数据库连接

检查：

- Session 生命周期。
- Connection Pool。
- 事务管理。
- 数据库关闭。
- 并发读写。
- SQLite 锁。
- Busy Timeout。
- WAL 配置。
- 数据库异常恢复。

不能未经评估就对所有数据库操作启用高并发写入。

SQLite 应采用适合当前负载的并发策略。

## 8.2 事务一致性

重点检查：

- 项目创建。
- Comparison 创建。
- 风险结果保存。
- Evidence 保存。
- 审批记录。
- Patch 保存。
- 测试结果。
- 报告元数据。
- 任务状态。
- 报告产物。

多个关联数据需要保持一致。

如果事务失败，不允许产生错误的半完成状态。

## 8.3 数据库迁移

检查所有 Alembic Migration：

- Migration 是否完整。
- 是否存在冲突。
- 是否有不可逆操作。
- 是否可能丢失历史数据。
- 是否有缺失索引。
- 是否有错误外键。
- 是否有不合理的唯一约束。

在独立测试数据库上验证：

1. 从空数据库完整迁移。
2. 从前一阶段数据库升级。
3. 升级后业务数据完整。
4. 应用启动正常。
5. 主要业务接口正常。

不得直接对用户正式数据库进行破坏性实验。

## 8.4 数据一致性检查

重点检查：

- Task 与 TaskResult。
- Task 与 Report。
- Risk Finding 与 Evidence。
- Approval 与 Patch。
- Test Plan 与 Test Execution。
- Test Execution 与 Test Case。
- Remediation 与 Verification。
- Report 与 Source Resource。

检查外键、资源归属和历史快照。

发现孤立记录时生成诊断信息，不得未经授权自动删除历史记录。

## 8.5 备份和恢复

完善本地 SQLite 备份机制。

要求：

- 支持数据库一致性备份。
- 支持备份文件校验。
- 支持备份恢复。
- 支持备份版本标识。
- 恢复前检查目标文件。
- 恢复失败不能破坏原数据库。
- 明确 ChromaDB 与报告文件的备份范围。

建立完整数据恢复说明。

---

# 9. Batch 15-F：异步任务与 SSE 稳定性

复用 Phase 13 任务管理体系。

## 9.1 任务状态一致性

检查任务状态：

- PENDING。
- QUEUED。
- RUNNING。
- WAITING_APPROVAL。
- COMPLETED。
- PARTIAL。
- FAILED。
- CANCELLED。
- TIMEOUT。
- BLOCKED。

以实际项目枚举为准。

要求：

- 合法状态转换。
- 非法状态转换拦截。
- 任务状态持久化。
- 重复提交幂等。
- 取消操作幂等。
- 任务失败记录原因。
- 任务恢复不重复执行不可逆操作。

## 9.2 并发控制

检查：

- 最大任务并发数。
- 同一项目并发限制。
- 同一资源重复执行。
- Agent 并发。
- 模型 API 并发。
- 报告生成并发。
- 测试执行并发。

根据本地硬件和 API 限制制定合理默认值。

## 9.3 异常处理

测试：

- 用户取消。
- 服务异常。
- 数据库异常。
- 模型超时。
- SSE 断开。
- 浏览器刷新。
- 后端重启。
- 子进程异常退出。
- 报告写入失败。

对于可恢复任务，恢复前必须检查当前实际执行状态，防止重复执行危险命令。

## 9.4 SSE 稳定性

检查：

- 事件 ID。
- 心跳。
- 断线重连。
- 重复事件。
- 事件顺序。
- 权限验证。
- 客户端关闭。
- 任务结束。
- 服务端资源释放。

浏览器重新连接时应根据已有事件 ID 或任务当前状态进行恢复。

不能保证事件持久化时，应明确回退到任务状态快照。

SSE 事件不能包含敏感信息或模型隐藏推理。

---

# 10. Batch 15-G：API 与数据库性能优化

本期必须建立实际性能基线。

## 10.1 API 性能

选择核心接口：

- Dashboard Overview。
- Project List。
- Comparison List。
- Diff Summary。
- AST Analysis Result。
- Dependency Graph。
- Risk Report。
- Test Execution Result。
- Approval List。
- Task List。
- Report List。
- Report Detail。

记录：

- 平均响应时间。
- P50。
- P95。
- P99（样本量足够时）。
- 请求数量。
- 错误率。
- 数据库查询次数。

## 10.2 数据库性能

检查：

- N+1 查询。
- 缺失索引。
- 不必要的全表扫描。
- 重复查询。
- 大字段重复读取。
- 分页实现。
- 统计查询。
- 事务持续时间。

对大型报告、Diff 和日志使用按需读取。

## 10.3 性能测试目标

先使用当前真实开发环境建立基线。

建议初始目标：

| 指标 | 建议目标 |
|---|---|
| 普通列表 API P95 | 不超过 500ms |
| 普通详情 API P95 | 不超过 500ms |
| Dashboard P95 | 不超过 1000ms |
| SSE 连接建立 | 不超过 1000ms |
| 数据库查询 | 不存在明显 N+1 |
| 前端路由切换 | 不出现明显阻塞 |
| 大型报告预览 | 不一次性重复加载完整文件 |

以上为本地开发环境的建议目标，不是无条件性能保证。

测试时记录 CPU、内存、数据规模、并发数和硬件环境。

不能通过缓存旧数据或返回假数据达到指标。

## 10.4 性能优化原则

优先：

- SQLAlchemy 查询优化。
- 必要索引。
- 合理分页。
- 数据裁剪。
- 异步 I/O。
- 有范围的缓存。
- 前端按需加载。
- 图表数据聚合。
- 大型 Diff 分页。

禁止：

- 缓存未授权的数据。
- 缓存不同 Commit 的混合数据。
- 缓存不同权限用户的数据。
- 因性能优化而删除必要的安全校验。

---

# 11. Batch 15-H：AI Agent 稳定性与性能优化

## 11.1 DeepSeek API

检查：

- 请求超时。
- 连接超时。
- 重试策略。
- 速率限制。
- API Key 读取。
- 响应解析。
- Tool Calling。
- Structured Output。
- 模型异常。
- 流式响应。

重试只应用于适合重试的错误。

对于可能重复产生外部副作用的工具调用，不得盲目重试。

## 11.2 Structured Output

检查所有 Pydantic 输出：

- 缺少字段。
- 字段类型错误。
- 枚举错误。
- 空值。
- 超长文本。
- JSON 解析失败。
- 模型返回非预期内容。

结构化输出失败时，应记录失败状态和可追溯错误。

不能使用默认假数据伪造模型输出成功。

## 11.3 LangGraph 工作流

测试：

- 正常执行。
- Conditional Edges。
- 节点失败。
- 工具失败。
- Checkpoint。
- Interrupt。
- Resume。
- Human-in-the-loop。
- 取消。
- 超时。
- 重复执行。
- 部分完成。

重点检查工作流状态是否会在服务重启后恢复。

## 11.4 RAG 稳定性

检查：

- 文档导入。
- 文档解析。
- Chunk 切分。
- Embedding。
- ChromaDB 写入。
- 向量检索。
- Metadata Filtering。
- Top-K Retrieval。
- 文档删除。
- 文档重新导入。
- 重复导入。
- 向量数据与业务元数据一致性。

重点检查 ChromaDB 数据与 SQLite 文档记录是否可能不一致。

建立可恢复的索引重建机制。

## 11.5 Agent 质量测试

建立固定测试案例：

- 简单代码变更。
- 高风险代码变更。
- 无风险代码变更。
- 多文件代码变更。
- 依赖影响变更。
- 删除关键函数。
- 修改权限判断。
- 缺失测试。
- Evidence 不足。
- 模型输出异常。

评估：

- 分析完整性。
- 风险分类准确性。
- 证据关联完整性。
- 结构化输出成功率。
- 工具调用成功率。
- 工作流完成率。

Agent 的正确性必须使用人工标注的测试基准进行评估。

不得只用模型自身的判断验证模型自身。

---

# 12. Batch 15-I：前端性能与交互质量优化

## 12.1 Vue 组件

检查：

- 组件生命周期。
- 响应式依赖。
- Pinia 状态。
- 事件监听。
- 页面销毁。
- 组件复用。
- 异步请求。
- 错误提示。

## 12.2 ECharts

重点检查：

- 初始化。
- resize。
- dispose。
- 数据更新。
- 页面切换。
- 大型数据量。
- 多次刷新。
- 重复实例。

## 12.3 SSE

检查：

- 页面刷新后恢复。
- 组件卸载后断开。
- 任务结束后关闭。
- 连接断开后恢复。
- 重复事件处理。
- 多页面订阅。

## 12.4 页面体验

检查：

- Dashboard。
- Project Dashboard。
- Report Center。
- Report Viewer。
- Risk Report。
- Test Plan。
- Test Execution。
- Approval。
- Remediation。
- Task Center。
- Dependency Graph。
- Evidence Graph。
- Agent Workflow。

重点修复：

- 页面白屏。
- 图表错位。
- 数据闪烁。
- 空状态错误。
- 按钮失效。
- 页面跳转丢失上下文。
- 加载状态不准确。
- 请求失败无提示。
- 表格横向溢出。
- 长文本破坏布局。

## 12.5 前端安全

检查：

- v-html。
- Markdown 渲染。
- HTML 报告预览。
- XSS。
- URL 跳转。
- 敏感数据存储。
- 浏览器控制台日志。
- 本地缓存。

禁止直接信任模型生成的 HTML。

报告预览使用安全渲染和必要的隔离措施。

---

# 13. Batch 15-J：完整业务流程端到端测试

必须使用真实工程、独立测试仓库、独立测试数据库和真实业务接口。

不允许只使用 Mock 完成验收。

## 流程一：项目注册

1. 注册 Git 项目。
2. 验证仓库路径。
3. 验证仓库信息。
4. 获取 Commit。
5. 检查项目 Dashboard。

## 流程二：代码变更分析

1. 选择 Base Commit。
2. 选择 Target Commit。
3. 创建 Comparison。
4. 获取 Git Diff。
5. 执行 AST。
6. 构建依赖图。
7. 查看代码变更。
8. 查看依赖影响。
9. 生成变更报告。

## 流程三：AI Agent 风险分析

1. 创建分析任务。
2. 启动 LangGraph。
3. Planner 分析任务。
4. 调用专业 Agent。
5. 执行授权工具。
6. 收集 Evidence。
7. 执行 RAG 检索。
8. DeepSeek 生成结构化分析。
9. Risk Engine 计算风险。
10. 保存风险结果。
11. 生成风险报告。
12. 查看 Agent Workflow。

## 流程四：独立测试

不依赖智能修复任务。

1. 选择 Git Comparison。
2. 创建测试计划。
3. 查看测试用例。
4. 申请测试执行授权。
5. 执行隔离测试。
6. 收集真实测试结果。
7. 查看测试通过率。
8. 查看失败日志。
9. 生成测试结果报告。

如果隔离环境不可用，必须标记 BLOCKED。

不能为了完成测试而退回宿主机执行不可信代码。

## 流程五：审批

1. 创建审批申请。
2. 查看风险依据。
3. 人工批准或拒绝。
4. 保存审批记录。
5. 检查操作审计。
6. 验证未授权操作被拦截。

## 流程六：智能修复

1. 创建修复计划。
2. 生成 Patch。
3. 检查 Patch Hash。
4. 申请审批。
5. 执行审批。
6. 在隔离环境应用 Patch。
7. 执行测试。
8. 重新执行静态分析。
9. 重新评估风险。
10. 生成修复验证报告。

## 流程七：统一报告

1. 查看 Report Center。
2. 查看代码变更报告。
3. 查看依赖影响报告。
4. 查看风险报告。
5. 查看测试报告。
6. 查看修复报告。
7. 生成综合分析报告。
8. 导出 JSON。
9. 导出 Markdown。
10. 导出 HTML。
11. 查看历史版本。
12. 验证历史报告不被覆盖。

## 流程八：完整任务恢复

1. 启动耗时任务。
2. 检查任务状态。
3. 断开 SSE。
4. 重新连接。
5. 刷新浏览器。
6. 检查任务状态。
7. 在测试环境模拟后端重启。
8. 检查任务恢复策略。
9. 验证不存在重复危险操作。

---

# 14. Batch 15-K：故障注入、异常恢复与回归测试

本批次重点验证系统在异常环境下的行为。

## 14.1 模型异常

模拟：

- DeepSeek 超时。
- API Key 无效。
- 网络中断。
- 限流。
- 非法 JSON。
- Tool Calling 参数错误。
- 模型返回空内容。

验证：

- 任务正确失败或部分完成。
- 错误记录完整。
- 不生成虚假风险结果。
- 不错误标记报告成功。

## 14.2 数据库异常

模拟：

- 数据库连接失败。
- 写入失败。
- 锁等待超时。
- 事务回滚。
- 数据库重启。
- 迁移失败。

验证：

- 数据完整性。
- 错误恢复。
- 任务状态一致。
- 报告与业务资源关联正确。

## 14.3 文件系统异常

模拟：

- 报告目录不存在。
- 文件无权限。
- 文件被占用。
- 磁盘空间不足。
- 临时文件写入失败。
- 文件 Hash 不一致。

验证：

- 不产生错误成功状态。
- 清理不完整产物。
- 保留历史报告。
- 输出明确错误。

## 14.4 SSE 异常

模拟：

- 浏览器断开。
- 服务端断开。
- 重复订阅。
- 重复事件。
- 事件延迟。
- 任务结束后继续订阅。

验证连接资源正常释放。

## 14.5 并发异常

测试：

- 同时启动多个 Agent 任务。
- 同一 Comparison 重复提交。
- 多用户同时访问报告（如果支持多用户）。
- 多个报告同时生成。
- 测试执行与报告生成同时进行。
- 用户切换项目时旧请求返回。

检查数据串扰和资源竞争。

## 14.6 回归测试

运行前十四期所有自动化测试。

对于本期修复的历史缺陷增加专门回归测试。

不得通过删除或跳过历史测试让整个测试套件变绿。

---

# 15. Batch 15-L：最终质量验收

建立统一验收清单。

所有验收项必须记录：

- 验收编号。
- 验收内容。
- 测试方法。
- 测试结果。
- 证据。
- 问题记录。
- 修复状态。

验收状态：

- PASS。
- FAIL。
- BLOCKED。
- NOT RUN。

不能将未执行测试标记为 PASS。

---

# 16. 统一日志与可观测性

完善现有日志系统。

每次业务执行应尽可能记录：

- timestamp。
- level。
- request_id。
- task_id。
- project_id。
- comparison_id。
- agent_name。
- tool_name。
- duration_ms。
- status。
- error_code。

要求：

1. 日志格式统一。
2. 敏感信息脱敏。
3. 关键操作可追溯。
4. Agent 工具调用可追溯。
5. 审批操作可追溯。
6. Patch 操作可追溯。
7. 测试执行可追溯。
8. 报告生成可追溯。
9. 异常具有明确错误编号。
10. 日志不暴露模型隐藏推理。

建立日志分级：

- DEBUG。
- INFO。
- WARNING。
- ERROR。
- CRITICAL。

增加健康检查接口：

GET /api/v1/health

GET /api/v1/health/ready

GET /api/v1/health/dependencies

健康检查至少覆盖：

- FastAPI。
- SQLite。
- ChromaDB。
- 报告存储目录。
- 模型配置状态。
- 后台任务系统。

健康检查不得泄露 API Key 或内部敏感配置。

模型未配置时，可以返回降级状态，但不能因此错误地认为整个系统不可用。

---

# 17. 配置与环境变量管理

继续使用 Windows 系统环境变量。

禁止创建 .env 和 .env.example。

不得擅自修改用户系统环境变量。

检查所有配置项：

- 类型校验。
- 默认值。
- 缺失值。
- 非法值。
- 敏感配置。
- 配置说明。
- 运行时加载方式。

建立统一配置文档：

docs/operations/environment-configuration.md

列出：

- 环境变量名称。
- 用途。
- 类型。
- 是否必填。
- 默认值。
- 是否敏感。
- 适用模块。
- 配置错误表现。

禁止将 API Key 硬编码在源码中。

禁止将 API Key 写入 Git 仓库。

---

# 18. 系统启动与关闭可靠性

检查 Windows 本地开发启动流程。

后端启动：

- 数据库初始化。
- Migration 检查。
- ChromaDB 初始化。
- 配置校验。
- Router 注册。
- Background Task 初始化。
- SSE 初始化。
- 日志初始化。

后端关闭：

- 停止接受新任务。
- 通知后台任务。
- 等待可安全完成的任务。
- 关闭数据库 Session。
- 关闭 HTTP Client。
- 关闭文件资源。
- 关闭 ChromaDB。
- 保存必要的任务状态。

不得在进程退出时直接丢弃所有正在运行的任务状态。

前端启动：

- npm 依赖检查。
- Vite 启动。
- API Base URL。
- 连接状态。
- 错误提示。

具体脚本沿用已有项目结构。

---

# 19. 安全测试清单

至少覆盖以下攻击场景：

1. SQL Injection。
2. Path Traversal。
3. Windows UNC 路径绕过。
4. Windows Junction 绕过。
5. Command Injection。
6. Shell 参数注入。
7. XSS。
8. HTML 注入。
9. Markdown 注入。
10. Prompt Injection。
11. Tool Calling 越权。
12. 未授权审批。
13. 跨项目数据访问。
14. 跨项目报告下载。
15. 任意本地文件读取。
16. 任意文件覆盖。
17. Patch 路径逃逸。
18. API Key 泄露。
19. SSE 越权订阅。
20. 重复危险任务执行。
21. Agent 无限循环。
22. 超大文件上传。
23. 恶意文档导入。
24. 恶意 Git 仓库输入。
25. 不可信测试代码执行。

测试必须在独立环境进行。

不得为了验证攻击效果而破坏真实项目数据。

---

# 20. 自动化测试要求

## 20.1 后端

使用 pytest。

测试：

- API。
- Service。
- Repository。
- Database。
- Agent。
- Tools。
- LangGraph。
- RAG。
- Git。
- AST。
- Dependency。
- Risk。
- Approval。
- Remediation。
- Sandbox。
- Test Execution。
- Task。
- SSE。
- Report。
- Statistics。

执行：

```powershell
.\.venv\Scripts\python.exe -m pytest -v

.\.venv\Scripts\python.exe -m ruff check .

.\.venv\Scripts\python.exe -m ruff format --check .

.\.venv\Scripts\python.exe -m pip check
```

如果 pytest-cov 已配置：

```powershell
.\.venv\Scripts\python.exe -m pytest --cov=app --cov-report=term-missing
```

覆盖率应按实际代码和模块风险分析，不得为了追求数字生成大量没有实际断言的测试。

## 20.2 前端

使用项目现有测试框架。

执行：

```powershell
npm run test

npm run build
```

根据实际 package.json 调整。

测试：

- Dashboard。
- Project Context。
- Router。
- Pinia。
- API。
- SSE。
- Report Center。
- Report Viewer。
- Risk Chart。
- Dependency Graph。
- Evidence Graph。
- Agent Workflow。
- Test Execution。
- Approval。
- Remediation。
- Loading。
- Empty。
- Error。

## 20.3 集成测试

必须至少覆盖：

- Git → AST → Dependency。
- Diff → Agent → Evidence。
- Agent → Risk Engine。
- Risk → Approval。
- Test Plan → Test Execution。
- Remediation → Sandbox → Verification。
- Task → SSE。
- Business Result → Report。
- Report → Export。
- Database → Dashboard。

---

# 21. 性能验收

建立：

docs/acceptance/Phase-15-performance-report.md

记录：

- 测试环境。
- CPU。
- 内存。
- Python 版本。
- Node.js 版本。
- 数据库规模。
- 测试数据规模。
- 并发数。
- API P50。
- API P95。
- API P99。
- 平均响应时间。
- 最大内存占用。
- 数据库查询情况。
- 前端构建结果。

至少测试：

1. 普通 API。
2. Dashboard。
3. Report Center。
4. 大型 Diff。
5. Dependency Graph。
6. 大型报告。
7. 多 Agent 并发。
8. 多任务并发。
9. SSE 长连接。

性能目标根据实际硬件建立基线。

对于不达标项目必须记录优化前后数据。

不能只写“性能得到优化”。

---

# 22. 数据备份与恢复验收

建立：

docs/acceptance/Phase-15-recovery-test.md

测试：

1. SQLite 数据库备份。
2. SQLite 数据库恢复。
3. ChromaDB 数据恢复。
4. 报告文件恢复。
5. 任务历史恢复。
6. 报告历史恢复。
7. Evidence 关联恢复。
8. 恢复后业务 API 检查。
9. 恢复后前端页面检查。

明确：

- RPO：允许的数据丢失窗口。
- RTO：目标恢复时间。
- 备份周期。
- 备份文件校验。
- 恢复操作步骤。

RPO、RTO 必须结合本地项目实际情况制定，不得虚构已经达到的指标。

---

# 23. 数据库与业务审计

增加或完善关键操作审计。

记录：

- 审批申请。
- 审批通过。
- 审批拒绝。
- Patch 创建。
- Patch 应用。
- 测试执行。
- 报告生成。
- 报告下载。
- 项目删除。
- 关键配置修改。

审计记录必须具有：

- 操作类型。
- 操作时间。
- 操作主体（如果系统支持用户）。
- 关联资源。
- 操作结果。
- 必要的执行上下文。

不能记录密码和 API Key。

审计日志不允许普通业务操作随意修改。

---

# 24. 原始软件需求覆盖检查

对照最初的软件说明书，再次检查所有原始需求。

重点检查：

- Git 仓库管理。
- Commit 管理。
- Diff 分析。
- AST 分析。
- 依赖影响分析。
- 项目知识库。
- 文档导入。
- 向量检索。
- 多 Agent。
- DeepSeek。
- 风险评分。
- Evidence。
- 人工审批。
- 智能修复。
- 隔离测试。
- 独立测试计划。
- 独立测试报告。
- 修复验证。
- 异步任务。
- SSE。
- 报告管理。
- 数据可视化。

建立：

docs/acceptance/Phase-15-requirement-audit.md

每项必须记录：

- 原始需求。
- 当前实现。
- 实际代码位置。
- 测试用例。
- 测试证据。
- 当前状态。

对于尚未实现的原始需求，不得直接标记完成。

---

# 25. Phase 15 验收清单

## A. 架构与代码质量

AC-01 前十四期工程完整检查。

AC-02 后端模块依赖检查。

AC-03 前端组件依赖检查。

AC-04 重复代码检查。

AC-05 循环依赖检查。

AC-06 异步资源泄漏检查。

AC-07 异常处理检查。

AC-08 Ruff 检查通过。

AC-09 前端构建通过。

## B. 后端安全

AC-10 身份认证检查。

AC-11 权限校验检查。

AC-12 跨项目访问防护。

AC-13 Pydantic 输入校验。

AC-14 API 请求限制。

AC-15 CORS 配置检查。

AC-16 文件路径安全。

AC-17 任意文件下载防护。

AC-18 敏感信息脱敏。

AC-19 日志安全。

## C. Agent 安全

AC-20 Tool Registry 检查。

AC-21 Tool Arguments 验证。

AC-22 工具权限控制。

AC-23 Prompt Injection 防护测试。

AC-24 Agent 执行预算。

AC-25 Agent Checkpoint。

AC-26 Agent Resume。

AC-27 Human-in-the-loop。

AC-28 Agent 任务隔离。

AC-29 重复危险操作防护。

AC-30 模型异常恢复。

## D. Git 与代码执行

AC-31 Git 命令参数安全。

AC-32 subprocess 安全。

AC-33 Shell 注入测试。

AC-34 仓库路径校验。

AC-35 Commit 校验。

AC-36 Patch 路径安全。

AC-37 Patch Hash 验证。

AC-38 Sandbox 隔离边界检查。

AC-39 未授权代码执行拦截。

AC-40 测试命令超时限制。

AC-41 测试输出限制。

## E. 数据库与存储

AC-42 SQLite 连接管理。

AC-43 SQLAlchemy Session 管理。

AC-44 事务一致性。

AC-45 Alembic Migration。

AC-46 历史数据完整性。

AC-47 ChromaDB 一致性。

AC-48 报告文件完整性。

AC-49 数据库备份。

AC-50 数据库恢复。

AC-51 历史资源关联检查。

## F. 任务与 SSE

AC-52 任务状态机。

AC-53 任务幂等。

AC-54 并发控制。

AC-55 任务取消。

AC-56 任务异常处理。

AC-57 SSE 断线重连。

AC-58 SSE 事件顺序。

AC-59 SSE 权限检查。

AC-60 任务恢复策略。

AC-61 重复任务防护。

## G. 性能

AC-62 API 性能基线。

AC-63 Dashboard 性能。

AC-64 Report Center 性能。

AC-65 数据库查询优化。

AC-66 N+1 查询检查。

AC-67 Agent 并发测试。

AC-68 任务并发测试。

AC-69 大型 Diff 测试。

AC-70 大型 Graph 测试。

AC-71 前端资源释放。

## H. 前端质量

AC-72 Vue 生命周期检查。

AC-73 Pinia 状态隔离。

AC-74 SSE 客户端清理。

AC-75 ECharts 实例销毁。

AC-76 请求取消。

AC-77 过期响应保护。

AC-78 HTML 安全渲染。

AC-79 Loading State。

AC-80 Empty State。

AC-81 Error State。

AC-82 页面上下文保持。

## I. 业务集成

AC-83 Git → AST → Dependency。

AC-84 Diff → Agent → Evidence。

AC-85 Agent → Risk Engine。

AC-86 Risk → Approval。

AC-87 Test Plan → Test Execution。

AC-88 Remediation → Sandbox。

AC-89 Sandbox → Verification。

AC-90 Task → SSE。

AC-91 Business Result → Report。

AC-92 Report → Export。

AC-93 Dashboard → Real Data。

AC-94 完整业务端到端流程。

## J. 最终质量

AC-95 前十四期回归测试。

AC-96 自动化测试报告。

AC-97 安全测试报告。

AC-98 性能测试报告。

AC-99 数据恢复测试报告。

AC-100 原始需求覆盖审计。

AC-101 系统健康检查。

AC-102 环境变量文档。

AC-103 日志和审计文档。

AC-104 README 更新。

AC-105 Phase-15-summary.md。

验收状态统一：

- PASS。
- FAIL。
- BLOCKED。
- NOT RUN。

所有 PASS 必须有真实测试证据。

---

# 26. 文档交付

新增：

docs/
├── architecture/
│   ├── system-integration-review.md
│   ├── security-hardening-design.md
│   ├── performance-optimization-design.md
│   └── reliability-design.md
│
├── development/
│   ├── Phase-15.md
│   └── Phase-15-implementation-plan.md
│
├── operations/
│   ├── environment-configuration.md
│   ├── backup-and-recovery.md
│   ├── logging-and-monitoring.md
│   └── troubleshooting.md
│
└── acceptance/
    ├── Phase-15-summary.md
    ├── Phase-15-performance-report.md
    ├── Phase-15-recovery-test.md
    ├── Phase-15-requirement-audit.md
    └── Phase-15-security-report.md

更新：

- README.md。
- AGENTS.md（如果需要）。
- 系统架构文档。
- API 文档。
- 数据库设计文档。
- Agent Workflow 文档。
- Sandbox 文档。
- Task Management 文档。
- SSE 文档。
- Report 文档。

---

# 27. Codex 最终执行指令

现在开始 AgentGuard Phase 15 的真实工程开发。

按照以下批次执行：

Batch 15-A：全系统代码审查与架构质量检查。

Batch 15-B：后端安全加固。

Batch 15-C：AI Agent 与 Tool Calling 安全。

Batch 15-D：Git 和代码执行安全。

Batch 15-E：数据库与数据一致性。

Batch 15-F：异步任务与 SSE 稳定性。

Batch 15-G：API 与数据库性能优化。

Batch 15-H：AI Agent 稳定性与性能优化。

Batch 15-I：前端性能与交互质量优化。

Batch 15-J：完整业务流程端到端测试。

Batch 15-K：故障注入、异常恢复与回归测试。

Batch 15-L：最终质量验收与文档交付。

开发过程中遵守：

1. 先检查真实代码，再制定修改方案。
2. 不推翻前十四期整体架构。
3. 不重写已经稳定的业务模块。
4. 不删除历史数据库数据。
5. 不创建 .env 和 .env.example。
6. 不擅自修改系统环境变量。
7. 不硬编码 API Key。
8. 不伪造测试结果。
9. 不伪造性能指标。
10. 不将普通临时目录描述为安全沙箱。
11. 不允许不可信代码直接在宿主机执行。
12. 不允许模型绕过人工审批。
13. 不允许模型直接执行任意 Shell 命令。
14. 不允许跨项目访问数据。
15. 不允许未经授权下载报告。
16. 不允许破坏历史报告。
17. 不允许删除失败测试来提高通过率。
18. 不允许只创建接口占位。
19. 不允许只修改前端界面而不完成真实联调。
20. 不允许擅自 Git Commit 或 Push。

发现历史问题时：

- 能安全修复的直接修复。
- 无法安全修复的记录。
- 涉及核心架构的大型问题说明原因。
- 可能造成数据丢失的操作必须先备份。
- 无法完成的项目标记 BLOCKED。

每个批次完成后运行相关测试。

所有批次结束后执行完整回归测试。

最终生成：

docs/acceptance/Phase-15-summary.md

并明确列出 AC-01 至 AC-105 的实际验收状态。

Phase 15 完成后停止开发，不得提前进入 Phase 16。

---

# 28. 最终交付目标

Phase 15 完成后，AgentGuard 应当达到以下目标：

- 前后端所有核心模块能够正常协作。
- 所有核心 API 能够稳定运行。
- 多 Agent 工作流能够正常执行和恢复。
- Tool Calling 具有明确权限边界。
- RAG 知识库数据可靠。
- Git 和代码分析安全。
- 不可信代码不会被直接放到宿主机执行。
- 审批体系无法被前端绕过。
- 测试执行结果真实可靠。
- 报告数据与原始业务数据一致。
- 数据库具备备份和恢复能力。
- 异步任务状态可靠。
- SSE 断线后能够恢复状态。
- Dashboard 数据真实。
- 前端没有明显资源泄漏。
- 系统具备统一日志和健康检查。
- 历史阶段功能通过回归测试。
- 原始软件需求覆盖情况清晰。
- 所有已知问题有明确记录。

最终交付一份完整、真实、可验证的 AgentGuard V1.0 系统质量验收报告。

现在正式执行 Phase 15。