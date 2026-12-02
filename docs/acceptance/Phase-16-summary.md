# AgentGuard 1.0.0 最终交付验收

验收日期为 2026-12-02。75 项合计 **73 PASS、1 BLOCKED、1 NOT RUN**。本次交付为 Windows 本地使用的源码发布包。

## 交付内容

- Windows 预检、正式及开发启动、状态、优雅停止、重启和过期启动日志清理。正式模式从同一 FastAPI 地址提供 Vue 生产构建、API 与 SSE。每次生产启动独立保存构建产物，开发构建可以并行运行。旧开发入口继续可用。
- 系统状态页显示版本、SQLite、Chroma、队列、报告存储、模型配置、Agent 和静态验证边界。
- 组合备份包含 SQLite、Chroma、报告文件及可用检查点。恢复核对清单、摘要、迁移版本与数据完整性，分配到新路径。
- 交付 Python 3.11 Windows 固定版本清单、npm 锁、安装手册、运维文档和本地发行 ZIP。程序使用系统环境变量，锁文件记录的 python-dotenv 是第三方包的传递依赖。

## 实测

| 检查 | 结果 |
| --- | --- |
| 全量后端 pytest 与覆盖率 | 158 通过，87% |
| 前端 Vitest、生产构建 | 58 通过，Vite 生产构建成功 |
| Ruff、pip check | 通过，独立新虚拟环境也通过 pip check |
| 重新安装 | 新目录解包，安装 Python 固定版本并执行 npm ci。通过正式构建、首次迁移、健康探测与停止 |
| PowerShell 生命周期 | 含中文与空格路径、正式和开发模式、端口冲突、重启、停机与 PID 校验通过 |
| 升级 | 0011_tasks → 0012_reports，已有项目保留，quick_check 与 Alembic check 通过 |
| HTTP 与 Edge | 真实登记 Git，执行 Git → AST → 依赖分析，生成测试计划与报告、三格式导出。Edge 验证状态页、刷新、项目概览和报告反馈 |
| 组合恢复 | 校验并恢复业务库、Chroma、报告和检查点；从独立恢复目录启动，读取原报告 |
| 发布包 | `release/AgentGuard-v1.0.0-windows-x64.zip` 和同名 `.sha256` 文件 |

## 已知限制

Windows 回环服务采用单用户信任边界。项目、Git 与部分静态分析仍沿用该边界。动态测试需要可信执行环境，当前报告保留 `NOT_RUN`，实际通过率和覆盖率留空。模型未配置降级通过，但本轮外部模型真实执行未运行。独立原始软件说明书仍未提供。

[用户手册](../user-guide/README.md) · [开发者手册](../developer-guide/README.md) · [运维](../operations/deployment.md) · [发布说明](../releases/v1.0.0.md)

## AC-01 至 AC-75

