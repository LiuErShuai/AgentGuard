# AgentGuard 1.0.0 最终回归

2026-12-02，Windows x64，Python 3.11.0、Node.js 24.8.0。自动化使用独立库和项目夹具。托管 HTTP 与 Edge 使用单独的运行目录、SQLite、Chroma、检查点和回环端口。

| 执行 | 实际结果 |
| --- | --- |
| `python -m pytest -v` | 收集 158，全部通过，0 失败、0 跳过，155.37 秒。 |
| `python -m pytest --cov=app --cov-report=term-missing` | 同一集合 158 通过，0 失败、0 跳过，168.24 秒。覆盖率 87%，12476 条语句中 1640 条未覆盖。 |
| `python -m ruff check .`、`python -m ruff format --check .` | 全部通过，167 个后端文件符合格式。 |
| `python -m pip check` | 无损坏依赖。 |
| `npm.cmd test` | 14 个文件、58 项，全部通过，0 失败、0 跳过。 |
| `npm.cmd run build` | Vite 生产构建成功，并由托管启动分别构建隔离静态目录。 |
| Windows 生命周期 | `start.ps1` 内置环境检查通过。实际运行状态、重启和停止均通过。Swagger、OpenAPI、SQLite、Chroma、应用状态、SSE 与检查点历史可读。 |
| Edge | 实际访问系统状态与项目列表，验证刷新、静态验证边界及真实项目渲染。 |
| 安全与 SSE | 本机 Host、允许与拒绝 CORS、保护入口需要认证，SSE 未登录返回 401。B 工作流实际重放 50 条事件。 |

自动化的模型替身用于覆盖故障路径。三组真实模型、Tool Calling、结构化输出和报告另见 [真实模型验证](final-deepseek-validation.md)。同一 pytest 集合的两轮执行分别报告。
