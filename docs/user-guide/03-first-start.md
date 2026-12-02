# 首次启动

执行 `powershell -ExecutionPolicy Bypass -File .\scripts\start.ps1`。脚本检查依赖，创建配置目录，应用 Alembic 并构建 Vue。默认浏览器入口为 `http://127.0.0.1:8000`。进入系统状态查看 SQLite、Chroma、模型和任务状态。
