# Windows 本地部署

解压源码包，使用 Python 3.11 创建 `backend/.venv`。在虚拟环境使用 `backend/requirements-windows-py311.lock` 安装锁定版本，在 frontend 执行 `npm ci`。首次启动通过 Alembic 迁移，正式模式由 FastAPI 提供 Vite 生产产物与 API，开发模式另起 Vite。

默认端口为 8000。API 和前端均绑定回环地址。另有 Windows PowerShell 5.1 与已安装 Git。安装需要 Python 与 npm 包源，首次本地嵌入模型获取可能需要单独联网。 [安装步骤](../user-guide/02-installation.md) · [启停](startup-and-shutdown.md)
