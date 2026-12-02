# AgentGuard V1.0 — Phase 16 最终产品化交付开发任务书

**项目名称：** AgentGuard  
**开发阶段：** Phase 16  
**阶段名称：** Production Readiness & Final Delivery  
**阶段性质：** 最终开发阶段  
**前置阶段：** Phase 01～Phase 15  
**开发环境：** Windows  
**后端：** Python 3.11+、FastAPI、SQLAlchemy  
**AI Agent：** LangChain 1.x、LangGraph、DeepSeek API  
**向量数据库：** ChromaDB  
**前端：** Vue 3、JavaScript、Vite、Pinia、Element Plus、ECharts  
**业务数据库：** SQLite  
**测试：** pytest、Ruff、项目已有前端测试框架  

**最终目标：** 将 AgentGuard 从已经完成主要业务功能的开发项目，完善为具备完整部署、初始化、运行、维护、升级、数据备份、文档和版本发布能力的 V1.0 软件产品。

---

# 1. 项目背景

AgentGuard 是一个基于 AI Agent 的代码变更安全分析与智能风险治理平台。

系统通过 Git 代码变更分析、AST 静态分析、依赖关系分析、RAG 知识库和多 Agent 协作，对代码变更进行风险评估，并提供人工审批、智能修复、隔离测试和修复验证能力。

前十五期已经建设了系统的主要业务功能。

Phase 16 不再引入大型新业务模块。

本期主要解决软件项目从开发状态转向正式交付状态所需要的工程问题。

重点包括：

1. 项目结构规范化。
2. 系统配置规范化。
3. Windows 一键启动。
4. 系统初始化。
5. 数据目录管理。
6. 数据备份与恢复。
7. 用户操作手册。
8. 开发者文档。
9. 运维文档。
10. 版本管理。
11. 软件发布。
12. 最终产品验收。

注意：

必须先检查当前真实工程，不能假设前十五期的所有功能均已完成。

如果 Phase 15 存在 BLOCKED 或 FAIL 项目，应先评估其是否影响最终交付，并在最终验收报告中明确记录。

---

# 2. Batch 16-A：项目最终架构审查与交付准备

## 2.1 完整检查项目目录

检查整个项目：

- backend/
- fronted/
- docs/
- scripts/
- tests/
- data/
- reports/
- logs/
- 其他现有目录。

以上是需要检查的目录类别，不要求机械地全部创建。

根据实际工程确定最终目录结构。

## 2.2 检查后端

检查：

- FastAPI 入口。
- Router 注册。
- Service。
- Repository。
- SQLAlchemy Model。
- Pydantic Schema。
- 数据库初始化。
- Alembic Migration。
- Agent Workflow。
- Tool Registry。
- RAG Service。
- Git Service。
- AST Analyzer。
- Dependency Analyzer。
- Risk Engine。
- Approval Service。
- Remediation Service。
- Sandbox。
- Test Execution。
- Task Manager。
- SSE。
- Report Service。
- Health Check。

确保各模块具有清晰的职责。

## 2.3 检查前端

检查：

- Vue 3 入口。
- Vue Router。
- Pinia。
- Axios。
- Element Plus。
- ECharts。
- SSE 客户端。
- Dashboard。
- Project Management。
- Comparison。
- Agent Workflow。
- Risk Report。
- Evidence。
- Approval。
- Remediation。
- Test Plan。
- Test Execution。
- Report Center。
- System Settings。

检查所有路由是否可访问，所有主要页面是否具有真实数据来源。

## 2.4 检查 Phase 15 验收结果

读取：

- docs/acceptance/Phase-15-summary.md
- docs/acceptance/Phase-15-security-report.md
- docs/acceptance/Phase-15-performance-report.md
- docs/acceptance/Phase-15-recovery-test.md
- docs/acceptance/Phase-15-requirement-audit.md

文件不存在时，以实际工程为准，记录缺失，不得自行伪造报告。

