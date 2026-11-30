# AgentGuard 数据库设计

SQLite 保存本地业务数据。ChromaDB 在后续阶段保存文档分块向量及检索元数据，项目和文档的生命周期由 SQLite 管理。当前业务表覆盖项目、Git 快照比较、Python 结构及静态依赖分析。

| 表 | 用途与关系规划 | 阶段 |
| --- | --- | --- |
| projects | 本地 Git 工作区注册，一个项目对应一个规范化根路径 | 03 |
| commits | 隶属于项目，以项目与提交 SHA 去重 | 04 |
| change_comparisons | 隶属于项目，保存版本对、参数、统计和状态 | 04 |
| change_files | 隶属于一次比较，保存文件元数据及有界 Patch | 04 |
| code_symbols | 隶属于项目及代码快照，记录文件内符号 | 05 |
| structure_analyses | 隶属于一次 Git 比较，记录状态、文件结果、统计和配置 | 05 |
| symbol_changes | 隶属于一次结构分析和变更文件，引用新旧符号并保存变化和证据 | 05 |
| dependency_analyses | 关联结构分析、比较、项目和锁定提交 | 06 |
| dependency_nodes | 记录版本侧内的模块和符号节点 | 06 |
| dependency_edges | 连接节点，保存关系类型和证据 | 06 |
| impact_results | 保存 Git 变更影响与节点影响查询 | 06 |
| knowledge_bases | 项目、向量模型、集合及默认提交 | 07 |
| knowledge_documents | 绑定知识库和提交的文档与已发布分块清单 | 07 |
| knowledge_index_jobs | 索引进度、失败信息及向量写入日志 | 07 |
| prompt_templates | 提示模板、变量、配置与不可变版本 | 08 |
| llm_call_logs | 请求、模型、模板版本、用量与状态元数据 | 08 |
| tool_execution_logs | 工具名称、权限、耗时与状态元数据 | 08 |
| agent_executions | 隶属于分析任务的结构化执行记录 | 09 |
| risk_findings | 隶属于分析任务的风险发现与证据 | 10 |
| test_cases | 隶属于分析任务的测试建议和用例 | 11 |
| test_executions | 关联用例或分析任务的实际执行结果 | 12 |
| analysis_tasks | 隶属于项目，按工作流需要引入，Phase 13 完善 | 13 |
| reports | 关联项目及分析任务的报告元数据 | 14 |

## Phase 04 Git 快照数据

- `commits` 以 `(project_id, sha)` 为唯一键缓存已查询的提交。保存摘要、正文、作者及提交者、UTC 时间和 JSON 父提交列表。
- `change_comparisons` 保存项目外键、固定基准和目标 SHA、基准类型、模式、父提交索引、状态、JSON 参数和统计、警告及 UTC 时间。包含项目与创建时间复合索引和全局创建时间索引。
- `change_files` 保存比较外键、旧新路径、类型、行数、二进制状态、Blob、模式、相似度、截断、警告和有界原始 Patch。按比较 ID 建索引，并在读取详情时解析 Hunk。

`0002_git_history` 依赖 `0001_projects`，通过增量建表保留项目。项目删除级联清理提交缓存、比较和文件，比较删除只清理其文件。比较及其文件在同一事务内写入。[Git 分析设计](git-analysis-design.md)

## Phase 05 Python 结构数据

- `structure_analyses` 通过 `comparison_id` 关联固定的版本对。文件结果、配置、统计和警告使用有界 JSON。按比较 ID 与创建时间查询历史，另有全局创建时间索引。
- `code_symbols` 以项目、提交 SHA、符号键、分析器版本和解析器版本为唯一键。保存范围、作用域、签名、指纹、导入、调用点和成员，按项目、提交及文件检索。不同分析复用同一快照符号。
- `symbol_changes` 通过可空外键关联两侧符号，保存变更类型、匹配依据及置信度、签名等变化字段和 Hunk 行级证据。分析和文件外键用于列表检索及级联清理。

`0003_structure_analysis` 依赖 `0002_git_history`，只增加三张结构分析表及索引。分析摘要、结构快照的写入和符号变化在一个事务完成。删除分析会清理其符号变化，删除 Git 比较也会清理该比较的所有结构分析。共享快照符号保留到项目删除。[静态分析设计](static-analysis-design.md)

## Phase 06 依赖与影响数据

`0004_dependency_analysis` 从 0003 增量创建四张表。分析记录保存统计、覆盖警告、版本与选项，可按结构分析 ID、比较 ID 或项目和提交定位。节点键由 `(analysis_id, side, node_key)` 唯一约束管理，额外索引服务按节点类型与路径查询。

