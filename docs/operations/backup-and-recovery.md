# Windows 数据备份与恢复

## 1.0.0 组合备份

从项目根目录停止服务后执行。目标目录采用新路径，父目录需要存在。

```powershell
.\scripts\stop.ps1
.\scripts\backup.ps1 -Destination D:\AgentBackups\snapshot-001
.\scripts\restore.ps1 -Bundle D:\AgentBackups\snapshot-001 -Destination D:\AgentBackups\restored-001
```

备份含业务 SQLite、Chroma、报告文件和可用检查点。使用 UTC 时间、产品版本和每文件 SHA-256 校验。校验或恢复失败时原目录和数据保留。恢复成功后可给独立的服务进程配置 `agentguard.db`、`chroma`、`reports` 与可选的 `workflow.db`，先通过状态页确认再切换。模型与审批凭据继续由本机系统环境变量提供。

## 单库维护方式

从 backend 在虚拟环境中执行下列命令。目标上级目录需要已存在。备份目录和恢复文件应使用新路径。

```powershell
.\.venv\Scripts\python.exe -m app.core.sqlite_backup create ..\data\database\agentguard.db D:\AgentBackups\snapshot-001
.\.venv\Scripts\python.exe -m app.core.sqlite_backup restore D:\AgentBackups\snapshot-001 D:\AgentBackups\restored-001.db
```

备份包含 `database.sqlite` 与 `manifest.json`。清单记录 UTC 时间、Alembic 修订和 SHA-256。发布新文件使用同卷硬链接，目标同名时恢复失败并保留原文件。请先使用恢复库和独立配置启动检查，对正式路径的切换由本地操作者安排。

业务 SQLite 可在线制作一致副本。需要完整恢复套件时，先停止写入服务，再备份报告目录、Chroma 持久目录和 LangGraph 检查点 SQLite。恢复时按同一备份时间点选择这些目录。计划以每日一次作为人工备份起点，本机尚未配置定时任务。业务集的 RPO 取决于上次成功的停机备份。综合 RTO 应以实际全量恢复和联调耗时为准。

[实际恢复验证](../acceptance/Phase-15-recovery-test.md)