## 2.5 建立最终交付检查报告

新增：

docs/development/Phase-16-implementation-plan.md

记录：

- 项目当前结构。
- 技术栈。
- 启动方式。
- 配置项。
- 数据存储位置。
- 依赖服务。
- 核心业务功能。
- 测试执行方式。
- 部署风险。
- 历史遗留问题。
- 最终交付实施计划。

完成检查后直接开始后续开发。

---

# 3. Batch 16-B：系统配置与环境管理完善

## 3.1 配置管理原则

所有环境配置继续使用 Windows 系统环境变量。

明确禁止：

- 创建 .env。
- 创建 .env.example。
- 将 API Key 写入源码。
- 将敏感配置写入 Git。
- 擅自修改用户系统环境变量。

配置统一由后端配置模块读取。

## 3.2 配置项统一管理

整理所有环境变量。

至少检查以下配置类别：

### 基础运行配置

- APP_NAME
- APP_VERSION
- APP_ENV
- APP_HOST
- APP_PORT
- APP_DEBUG
- APP_LOG_LEVEL

以上名称仅为建议，优先保留当前项目已经使用的命名。

### 数据存储配置

- SQLite 数据库路径。
- ChromaDB 持久化目录。
- 报告存储目录。
- 临时文件目录。
- 日志目录。
- Git 工作区目录。

### AI 模型配置

- DEEPSEEK_API_KEY
- DEEPSEEK_BASE_URL
- DEEPSEEK_MODEL
- 模型请求超时。
- 最大重试次数。
- 最大并发请求数。

### Agent 配置

- 最大工作流执行时间。
- 最大节点执行次数。
- 最大工具调用次数。
- 最大重试次数。
- 最大并发任务数。

### 测试执行配置

- Sandbox 工作目录。
- 测试执行超时。
- 测试输出限制。
- 允许执行的测试类型。
- 测试资源限制。

## 3.3 配置校验

启动时检查：

1. 必需配置是否存在。
2. 配置类型是否正确。
3. 路径是否有效。
4. 目录是否可写。
5. 配置值是否超出允许范围。
6. 模型 API 是否配置。
7. 数据库路径是否可用。

对于非必需的模型配置：

允许系统在没有 DeepSeek API Key 的情况下启动。

但必须明确显示 AI 功能不可用或处于降级状态。

不得将模型调用失败伪装为成功。

## 3.4 配置说明文档

更新：

docs/operations/environment-configuration.md

每项配置记录：

- 名称。
- 用途。
- 类型。
- 是否必填。
- 默认值。
- 是否敏感。
- 适用模块。
- 配置方法。
- 错误表现。

## 3.5 前端配置

前端 API 地址应使用现有 Vite 配置方式。

明确区分：

- 开发环境 API 地址。
- 正式运行 API 地址。

不得将 DeepSeek API Key 暴露到浏览器。

---

# 4. Batch 16-C：Windows 部署与启动体系

这是本期重点。

需要让用户在 Windows 环境下能够方便地启动和管理整个 AgentGuard。

## 4.1 统一启动脚本

建立：

scripts/
├── start.ps1
├── stop.ps1
├── status.ps1
├── check-environment.ps1
└── restart.ps1

根据现有目录结构调整脚本位置。

## 4.2 check-environment.ps1

负责检查：

- Python 是否安装。
- Python 版本是否满足要求。
- Node.js 是否安装。
- npm 是否可用。
- Git 是否安装。
- 后端依赖是否完整。
- 前端依赖是否完整。
- 后端配置是否有效。
- 数据目录是否可写。
- 必要环境变量是否存在。

检查失败时给出具体解决建议。

不能自动修改用户系统环境变量。

## 4.3 start.ps1

实现统一启动：

