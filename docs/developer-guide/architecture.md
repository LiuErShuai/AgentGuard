# 整体架构

Windows 本地 FastAPI 通过 SQLAlchemy 管理 SQLite，Chroma 保存项目向量。Vue 通过同源 API 与 SSE 使用持久化状态。正式模式的静态入口位于 `app/local_runtime.py`。

[详细设计](../architecture/system-integration-review.md)
