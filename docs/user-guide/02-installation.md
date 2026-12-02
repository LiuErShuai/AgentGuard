# Windows 安装

准备 Python 3.11、Git 和满足 Vite 版本的 Node.js。从项目根目录依次执行以下命令。

```powershell
python -m venv backend\.venv
.\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements-windows-py311.lock
npm.cmd --prefix frontend ci
.\scripts\check-environment.ps1
```

模型和审批者配置按需提供。 [环境变量](../operations/environment-configuration.md)