1. 检查运行环境。
2. 检查必要目录。
3. 检查后端虚拟环境。
4. 检查 Python 依赖。
5. 检查前端依赖。
6. 检查数据库初始化状态。
7. 检查 ChromaDB 初始化状态。
8. 执行必要的数据库 Migration。
9. 启动 FastAPI。
10. 启动 Vue 前端或对应正式运行服务。
11. 输出服务地址。
12. 输出 Swagger 地址。
13. 输出运行状态。

必须支持明确的启动模式。

开发模式：

- FastAPI 开发服务器。
- Vite 开发服务器。

正式本地运行模式：

- 前端生产构建。
- 后端提供 API。
- 根据项目现有部署架构决定静态文件托管方式。

不能让正式运行模式依赖 Vite 开发服务器。

## 4.4 stop.ps1

实现安全停止：

- 识别当前项目启动的进程。
- 不误杀其他 Python 或 Node.js 进程。
- 停止前端进程。
- 停止后端进程。
- 等待资源释放。
- 处理无法正常退出的情况。
- 清理本项目临时 PID 文件。

不得通过进程名称直接结束所有 Python 或 Node.js 进程。

## 4.5 status.ps1

输出：

- 后端运行状态。
- 前端运行状态。
- API 健康状态。
- SQLite 状态。
- ChromaDB 状态。
- 模型配置状态。
- 运行 PID。
- 服务地址。

## 4.6 restart.ps1

实现安全重启：

1. 检查当前服务。
2. 安全停止。
3. 等待资源释放。
4. 检查服务状态。
5. 重新启动。
6. 检查 API 是否正常。

## 4.7 启动入口

提供一个清晰的启动说明。