关系行按分析、版本侧、关系类型和解析状态检索。源端和目标端外键均建索引，未解析与外部证据可用空目标。节点和关系数据可以重建 NetworkX 图。影响记录按分析及类型索引，JSON 保存受影响节点、深度、路径和证据。

删除依赖分析清理本次节点、边和影响记录。删除上游项目、比较或结构分析时级联清理所属依赖分析。每次运行保存独立记录，图和变更影响原子提交。[依赖与影响设计](dependency-analysis-design.md)

## Phase 07 项目知识库

`0005_project_knowledge` 从 `0004_dependency_analysis` 增量创建三张表。知识库具有唯一的 Chroma 集合名称。文档按知识库、提交和路径唯一，分块清单列出已校验向量的 ID。索引任务按知识库关联并对历史记录排序，部分唯一索引约束每库最多一个待处理或运行中的任务。

Chroma 保存向量、分块正文和标量来源信息。SQLite 管理配置、状态、清单及写入日志。删除任务所属的项目或知识库时，服务先同步清理 Chroma，再借助外键清理关联记录。已发布分块清单用于查询校验和重试对账。 [项目知识库设计](rag-knowledge-base-design.md)

## Phase 08 模型调用基础设施

`0006_llm_infrastructure` 从 `0005_project_knowledge` 增量创建三张表，并发布初始模板版本。模板以 `(prompt_id, version)` 唯一，保存系统模板、用户模板、变量、输出 Schema、推荐模型参数及内容哈希。

模型调用使用唯一的 `request_id`，按项目及创建时间分页，记录模型、模板版本、用量、耗时、状态和脱敏异常代码。工具执行按请求和记录 ID 排序，关联模型调用。项目删除后审计行保留并清空项目外键，删除调用行时相应工具执行行级联清理。审计持久化内容限于元数据。 [大模型基础设施设计](llm-infrastructure-design.md)

## projects

| 字段 | SQLite/ORM 类型 | 约束 |
| --- | --- | --- |
| id | INTEGER | 主键，SQLite AUTOINCREMENT，防止删除后旧 URL 指向新项目 |
| name | VARCHAR(100) | 非空，允许重名 |
| description | TEXT | 可空，API 最长 2000 字符 |
| repository_path | TEXT | 非空，已解析的本地工作区根目录 |
| normalized_path | TEXT | 非空，唯一，Windows 按大小写不敏感键去重，API 不公开 |
| language | VARCHAR(50) | 非空，应用默认 Python |
| current_branch | VARCHAR(255) | 可空，分离 HEAD 时为空 |
| head_commit | VARCHAR(64) | 可空，无提交或仓库不可读时为空 |
| status | VARCHAR(30) | 非空，检查约束限定 active、empty、missing、invalid、unavailable |
| last_checked_at | DATETIME | 可空，最近一次仓库检测时间 |
| created_at、updated_at | DATETIME | 非空，ORM 维护 |

索引 `ix_projects_created_at` 服务默认排序，`ix_projects_status` 服务状态过滤和聚合。唯一约束 `uq_projects_normalized_path` 保证并发注册一致性。查询使用参数绑定和允许排序的字段映射。业务时间以 UTC 写入 SQLite，API 以含 UTC 标记的 ISO 8601 返回，浏览器转为本地时间。

## 关系与删除

后续表优先用整数主键和显式外键，以项目或任务 ID 关联。SQLite 连接启用外键约束。各期在引入外键前明确级联、限制删除或历史保留策略。Phase 03 仅移除 AgentGuard 注册记录，原始目录和 Git 内容独立于业务表。

## 迁移与仓库探测

Alembic 复用应用的 SQLite 配置与模型元数据。初始修订 `0001_projects` 是增量建表，已有 Phase 01 SQLite 可原位升级。生产启动仅检查连接和所需表，升级由操作者执行；已有业务库先备份，并检查迁移内容。downgrade 会删除项目表，必须先确认影响。测试通过独立连接运行同一迁移。[Alembic 连接共享文档](https://alembic.sqlalchemy.org/en/latest/cookbook.html#sharing-a-connection-across-one-or-more-programmatic-migration-commands)

Git 探测使用 GitPython 运行参数化的只读 Git 命令，分别读取工作区根路径、符号 HEAD 和提交 SHA。保留 Git 自身的仓库所有权检查。工作区外路径、Bare 仓库和网络共享路径会被拒绝；不同工作树按各自根目录注册。[Git rev-parse](https://git-scm.com/docs/git-rev-parse) · [Git symbolic-ref](https://git-scm.com/docs/git-symbolic-ref.html) · [GitPython API](https://gitpython.readthedocs.io/en/stable/reference.html)