| 编号 | 验收项 | 状态 | 实际证据 |
| --- | --- | --- | --- |
| AC-01 | 项目目录规范 | PASS | ZIP 清点与 README 目录映射一致，源码、测试、文档、脚本分目录。 |
| AC-02 | 前后端职责清晰 | PASS | 正式模式以 FastAPI 提供同源 API 与 Vue 静态产物，开发模式各自独立运行。 |
| AC-03 | 文档目录完整 | PASS | 用户、开发者、运维和发布入口齐全。 |
| AC-04 | 测试目录完整 | PASS | pytest 与 Vitest 测试目录可在源码包安装后运行。 |
| AC-05 | Git 忽略规则正确 | PASS | Git 忽略运行数据、虚拟环境、构建目录、SQLite sidecar 及发布文件。 |
| AC-06 | 环境变量统一管理 | PASS | 启动从后端 Settings 获取配置，并将选定 API 前缀传给 Vite。 |
| AC-07 | 无 .env 配置依赖 | PASS | 工作区和发布清单无 dotenv 配置文件，项目使用系统环境变量。 |
| AC-08 | 无硬编码 API Key | PASS | 发布构建筛查凭据特征及本机已配置模型密钥，ZIP 检查通过。 |
| AC-09 | 配置类型校验 | PASS | 自动化配置回归与真实无效端口测试拒绝错误类型。 |
| AC-10 | 配置缺失时错误提示清晰 | PASS | 无效端口实际输出 Invalid configuration fields: port；环境检查说明缺失工具和依赖。 |
| AC-11 | 模型未配置时支持合理降级 | PASS | 无模型凭据下 SQLite、任务、Chroma 可用，HTTP 与 Edge 显示未配置。 |
| AC-12 | 环境检查脚本 | PASS | Windows 预检验证 Python 3.11.0、Node 24.8.0、Git、pip 和 npm。 |
| AC-13 | 统一启动脚本 | PASS | 正式与开发模式由 start.ps1 启动，验证中文及空格路径。 |
| AC-14 | 安全停止脚本 | PASS | stop.ps1 通过退出标记等待；两种模式关闭后已核对监听进程停止。 |
| AC-15 | 服务状态脚本 | PASS | status.ps1 在正式模式报告一个 PID，开发模式报告两个 PID 和健康状态。 |
| AC-16 | 重启脚本 | PASS | restart.ps1 保留运行模式，恢复后原报告可读。 |
| AC-17 | 首次初始化 | PASS | 完全新解压目录从空数据开始运行。 |
| AC-18 | 正式运行模式 | PASS | FastAPI 加载实例专属 Vue 产物并提供健康与 Swagger。单独构建前端后，自定义 API 前缀的正式实例仍可使用。 |
| AC-19 | 端口占用处理 | PASS | 启动遇已占用端口时提示冲突，原服务继续返回 200。 |
| AC-20 | 进程管理安全 | PASS | 每个进程用 PID、启动时间及运行标识核对，停止仅针对经管状态。 |
| AC-21 | SQLite 初始化 | PASS | 全新 ZIP 初始化业务 SQLite 至 0012_reports，旧修订升级通过。 |
| AC-22 | ChromaDB 初始化 | PASS | 真实健康探测打开 Chroma，本期恢复副本重新就绪。 |
| AC-23 | 目录初始化 | PASS | 启动创建数据库、报告、日志、检查点及工作目录并验证可写。 |
| AC-24 | 数据一致性检查 | PASS | SQLite 快速完整性和外键、Chroma 与检查点完整性、产物摘要由恢复流程检查。 |
| AC-25 | 数据库备份 | PASS | 真实组合备份保存业务 SQLite 一致副本。 |
| AC-26 | ChromaDB 备份 | PASS | 备份清单包含 Chroma；恢复副本实际打开。 |
| AC-27 | 报告文件备份 | PASS | 备份包含真实导出的 JSON、Markdown 和 HTML，校验报告摘要。 |
| AC-28 | 数据恢复 | PASS | 恢复到独立目录后启动开发模式，读回原报告。 |
| AC-29 | 恢复失败保护 | PASS | 同名目标拒绝，篡改清单的自动化测试验证无部分发布。 |
| AC-30 | 数据清理保护 | PASS | 预览与实际清除仅处理隔离目录中的到期启动日志，保留同目录数据库。 |
| AC-31 | Dashboard 正常 | PASS | Edge 加载项目概览并验证无真实通过率时显示无结果。 |
| AC-32 | 项目管理正常 | PASS | 正式 HTTP 创建项目并使用固定历史提交。 |
| AC-33 | 代码分析正常 | PASS | 正式 HTTP 创建 Git 比较、AST 和依赖图，Git HEAD、索引和工作区一致。 |
| AC-34 | Agent Workflow 正常 | NOT RUN | 自动化回归验证检查点、取消、恢复与工具范围。本轮未请求外部模型运行。 |
| AC-35 | 风险分析正常 | PASS | test_risk_engine 验证风险规则及证据持久化；本轮不重跑外部推理。 |
| AC-36 | 审批正常 | PASS | test_approvals 验证来源版本、项目角色、审核决定和审计。 |
| AC-37 | 修复验证正常 | PASS | test_remediation 验证授权、补丁摘要与静态复评。 |
| AC-38 | 独立测试管理正常 | PASS | 真实项目比较生成独立计划与 NOT_RUN 状态报告。 |
| AC-39 | Report Center 正常 | PASS | Edge 实测正式与开发模式的报告浏览、刷新和 HTML 下载。 |
| AC-40 | 系统状态展示正常 | PASS | Edge 显示后端健康、1.0.0、模型未配置和仅静态验证。 |
| AC-41 | Loading、Empty、Error 状态完善 | PASS | Edge 暂缓真实列表请求，验证加载状态及空搜索结果，另验证 404 提示。 |
| AC-42 | 页面刷新和上下文保持 | PASS | 同一报告 URL 刷新继续读回原版本，Pinia 切换项目回归通过。 |
| AC-43 | README 完整 | PASS | README 提供 Windows 安装、运行、流程、架构图和文档入口。 |
| AC-44 | 用户手册完整 | PASS | 交付 13 章真实用户手册及目录。 |
| AC-45 | 开发者文档完整 | PASS | 交付 18 篇工程入口说明并链接细节。 |
| AC-46 | 运维文档完整 | PASS | 运维文档覆盖 Windows 安装、升级、安全、启停、环境和排查。 |
| AC-47 | API 文档完整 | PASS | 正式模式访问 Swagger 与 OpenAPI，API 前缀匹配构建。 |
| AC-48 | 环境变量文档完整 | PASS | Settings 索引包含默认类型，补充两种启动模式的配置传递。 |
| AC-49 | 备份恢复文档完整 | PASS | 组合备份与单库备份分别有可复制的操作说明。 |
| AC-50 | 故障排查文档完整 | PASS | 排查覆盖端口、SQLite、模型、Chroma 与 SSE。 |
| AC-51 | 版本号统一 | PASS | VERSION、Python 包、npm manifest 和 lock 一致，OpenAPI 返回 1.0.0。 |
| AC-52 | 后端依赖可复现 | PASS | 全新 Windows 虚拟环境从 pip 锁定清单实装并通过 pip check。 |
| AC-53 | 前端依赖可复现 | PASS | 解包目录 npm ci 实装 156 个包并构建生产产物。 |
| AC-54 | Release Notes 完整 | PASS | 发布说明含环境、兼容、升级和现有边界。 |
| AC-55 | CHANGELOG 完整 | PASS | CHANGELOG 已记录 1.0.0 本地交付。 |
| AC-56 | 发布目录规范 | PASS | ZIP 使用单一 AgentGuard-v1.0.0 顶级目录与明确源码白名单。 |
| AC-57 | 发布包不含敏感信息 | PASS | ZIP 筛查已配置密钥、常见凭据特征及私钥标记。 |
| AC-58 | 发布包不含本地用户数据 | PASS | ZIP 文件清单检查排除 SQLite、Chroma、报告、临时目录和安装目录。 |
| AC-59 | 后端自动化测试通过 | PASS | 后端全量 pytest 158 项通过，覆盖率 87%。 |
| AC-60 | 前端生产构建通过 | PASS | 原工作区和独立解包目录的 Vite 生产构建成功。 |
| AC-61 | Ruff 检查通过 | PASS | Ruff 检查和格式检查通过。 |
| AC-62 | pip check 通过 | PASS | 原虚拟环境和独立 ZIP 安装环境 pip check 通过。 |
| AC-63 | 端到端流程测试 | BLOCKED | 项目、静态分析、部署、恢复和报告真实链路已跑通。真实外部模型与动态测试执行链路未完成。 |
| AC-64 | 安装测试 | PASS | 独立提取源码包后安装 Python 和 npm 依赖，正式模式首次启动成功。 |
| AC-65 | 升级测试 | PASS | 隔离库由 0011_tasks 升至 0012_reports，保留已存在项目并通过 quick_check。 |
| AC-66 | 备份恢复测试 | PASS | 独立恢复 SQLite 和报告、Chroma、检查点，读取恢复数据及状态。 |
| AC-67 | 安全回归测试 | PASS | 现有授权与脱敏回归、新增本机 Host 检查、报告安全和备份保护测试通过；保留单用户边界。 |
| AC-68 | 历史功能回归测试 | PASS | 未删除旧测试，后端及前端全量通过。 |
| AC-69 | AgentGuard V1.0 正式版本信息 | PASS | OpenAPI 和系统状态页均显示 1.0.0。 |
| AC-70 | 完整项目文档交付 | PASS | 文档清单与源码包匹配。 |
| AC-71 | Windows 部署脚本交付 | PASS | 安装、预检、正式和开发启停、冲突与重启已真实验证。 |
| AC-72 | 数据备份恢复工具交付 | PASS | PowerShell 组合备份和恢复、原 SQLite 单库工具及操作说明均已交付。 |
| AC-73 | 最终验收报告交付 | PASS | 本文件记录 75 项实际状态并保留限制。 |
| AC-74 | 已知问题和限制清单交付 | PASS | 交付说明记录动态测试、真实模型复验和单用户权限边界。 |
| AC-75 | 最终发布包构建成功 | PASS | Windows 源码 ZIP 已构建，CRC 与独立 SHA-256 校验通过。 |