例如：

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\start.ps1
```

实际执行方式应根据最终脚本参数确定。

所有脚本必须支持 Windows PowerShell，正确处理中文路径和空格路径。

---

# 5. Batch 16-D：系统初始化与数据管理

## 5.1 首次启动初始化

建立或完善统一初始化流程。

初始化包括：

- 配置检查。
- 目录创建。
- 数据库创建。
- 数据库 Migration。
- ChromaDB 初始化。
- 必要系统数据初始化。
- 报告目录初始化。
- 日志目录初始化。
- 系统版本记录。

要求：

重复启动不能重复创建系统初始数据。

初始化必须具有幂等性。

## 5.2 数据目录规范

根据实际项目确定持久化目录。

建议分类：

data/
├── database/
├── chroma/
├── workspace/
├── backups/
└── metadata/

reports/
logs/
temp/

如果用户已经配置独立存储目录，应继续尊重用户配置。

不能将数据库、ChromaDB 和报告直接放在容易被 Git 提交的位置。

## 5.3 系统数据检查

增加系统数据完整性检查：

- SQLite 文件是否存在。
- 数据库 Migration 是否完成。
- ChromaDB 是否能够打开。
- 报告目录是否可读写。
- 历史报告是否存在。
- 任务记录是否完整。
- Evidence 关联是否有效。

检查失败时提供可读错误信息。

## 5.4 数据备份

实现或完善备份管理：

- SQLite 一致性备份。
- ChromaDB 备份。
- 报告文件备份。
- 关键配置说明备份。
- 备份时间。
- 备份版本。
- 文件 Hash。
- 备份校验。

备份应支持完整备份和必要的增量策略，但不要为了复杂度强制引入备份系统。

## 5.5 数据恢复

提供恢复脚本：

scripts/backup.ps1
scripts/restore.ps1

恢复流程：

1. 检查备份文件。
2. 校验备份完整性。
3. 检查目标数据目录。
4. 创建当前数据保护副本。
5. 执行恢复。
6. 检查数据库。
7. 检查 ChromaDB。
8. 检查报告文件。
9. 启动健康检查。
10. 输出恢复结果。

恢复失败时应能够恢复到操作前的数据状态。

不能直接覆盖唯一的数据副本。

## 5.6 数据清理

增加受控的数据清理机制。

清理对象：

- 临时文件。
- 过期日志。
- 无用缓存。
- 已确认可以清理的临时执行目录。

必须保护：

- SQLite 数据库。
- ChromaDB。
- 历史报告。
- 审批记录。
- 测试结果。
- Evidence。
- 用户项目文件。

不得自动删除业务历史记录。

---

# 6. Batch 16-E：用户操作界面与产品体验完善

## 6.1 系统首页

检查 Dashboard。

应能够清晰展示：

- 项目数量。
- Comparison 数量。
- 分析任务数量。
- 风险统计。
- 待审批任务。
- 测试执行统计。
- 修复验证统计。
- 最近报告。
- 最近活动。

所有数据必须来自真实业务数据。

没有数据时显示 Empty State。

## 6.2 系统状态页面

完善系统状态展示。

建议包含：

- Backend 状态。
- Database 状态。
- ChromaDB 状态。
- DeepSeek API 配置状态。
- Agent 状态。
- Task Manager 状态。
- Report Storage 状态。
- Sandbox 状态。

注意：

不要只通过前端显示绿色状态。

状态必须来自后端健康检查接口。

## 6.3 操作反馈

统一：

- Loading。
- Success。
- Warning。
- Error。
- Empty。
- Disabled。
- Pending。

所有高风险操作必须有明确确认。

例如：

- 项目删除。
- Patch 应用。
- 测试执行。
- 修复执行。
- 数据恢复。
- 数据清理。

## 6.4 系统设置页面

如果项目已有设置页面，完善现有页面。

建议展示：

- 系统版本。
- Python 版本。
- Node.js 版本。
- 模型配置状态。
- 数据存储路径。
- 报告目录。
- 日志目录。
- 系统运行状态。

敏感配置只展示脱敏状态，不返回完整 API Key。

## 6.5 用户体验检查

检查：

- 页面跳转。
- 页面刷新。
- 数据加载。
- 空数据。
- 异常请求。
- 长任务进度。
- SSE 断线恢复。
- 表格分页。
- 图表展示。
- 报告下载。
- 中文显示。
- Windows 浏览器兼容性。

---

# 7. Batch 16-F：用户手册与完整技术文档

本批次需要建立完整的软件文档体系。

## 7.1 用户手册

新增：

docs/user-guide/

包含：

### 01-introduction.md

项目介绍、适用场景、核心能力。

### 02-installation.md

Windows 环境准备、依赖安装、环境变量配置。

### 03-first-start.md

首次启动、初始化、系统健康检查。

### 04-project-management.md

Git 项目注册、项目管理。

### 05-code-analysis.md

Commit 选择、Diff 分析、AST 分析、依赖影响分析。

### 06-ai-agent-analysis.md

Agent 分析、工作流、Evidence、RAG。

### 07-risk-management.md

风险评分、风险报告、风险治理。

### 08-approval.md

人工审批、审批记录、权限控制。

### 09-remediation.md

修复计划、Patch、修复验证。

### 10-test-execution.md

测试计划、测试执行、测试结果。

### 11-report-management.md

报告查看、导出、历史版本。

### 12-system-settings.md

系统状态、环境变量、存储路径。

### 13-troubleshooting.md

常见错误与解决方法。

所有文档必须与真实界面和真实功能一致。

不存在的功能不能写进用户手册。

## 7.2 开发者文档

新增：

docs/developer-guide/

包含：

- architecture.md
- backend-structure.md
- frontend-structure.md
- database-design.md
- api-design.md
- agent-architecture.md
- langgraph-workflow.md
- tool-registry.md
- rag-architecture.md
- git-analysis.md
- ast-analysis.md
- dependency-analysis.md
- risk-engine.md
- sandbox-architecture.md
- task-management.md
- sse-design.md
- report-system.md
- testing-guide.md

记录真实实现和关键代码入口。

## 7.3 运维文档

新增：

docs/operations/

包含：

- deployment.md
- startup-and-shutdown.md
- environment-configuration.md
- backup-and-recovery.md
- logging-and-monitoring.md
- upgrade-guide.md
- troubleshooting.md
- security-notice.md

## 7.4 API 文档

确保：

- Swagger UI 正常。
- OpenAPI Schema 正常。
- API 路径一致。
- 请求参数完整。
- 响应结构准确。
- 错误码说明完整。

API 文档必须与实际 FastAPI Router 一致。

## 7.5 文档入口

更新根目录 README.md。

README 应包括：

1. 项目名称。
2. 项目介绍。
3. 核心功能。
4. 技术架构。
5. 系统架构图。
6. 项目目录结构。
7. 环境要求。
8. 安装步骤。
9. 环境变量配置。
10. 启动方式。
11. 核心业务流程。
12. 测试方法。
13. 文档导航。
14. 安全注意事项。
15. 当前版本与已知限制。

README 不应只是技术栈列表。

---

# 8. Batch 16-G：版本管理与发布工程化

## 8.1 版本号

建立统一版本管理。

当前正式目标版本：

AgentGuard 1.0.0

采用语义化版本：

MAJOR.MINOR.PATCH

版本信息应在后端和前端保持一致。

避免多个文件手工维护相互冲突的版本号。

## 8.2 Git 版本管理

检查：

- .gitignore。
- Git 工作区。
- 敏感文件。
- 测试数据。
- 日志文件。
- 数据库文件。
- 临时文件。
- ChromaDB 数据目录。
- 前端构建产物。

确保以下内容不会被误提交：

- API Key。
- 数据库真实数据。
- 私有 Git 仓库数据。
- 用户代码。
- 本地报告。
- 运行日志。
- 临时文件。
- 个人环境配置。

保留必要的示例文件和文档。

不得为了清理仓库直接删除用户已有业务数据。

## 8.3 依赖管理

后端：

- 检查 requirements 文件或项目现有依赖声明。
- 确认关键依赖版本。
- 检查不兼容依赖。
- 检查未使用依赖。
- 记录 Python 版本要求。

前端：

- 检查 package.json。
- 检查 package-lock.json。
- 确保依赖版本可复现。
- 检查生产构建。

不能在没有兼容性测试的情况下批量升级核心依赖。

## 8.4 版本发布产物

建立正式发布目录或构建输出目录。

建议：

release/
├── AgentGuard-v1.0.0/
│   ├── README.md
│   ├── docs/
│   ├── backend/
│   ├── fronted/
│   ├── scripts/
│   └── VERSION

具体目录以实际发布方式为准。

不要把以下内容打包进去：

- .venv。
- node_modules。
- 本地数据库。
- API Key。
- 用户仓库。
- 个人日志。
- 临时文件。

发布包应包含安装和运行所需的源码、锁定依赖信息及必要脚本。

## 8.5 发布说明

新增：

docs/releases/CHANGELOG.md

docs/releases/v1.0.0.md

记录：

- 版本号。
- 发布日期。
- 核心功能。
- 新增能力。
- 修复内容。
- 兼容性要求。
- 环境要求。
- 已知限制。
- 升级注意事项。

日期以实际发布时为准。

## 8.6 GitHub 发布准备

如果项目已经托管 GitHub：

检查：

- README。
- .gitignore。
- LICENSE（必须根据实际授权选择，不得擅自指定）。
- Release Notes。
- Tag。
- 发布文件。

不得自动 Git Push 或创建公开 Release。

所有正式发布操作保留给用户确认。

---

# 9. Batch 16-H：系统安装、升级与故障恢复测试

## 9.1 全新环境安装测试

在独立测试目录模拟首次安装。

检查：

1. Python 环境。
2. Node.js 环境。
3. Git 环境。
4. 后端依赖安装。
5. 前端依赖安装。
6. 环境变量读取。
7. 数据目录初始化。
8. SQLite 创建。
9. ChromaDB 初始化。
10. 前后端启动。
11. 健康检查。
12. Dashboard 加载。

不得使用现有开发环境中偶然存在的依赖掩盖安装脚本问题。

## 9.2 正常运行测试

测试：

- 启动。
- 停止。
- 重启。
- 服务异常退出。
- 端口被占用。
- 目录不存在。
- 模型未配置。
- ChromaDB 无法访问。
- 数据库损坏。
- 日志目录无权限。

## 9.3 升级测试

模拟：

AgentGuard 旧版本 → AgentGuard 1.0.0。

检查：

- 数据库 Migration。
- 历史数据。
- 历史报告。
- ChromaDB。
- 环境变量。
- 旧配置兼容性。
- 前端 API 兼容性。

升级之前必须备份。

不得假设所有历史数据库都可以无条件升级。

## 9.4 故障恢复

模拟：

- 后端异常关闭。
- 前端异常关闭。
- SQLite 写入异常。
- ChromaDB 数据不可用。
- 报告写入失败。
- Agent 执行中断。
- 测试执行中断。
- SSE 中断。

验证系统是否能够安全恢复。

## 9.5 最终安全检查

确认：

- 没有硬编码 API Key。
- 没有提交敏感数据。
- 没有任意 Shell 执行入口。
- 没有未经授权的 Patch 执行。
- 没有越权文件访问。
- 没有绕过审批的危险操作。
- 没有伪造 Sandbox 隔离能力。
- 没有前端暴露模型密钥。

---

# 10. Batch 16-I：最终端到端验收

使用独立测试项目完成一次完整业务流程。

## 测试流程一：项目管理

1. 注册 Git 项目。
2. 获取项目基础信息。
3. 获取 Commit。
4. 查看项目 Dashboard。

## 测试流程二：代码变更分析

1. 选择 Base Commit。
2. 选择 Target Commit。
3. 创建 Comparison。
4. 获取 Diff。
5. 执行 AST 分析。
6. 构建依赖图。
7. 查看分析结果。

## 测试流程三：AI Agent

1. 创建分析任务。
2. 启动 LangGraph。
3. 调用相关 Agent。
4. 调用授权 Tool。
5. 执行 RAG。
6. DeepSeek 生成结构化结果。
7. 收集 Evidence。
8. 执行 Risk Engine。
9. 查看风险报告。

## 测试流程四：审批与修复

1. 创建审批。
2. 人工审批。
3. 创建修复计划。
4. 生成 Patch。
5. 检查 Patch。
6. 在可信隔离环境内执行修复。
7. 执行测试。
8. 重新分析代码。
9. 生成验证报告。

如果隔离执行环境不可用，必须标记 BLOCKED，不得直接在宿主机执行不可信代码。

## 测试流程五：测试管理

1. 创建独立测试计划。
2. 生成测试用例。
3. 执行授权测试。
4. 收集测试结果。
5. 查看失败日志。
6. 生成测试报告。

## 测试流程六：统一报告

1. 查看 Report Center。
2. 查看历史报告。
3. 查看综合报告。
4. 导出 JSON。
5. 导出 Markdown。
6. 导出 HTML。
7. 验证报告完整性。

## 测试流程七：部署管理

1. 停止系统。
2. 重新启动系统。
3. 检查服务状态。
4. 检查数据库。
5. 检查 ChromaDB。
6. 检查任务历史。
7. 检查报告历史。

## 测试流程八：备份恢复

1. 创建完整备份。
2. 验证备份。
3. 使用独立测试目录恢复。
4. 检查业务数据。
5. 检查向量数据。
6. 检查报告文件。
7. 验证主要业务接口。

所有流程必须有实际测试证据。

---

# 11. Batch 16-J：最终质量验收与正式交付

建立：

docs/acceptance/Phase-16-summary.md

## 11.1 最终验收清单

### A. 项目结构

AC-01 项目目录规范。

AC-02 前后端职责清晰。

AC-03 文档目录完整。

AC-04 测试目录完整。

AC-05 Git 忽略规则正确。

### B. 配置管理

AC-06 环境变量统一管理。

AC-07 无 .env 配置依赖。

AC-08 无硬编码 API Key。

AC-09 配置类型校验。

AC-10 配置缺失时错误提示清晰。

AC-11 模型未配置时支持合理降级。

### C. Windows 部署

AC-12 环境检查脚本。

AC-13 统一启动脚本。

AC-14 安全停止脚本。

AC-15 服务状态脚本。

AC-16 重启脚本。

AC-17 首次初始化。

AC-18 正式运行模式。

AC-19 端口占用处理。

AC-20 进程管理安全。

### D. 数据管理

AC-21 SQLite 初始化。

AC-22 ChromaDB 初始化。

AC-23 目录初始化。

AC-24 数据一致性检查。

AC-25 数据库备份。

AC-26 ChromaDB 备份。

AC-27 报告文件备份。

AC-28 数据恢复。

AC-29 恢复失败保护。

AC-30 数据清理保护。

### E. 产品体验

AC-31 Dashboard 正常。

AC-32 项目管理正常。

AC-33 代码分析正常。

AC-34 Agent Workflow 正常。

AC-35 风险分析正常。

AC-36 审批正常。

AC-37 修复验证正常。

AC-38 独立测试管理正常。

AC-39 Report Center 正常。

AC-40 系统状态展示正常。

AC-41 Loading、Empty、Error 状态完善。

AC-42 页面刷新和上下文保持。

### F. 文档

AC-43 README 完整。

AC-44 用户手册完整。

AC-45 开发者文档完整。

AC-46 运维文档完整。

AC-47 API 文档完整。

AC-48 环境变量文档完整。

AC-49 备份恢复文档完整。

AC-50 故障排查文档完整。

### G. 版本发布

AC-51 版本号统一。

AC-52 后端依赖可复现。

AC-53 前端依赖可复现。

AC-54 Release Notes 完整。

AC-55 CHANGELOG 完整。

AC-56 发布目录规范。

AC-57 发布包不含敏感信息。

AC-58 发布包不含本地用户数据。

### H. 系统质量

AC-59 后端自动化测试通过。

AC-60 前端生产构建通过。

AC-61 Ruff 检查通过。

AC-62 pip check 通过。

AC-63 端到端流程测试。

AC-64 安装测试。

AC-65 升级测试。

AC-66 备份恢复测试。

AC-67 安全回归测试。

AC-68 历史功能回归测试。

### I. 最终交付

AC-69 AgentGuard V1.0 正式版本信息。

AC-70 完整项目文档交付。

AC-71 Windows 部署脚本交付。

AC-72 数据备份恢复工具交付。

AC-73 最终验收报告交付。

AC-74 已知问题和限制清单交付。

AC-75 最终发布包构建成功。

## 11.2 验收状态

所有验收项目使用：

- PASS。
- FAIL。
- BLOCKED。
- NOT RUN。

必须附带实际证据。

不得把没有执行的测试标记为 PASS。

---

# 12. 最终文档目录

最终建议形成以下文档结构：

docs/
├── user-guide/
│   ├── 01-introduction.md
│   ├── 02-installation.md
│   ├── 03-first-start.md
│   ├── 04-project-management.md
│   ├── 05-code-analysis.md
│   ├── 06-ai-agent-analysis.md
│   ├── 07-risk-management.md
│   ├── 08-approval.md
│   ├── 09-remediation.md
│   ├── 10-test-execution.md
│   ├── 11-report-management.md
│   ├── 12-system-settings.md
│   └── 13-troubleshooting.md
│
├── developer-guide/
│   ├── architecture.md
│   ├── backend-structure.md
│   ├── frontend-structure.md
│   ├── database-design.md
│   ├── api-design.md
│   ├── agent-architecture.md
│   ├── langgraph-workflow.md
│   ├── rag-architecture.md
│   ├── sandbox-architecture.md
│   ├── task-management.md
│   └── testing-guide.md
│
├── operations/
│   ├── deployment.md
│   ├── startup-and-shutdown.md
│   ├── environment-configuration.md
│   ├── backup-and-recovery.md
│   ├── logging-and-monitoring.md
│   ├── upgrade-guide.md
│   ├── troubleshooting.md
│   └── security-notice.md
│
├── releases/
│   ├── CHANGELOG.md
│   └── v1.0.0.md
│
├── development/
│   └── Phase-16-implementation-plan.md
│
└── acceptance/
    └── Phase-16-summary.md

实际目录应与已有文档合并，避免重复创建相同内容。

---

# 13. Codex 最终执行指令

现在开始 AgentGuard Phase 16 最终开发。

严格按照以下顺序：

1. Batch 16-A：项目最终架构审查。
2. Batch 16-B：系统配置与环境管理。
3. Batch 16-C：Windows 部署与启动体系。
4. Batch 16-D：系统初始化与数据管理。
5. Batch 16-E：用户界面与产品体验完善。
6. Batch 16-F：用户手册与技术文档。
7. Batch 16-G：版本管理与发布工程化。
8. Batch 16-H：安装、升级和故障恢复测试。
9. Batch 16-I：最终端到端验收。
10. Batch 16-J：最终质量验收与交付。

开发要求：

1. 先阅读现有工程，再修改代码。
2. 严格沿用前十五期架构。
3. 不随意引入新技术。
4. 不重写已经稳定的核心模块。
5. 不删除用户现有数据。
6. 不创建 .env 和 .env.example。
7. 不修改用户系统环境变量。
8. 不硬编码 API Key。
9. 不将模型密钥暴露给前端。
10. 不自动执行 Git Push。
11. 不自动创建公开 Release。
12. 不伪造测试结果。
13. 不伪造安装结果。
14. 不伪造备份恢复结果。
15. 不将临时目录描述为安全沙箱。
16. 不允许不可信代码直接在宿主机执行。
17. 不删除历史测试来提高通过率。
18. 不为了产品化而引入没有必要的复杂架构。
19. 所有脚本必须考虑 Windows 路径和进程管理。
20. 所有发布产物必须经过敏感信息检查。

每个批次完成后：

- 运行对应测试。
- 记录修改文件。
- 记录测试结果。
- 记录遗留问题。
- 更新开发文档。

如果发现前十五期遗留问题：

- 能够安全修复的直接修复。
- 可能造成数据丢失的操作必须先备份。
- 涉及架构调整的记录原因。
- 暂时无法解决的标记 BLOCKED。
- 不得隐藏历史问题。

最终生成：

docs/acceptance/Phase-16-summary.md

必须完整记录 AC-01 至 AC-75 的实际验收结果。

完成后停止开发，不再自动进入新的开发阶段。

---

# 14. 最终交付标准

Phase 16 完成后，AgentGuard 应具备：

1. 完整的前后端工程。
2. 规范的项目目录。
3. 完整的环境变量配置说明。
4. Windows 一键启动脚本。
5. Windows 安全停止脚本。
6. 系统运行状态检查。
7. 首次初始化机制。
8. SQLite 和 ChromaDB 数据管理。
9. 数据备份与恢复。
10. 完整的用户操作手册。
11. 完整的开发者文档。
12. 完整的运维文档。
13. 统一的软件版本号。
14. 可复现的依赖安装方式。
15. 正式发布说明。
16. 完整的端到端验收记录。
17. 已知问题清单。
18. AgentGuard V1.0 最终发布包。

最终目标：

让 AgentGuard 成为一个能够独立安装、启动、使用、维护、备份、恢复和升级的软件项目，而不是只能在开发者自己的 IDE 中运行的代码工程。

Phase 16 完成后，AgentGuard V1.0 开发正式结束。