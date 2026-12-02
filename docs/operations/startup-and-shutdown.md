# 启动、停止与运行检查

从仓库根目录使用 PowerShell。

```powershell
.\scripts\check-environment.ps1
.\scripts\start.ps1
.\scripts\status.ps1
.\scripts\restart.ps1
.\scripts\stop.ps1
```

开发模式使用 `start.ps1 -Mode development`。重启沿用已记录模式，也可明确指定。脚本将日志与临时经管状态写到 `data/runtime`，使用 `-RuntimeDirectory` 时所有启停命令应使用同一路径。停止会识别 PID、启动时间和运行标识，通过退出标记等待资源释放。端口冲突与运行状态错误会主动报告。停止后可使用 `clear-runtime.ps1 -WhatIf` 预览过期启动日志清理。

正式构建写入本次启动的运行子目录。独立执行 `npm run build` 或使用另一运行目录时，各实例继续使用原来的 API 前缀和静态资源。
