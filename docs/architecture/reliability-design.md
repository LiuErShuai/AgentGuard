# Phase 15 可靠性

存活检查提供进程状态。就绪检查依赖项目迁移、SQLite 和任务调度。依赖详情探测 Chroma、报告目录写入和模型凭据配置，不发起模型请求。可选依赖缺失以降级状态表示。

任务保存状态、尝试和事件序号，SSE 使用持久化游标补读。热备份使用 SQLite Backup API 生成一致副本。恢复先验证副本 SHA-256、迁移版本、外键及快速完整性，再将副本发布到新文件路径。Chroma 和报告目录属于跨存储恢复，停服务后冷备份并检查对应数据。

[故障排查](../operations/troubleshooting.md) · [恢复验收](../acceptance/Phase-15-recovery-test.md)
