# AgentGuard V1.0 — Phase 04 Git 版本管理与代码变更分析开发任务书

## 1. 任务基本信息

| 项目 | 内容 |
|---|---|
| 项目名称 | AgentGuard |
| 开发阶段 | Phase 04 |
| 任务名称 | Git 版本管理与代码变更分析 |
| 前置阶段 | Phase 01～03 |
| 开发类型 | 前后端全栈开发 |
| 开发环境 | Windows |
| 核心技术 | GitPython、Git Diff、FastAPI、SQLAlchemy、Vue 3 |
| 后续关联 | AST 静态分析、依赖影响分析、多 Agent 工作流 |

## 2. 开发前置要求

开发前必须阅读：

- AGENTS.md
- README.md
- docs/development/Phase-01.md
- docs/development/Phase-02.md
- docs/development/Phase-03.md
- docs/acceptance/Phase-01-summary.md
- docs/acceptance/Phase-02-summary.md
- docs/acceptance/Phase-03-summary.md
- docs/architecture/database-design.md

如果部分文档不存在，应记录实际情况，并检查对应代码。

重点检查：

- Project 数据模型。
- 项目管理 API。
- Git 仓库验证工具。
- SQLAlchemy Session 管理。
- Alembic 数据库迁移机制。
- 前端 Axios 请求封装。
- Pinia 状态管理。
- Vue Router 路由结构。
- 项目详情页面。
- 已有自动化测试。

复用已有模块，不得重复建设基础设施。

本期必须遵守：

- 所有外部配置通过 Windows 系统环境变量提供。
- 不创建或使用任何 .env 配置文件。
- 不擅自修改用户系统环境变量。
- 不修改被分析项目的源代码。
- 不提前进入 Phase 05。

直接操作当前工程，完成实际开发，不要仅输出代码示例。

## 3. 本期开发目标

本期需要完成以下能力：

1. Git 分支读取。
2. Git Commit 历史读取。
3. Commit 分页和搜索。
4. Commit 详情查询。
5. Commit 父子关系读取。
6. 基准版本与目标版本选择。
7. 默认父提交比较。
8. 任意两个 Commit 比较。
9. Git Diff 解析。
10. 文件级变更识别。
11. 行级变更识别。
12. Diff Hunk 结构化解析。
13. 变更统计。
14. 变更结果持久化。
15. Git 历史页面。
16. Commit 选择页面。
17. 代码差异展示页面。
18. 历史比较结果查询。
19. 前后端联调。
20. 自动化测试与验收。

本期最终产出的结构化 Git 变更数据，将作为 Phase 05 AST 静态分析和后续 Agent Tools 的输入。

## 4. 本期开发范围

### 4.1 必须实现

- Git Commit 管理。
- Git 分支查询。
- Commit 元数据提取。
- Commit 比较。
- Git Diff 解析。
- 文件变更分类。
- 行级差异提取。
- 变更统计。
- 变更结果保存。
- 前端 Commit 历史展示。
- 前端代码差异展示。
- 变更历史查询。

### 4.2 不在本期实现

- AST 语法树解析。
- 函数级变更识别。
- 类级变更识别。
- 调用关系分析。
- NetworkX 依赖图。
- RAG 知识库。
- DeepSeek 模型调用。
- LangChain Agent。
- LangGraph 工作流。
- AI 风险评估。
- 智能测试计划。
- 自动化测试执行。
- SSE 实时任务进度。

本期只分析 Git 层面的客观变更事实，不对代码变更风险作出 AI 判断。

## 5. 本期技术栈

| 技术 | 用途 |
|---|---|
| Python 3.11+ | 后端开发 |
| GitPython | Git 仓库及提交读取 |
| Git Diff | 版本差异计算 |
| subprocess | 必要的底层 Git 命令调用 |
| FastAPI | REST API |
| Pydantic | 结构化数据校验 |
| SQLAlchemy | ORM |
| SQLite | 变更数据持久化 |
| Alembic | 数据库迁移 |
| Vue 3 | 前端页面 |
| Element Plus | UI 组件 |
| Pinia | 状态管理 |
| Axios | API 请求 |
| pytest | 后端测试 |
| Ruff | 代码质量检查 |

优先使用 Python 标准库和现有依赖。

如确实需要新增 Diff 解析或代码高亮依赖，应说明用途、版本和引入原因。

不引入 LangChain、LangGraph、ChromaDB 等后续阶段依赖。

## 6. 目标工程结构

在现有工程基础上新增或完善以下模块：

```text
AgentGuard/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── commits.py
│   │   │   └── changes.py
│   │   ├── git/
│   │   │   ├── repository.py
│   │   │   ├── branches.py
│   │   │   ├── commits.py
│   │   │   ├── diff.py
│   │   │   ├── diff_parser.py
│   │   │   └── exceptions.py
│   │   ├── models/
│   │   │   ├── commit.py
│   │   │   ├── change_comparison.py
│   │   │   └── change_file.py
│   │   ├── schemas/
│   │   │   ├── commit.py
│   │   │   ├── change.py
│   │   │   └── diff.py
│   │   ├── repositories/
│   │   │   ├── commit_repository.py
│   │   │   └── change_repository.py
│   │   └── services/
│   │       ├── commit_service.py
│   │       └── change_service.py
│   ├── alembic/
│   │   └── versions/
│   └── tests/
│       ├── test_git_branches.py
│       ├── test_git_commits.py
│       ├── test_git_diff.py
│       ├── test_diff_parser.py
│       ├── test_commit_api.py
│       └── test_change_api.py
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   │   ├── commits.js
│   │   │   └── changes.js
│   │   ├── stores/
│   │   │   ├── commits.js
│   │   │   └── changes.js
│   │   ├── components/
│   │   │   ├── git/
│   │   │   │   ├── CommitList.vue
│   │   │   │   ├── CommitSelector.vue
│   │   │   │   └── CommitDetail.vue
│   │   │   └── diff/
│   │   │       ├── DiffViewer.vue
│   │   │       ├── DiffHunk.vue
│   │   │       ├── ChangedFileList.vue
│   │   │       └── ChangeStatistics.vue
│   │   └── views/
│   │       ├── commits/
│   │       │   └── CommitHistory.vue
│   │       └── changes/
│   │           ├── ChangeAnalysis.vue
│   │           ├── ChangeDetail.vue
│   │           └── ChangeHistory.vue
│   └── tests/
└── docs/
    ├── architecture/
    │   ├── database-design.md
    │   └── git-analysis-design.md
    └── acceptance/
        └── Phase-04-summary.md
```

允许根据前三期实际工程结构合理调整文件名称。

不得为了满足目录树而创建无实际用途的空文件。

## 7. 任务 04.01：Git 分析工具基础设计

完善 backend/app/git 模块。

设计原则：

- Git 工具层独立于 FastAPI。
- Git 工具层独立于 Vue 前端。
- Git 工具层不直接操作业务数据库。
- Git 工具层返回明确的结构化数据。
- Git 工具层具备独立单元测试。
- Git 工具层可以被未来 Agent Tools 直接复用。
- Git 工具层不依赖大模型。

建议形成以下调用关系：

```text
FastAPI API
    ↓
CommitService / ChangeService
    ↓
Git Repository / Commit / Diff Tools
    ↓
GitPython / Git CLI
    ↓
Local Git Repository
```

业务服务层负责数据库持久化及业务流程。

Git 工具层负责真实 Git 数据读取。

## 8. 任务 04.02：Git 分支读取

文件：

backend/app/git/branches.py

实现：

- 获取本地分支列表。
- 获取远程跟踪分支列表。
- 获取当前分支。
- 获取分支对应的 HEAD SHA。
- 判断 Detached HEAD。
- 处理空仓库。

分支数据至少包含：

| 字段 | 说明 |
|---|---|
| name | 分支名称 |
| full_ref | 完整 Git 引用 |
| head_sha | 分支指向的 Commit SHA |
| is_current | 是否为当前分支 |
| is_remote | 是否为远程跟踪分支 |

远程跟踪分支仅表示本地已保存的引用。

不得自动执行 git fetch、git pull 或其他网络操作。

不得切换当前分支。

## 9. 任务 04.03：Git Commit 读取

文件：

backend/app/git/commits.py

建议提供：

```python
list_commits(...)
get_commit(...)
resolve_commit(...)
get_commit_parents(...)
get_head_commit(...)
```

具体函数签名由实际工程确定。

Commit 数据至少包含：

| 字段 | 说明 |
|---|---|
| sha | 完整提交 SHA |
| short_sha | 短 SHA |
| message | 完整提交信息 |
| summary | 提交信息首行 |
| author_name | 作者名称 |
| author_email | 作者邮箱 |
| authored_at | 作者时间 |
| committer_name | 提交者名称 |
| committed_at | 提交时间 |
| parent_shas | 父提交 SHA 列表 |
| is_merge | 是否为合并提交 |
| is_root | 是否为初始提交 |

要求：

- 保留完整 SHA 作为版本唯一标识。
- 不假设 SHA 永远为固定 40 字符。
- 短 SHA 仅用于界面展示。
- 支持中文提交信息。
- 支持多行提交信息。
- 支持合并提交。
- 支持初始提交。
- 正确处理 Detached HEAD。
- 正确处理空仓库。
- 时间统一转换为 UTC。
- 不执行仓库中的任何代码。

Commit 元数据属于 Git 客观事实，不得使用 AI 推断或补全。

## 10. 任务 04.04：Commit 分页与搜索

支持以下查询能力：

- 按分支查询 Commit。
- 按 SHA 查询。
- 按提交信息搜索。
- 按作者搜索。
- 按时间范围筛选。
- 分页查询。

默认每页 20 条。

单次查询最大 100 条。

默认使用当前分支；Detached HEAD 时允许使用当前 HEAD。

查询时应先解析选定引用，获得确定的 Commit SHA，再读取该版本可达的提交历史。

分页顺序必须稳定，并明确历史顺序规则。

对于大型仓库：

- 不一次性加载全部 Commit。
- 不无条件遍历所有分支。
- 不在每次列表请求时缓存整个仓库。
- 对耗时搜索设置合理限制。
- 搜索未完成时不得声称结果完整。
- 需要时返回截断状态及提示。

若支持 total 字段，应明确其计算范围和准确性。

## 11. 任务 04.05：Commit 比较模式

实现两种比较模式。

### 模式一：父提交比较

用户选择一个目标 Commit。

默认比较：

```text
Target Commit 的第一父提交 → Target Commit
```

适用于分析某一次提交引入的代码变更。

如果目标 Commit 为合并提交：

- 默认选择第一父提交。
- 展示全部父提交。
- 允许用户明确选择其他父提交。
- 在比较结果中保存实际使用的父提交。

不得隐式将合并提交与所有父提交混合比较。

### 模式二：自定义版本比较

用户选择：

- Base Commit。
- Target Commit。

比较：

```text
Base Commit 的文件树 → Target Commit 的文件树
```

支持任意两个有效 Commit。

不要求两个 Commit 必须具有直接父子关系。

不得自动改用 merge-base 或三点比较。

比较方向必须明确：

- Base 为旧版本。
- Target 为目标版本。

如果用户交换两个版本，新增和删除方向应正确反转。

### 初始提交处理

如果目标 Commit 不存在父提交：

- 明确标记为初始提交。
- 支持使用空文件树作为比较基准。
- 所有新增文件按实际情况识别。
- 在结果中标记基准类型为 empty_tree。

不得伪造父提交 SHA。

### 相同版本处理

Base Commit 与 Target Commit 相同时：

- 返回有效的空变更结果。
- 文件变更数量为零。
- 不将其误判为 Git 执行失败。

## 12. 任务 04.06：Git Diff 计算

文件：

backend/app/git/diff.py

建议提供：

```python
compare_commits(...)
compare_with_parent(...)
get_changed_files(...)
get_file_diff(...)
```

使用 GitPython 或受控的 Git CLI 获取真实差异。

至少支持以下文件变更类型：

| 类型 | 含义 |
|---|---|
| added | 新增文件 |
| modified | 修改文件 |
| deleted | 删除文件 |
| renamed | 重命名文件 |
| copied | 复制文件 |
| type_changed | 文件类型变化 |
| unknown | 无法识别的变更 |

启用明确且一致的重命名检测策略。

复制检测属于启发式判断，可能增加大型仓库分析成本。

如果启用复制检测，应记录对应参数；未启用或无法可靠识别时，不得声称已识别所有复制操作。

要求：

- 保留 old_path 和 new_path。
- 保留完整仓库相对路径。
- 支持中文文件名。
- 支持包含空格的文件名。
- 正确处理特殊字符文件名。
- 正确处理二进制文件。
- 正确处理文件权限变化。
- 正确处理符号链接及子模块变更。
- 不读取未提交工作区内容作为 Commit 比较结果。
- 不切换工作区版本。

对于文件名解析，优先使用支持 NUL 分隔的 Git 输出或其他可靠结构化接口。

不得通过简单的空格分割解析文件路径。

## 13. 任务 04.07：Diff Hunk 结构化解析

文件：

backend/app/git/diff_parser.py

将 Unified Diff 转换为结构化数据。

例如：

```diff
@@ -10,3 +10,4 @@
 def calculate_total(items):
-    total = sum(items)
+    total = sum(items) * 0.9
+    print(total)
     return total
```

解析结果至少包含：

### DiffHunk

- header
- old_start
- old_count
- new_start
- new_count
- section_header
- lines

### DiffLine

- type
- old_line_number
- new_line_number
- content

行类型：

| 类型 | 说明 |
|---|---|
| context | 未变化的上下文行 |
| addition | 新增行 |
| deletion | 删除行 |
| metadata | Diff 附加信息 |

新增行的 old_line_number 为空。

删除行的 new_line_number 为空。

上下文行同时具有旧行号和新行号。

必须正确处理：

- 多个 Hunk。
- Hunk 起始行号为零。
- Hunk 行数省略。
- 空行。
- 行首包含加号或减号的源代码。
- 文件末尾没有换行符。
- CRLF 和 LF。
- Unicode 字符。
- 纯新增文件。
- 纯删除文件。
- 只有重命名、没有内容变化的文件。

不得将文件头中的 +++ 和 --- 错误计入新增或删除行数。

不得将 No newline at end of file 计入源代码行数。

## 14. 任务 04.08：文件级变更数据模型

定义结构化 ChangedFile 模型。

至少包含：

| 字段 | 说明 |
|---|---|
| old_path | 旧文件路径 |
| new_path | 新文件路径 |
| change_type | 文件变更类型 |
| additions | 新增行数 |
| deletions | 删除行数 |
| is_binary | 是否为二进制文件 |
| old_blob_sha | 旧版本 Blob 标识 |
| new_blob_sha | 新版本 Blob 标识 |
| old_mode | 旧文件模式 |
| new_mode | 新文件模式 |
| similarity | Git 相似度，可空 |
| hunks | Diff Hunk 列表 |
| patch_available | 是否具有可展示 Patch |
| truncated | 内容是否被截断 |
| warnings | 分析限制及警告 |

注意：

- 新增文件的 old_path 可以为空。
- 删除文件的 new_path 可以为空。
- 二进制文件不伪造文本差异。
- 无法确定的行数使用 null 或明确的未知状态。
- 未知行数不得伪装为零。
- 文件路径始终使用仓库相对路径。

本期不提取函数名称、类名称或业务模块名称。

这些内容由 Phase 05 AST 分析完成。

## 15. 任务 04.09：变更统计

实现 ChangeStatistics 数据模型。

至少包含：

- total_files
- added_files
- modified_files
- deleted_files
- renamed_files
- copied_files
- type_changed_files
- unknown_files
- binary_files
- total_additions
- total_deletions
- unknown_line_count_files
- truncated_files

要求：

- 统计结果来自真实 Git 差异。
- 文件类型统计与文件列表一致。
- binary_files 为附加维度，不重复累加到 total_files。
- 新增及删除行数不包含 Diff 元数据。
- 当部分文件行数未知时，应明确说明统计覆盖范围。
- Patch 展示截断不应影响能够独立取得的完整 Git 统计。

优先使用 Git 的文件统计能力与结构化 Diff 解析结果进行交叉验证。

发现不一致时，应记录警告并查明原因。

## 16. 任务 04.10：数据库模型设计

本期新增以下三张业务表：

- commits
- change_comparisons
- change_files

更新：

docs/architecture/database-design.md

### 16.1 commits 表

用于保存已查询或参与比较的 Commit 元数据。

| 字段 | 类型 | 说明 |
|---|---|---|
| id | Integer | 主键 |
| project_id | Integer | 项目外键 |
| sha | String(64) | 完整 SHA |
| summary | Text | 提交摘要 |
| message | Text | 提交信息 |
| author_name | String | 作者名称 |
| author_email | String | 作者邮箱 |
| authored_at | DateTime | 作者时间 |
| committer_name | String | 提交者名称 |
| committed_at | DateTime | 提交时间 |
| parent_shas | JSON | 父提交列表 |
| created_at | DateTime | 缓存创建时间 |

唯一约束：

```text
(project_id, sha)
```

Commit 历史以 Git 仓库为事实来源。

SQLite 仅缓存已经读取或参与分析的 Commit 元数据。

不得在项目注册时无条件导入整个 Git 历史。

### 16.2 change_comparisons 表

用于保存一次确定版本的比较记录。

| 字段 | 类型 | 说明 |
|---|---|---|
| id | Integer | 主键 |
| project_id | Integer | 项目外键 |
| base_commit_sha | String(64) | 基准提交，可空 |
| target_commit_sha | String(64) | 目标提交 |
| base_kind | String | commit 或 empty_tree |
| compare_mode | String | parent 或 custom |
| selected_parent_index | Integer | 父提交序号，可空 |
| status | String | 比较结果状态 |
| statistics | JSON | 变更统计 |
| analysis_options | JSON | Diff 分析参数 |
| warnings | JSON | 分析限制 |
| created_at | DateTime | 创建时间 |
| completed_at | DateTime | 完成时间 |

建议状态：

- running
- completed
- partial
- failed

本期状态只用于 Git 比较记录，不替代后续统一分析任务管理系统。

### 16.3 change_files 表

用于保存比较中的文件变更记录。

| 字段 | 类型 | 说明 |
|---|---|---|
| id | Integer | 主键 |
| comparison_id | Integer | 比较记录外键 |
| old_path | Text | 旧路径 |
| new_path | Text | 新路径 |
| change_type | String | 变更类型 |
| additions | Integer | 新增行数，可空 |
| deletions | Integer | 删除行数，可空 |
| is_binary | Boolean | 是否为二进制 |
| old_blob_sha | String(64) | 旧 Blob 标识 |
| new_blob_sha | String(64) | 新 Blob 标识 |
| old_mode | String | 旧文件模式 |
| new_mode | String | 新文件模式 |
| similarity | Integer | 相似度 |
| patch_text | Text | 有限大小的原始 Patch |
| patch_available | Boolean | Patch 是否可用 |
| truncated | Boolean | 是否截断 |
| warnings | JSON | 文件分析限制 |
| created_at | DateTime | 创建时间 |

不要求同时持久化完整 Patch 和完整 Hunk JSON，避免数据重复存储。

可以在查询文件详情时，从已保存 Patch 解析 Hunk。

对于超过存储限制的文件，保存元数据和明确的截断信息。

后续 AST 分析应优先根据 Commit SHA 和 Blob 标识读取对应版本的完整源代码，而不是依赖可能截断的 Patch。

## 17. 任务 04.11：数据库迁移

复用 Phase 03 Alembic。

新增本期迁移脚本。

要求：

- 正确创建三张业务表。
- 建立外键及必要索引。
- 保留已有 projects 数据。
- 正确配置 SQLite 外键约束。
- 处理项目删除时的关联数据。
- 保证比较记录及文件记录一致性。
- 支持已有数据库平滑升级。
- 不删除正式数据库。
- 不通过重建数据库绕过迁移。

执行实际迁移并记录版本。

参考命令：

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head

.\.venv\Scripts\python.exe -m alembic current
```

如果项目被删除，应按照明确的数据删除策略清理其 Git 缓存和比较记录。

任何情况下都不得删除用户原始 Git 仓库。

## 18. 任务 04.12：Commit 业务服务

文件：

backend/app/services/commit_service.py

职责：

- 根据 project_id 获取项目。
- 验证本地仓库可用性。
- 查询分支列表。
- 查询 Commit 历史。
- 查询 Commit 详情。
- 解析 Commit 引用。
- 获取父提交信息。
- 按需缓存 Commit 元数据。
- 统一处理 Git 读取异常。

仓库不可用时，返回明确错误。

如果存在历史缓存，可以展示已保存的数据，但必须明确标注为缓存数据，不能冒充实时仓库状态。

## 19. 任务 04.13：代码变更业务服务

文件：

backend/app/services/change_service.py

实现完整比较流程：

```text
接收比较请求
    ↓
查询项目
    ↓
验证仓库状态
    ↓
解析 Base / Target SHA
    ↓
确定比较模式
    ↓
获取变更文件
    ↓
获取文件统计
    ↓
解析文本 Patch
    ↓
生成结构化结果
    ↓
保存比较记录
    ↓
返回比较结果
```

要求：

- 使用解析后的完整 SHA 固定比较版本。
- 比较期间分支移动不应改变已确定的目标版本。
- 正确管理数据库事务。
- 避免部分写入造成不一致。
- 比较失败时记录真实失败原因。
- 超过分析限制时标记 partial。
- 不将不完整结果标记为完整成功。
- 不在异步事件循环中直接执行长时间阻塞操作。

本期可以采用同步 API 或受控线程池完成有限规模的 Git 比较。

完整异步任务调度和 SSE 在 Phase 13 实现。

## 20. 任务 04.14：Git 分析性能限制

避免大型仓库或超大 Patch 导致后端内存耗尽、长时间阻塞及前端卡顿。

建议支持以下系统环境变量：

| 环境变量 | 建议默认值 |
|---|---|
| AGENTGUARD_GIT_TIMEOUT_SECONDS | 30 |
| AGENTGUARD_MAX_CHANGED_FILES | 1000 |
| AGENTGUARD_MAX_FILE_PATCH_BYTES | 524288 |
| AGENTGUARD_MAX_TOTAL_PATCH_BYTES | 10485760 |
| AGENTGUARD_MAX_COMMIT_PAGE_SIZE | 100 |

以上为建议初始限制，允许根据实际测试调整，并记录原因。

要求：

- 复用已有配置管理机制。
- 不创建 dotenv 文件。
- 校验环境变量类型及有效范围。
- 在读取和处理数据过程中执行限制。
- 不先无限制读取全部内容，再进行截断。
- 对超时操作实施有效的进程终止或资源清理。
- 限制并发 Git 比较数量。
- 文件数量或 Patch 超限时明确标记。
- 返回已处理范围及未处理范围。

不得为了展示完整 Diff 而无限制消耗系统资源。

## 21. 任务 04.15：Git 操作安全

所有针对用户仓库的操作必须为只读。

禁止：

- git checkout
- git switch
- git reset
- git clean
- git pull
- git fetch
- git push
- git commit
- git merge
- git rebase
- git stash
- 自动修改 Git 配置
- 自动执行 Git Hooks
- 自动运行项目代码
- 自动安装项目依赖

使用 subprocess 时：

- 使用参数列表。
- 使用 shell=False。
- 设置明确的工作目录。
- 设置超时。
- 校验 Commit 引用。
- 防止用户输入被解释为 Git 命令选项。
- 禁止外部 Diff 程序。
- 禁止 textconv 等可能执行外部程序的转换机制。
- 不跟随子模块执行额外操作。
- 不触发自动网络获取缺失对象。
- 不使用未经验证的用户输入拼接命令。

对于 GitPython 内部调用，同样需要确认实际命令行为满足上述要求。

不得自动设置 safe.directory=*。

读取 Commit 中的文件内容时，应使用 Git 对象读取机制，而不是 checkout 到工作区。

## 22. 任务 04.16：Git Commit API

文件：

backend/app/api/commits.py

复用已有 API 前缀，默认 /api/v1。

建议接口：

| 方法 | 路径 | 用途 |
|---|---|---|
| GET | /projects/{id}/branches | 分支列表 |
| GET | /projects/{id}/commits | Commit 历史 |
| GET | /projects/{id}/commits/{sha} | Commit 详情 |
| GET | /projects/{id}/commits/{sha}/parents | 父提交列表 |

### Commit 列表查询示例

```http
GET /api/v1/projects/1/commits?ref=main&page=1&page_size=20
```

支持：

- ref
- page
- page_size
- keyword
- author
- since
- until

### Commit 列表响应

```json
{
  "items": [],
  "page": 1,
  "page_size": 20,
  "total": 0,
  "has_more": false,
  "resolved_ref_sha": null,
  "warnings": []
}
```

以上为结构示例，不是实际仓库数据。

如果 total 无法准确取得，允许返回 null，并通过 has_more 提供分页能力。

实际接口必须遵守已有响应包装规范。

## 23. 任务 04.17：代码变更 API

文件：

backend/app/api/changes.py

建议接口：

| 方法 | 路径 | 用途 |
|---|---|---|
| POST | /projects/{id}/comparisons | 创建比较 |
| GET | /projects/{id}/comparisons | 比较历史 |
| GET | /comparisons/{id} | 比较详情 |
| GET | /comparisons/{id}/files | 变更文件列表 |
| GET | /comparisons/{id}/files/{file_id} | 文件差异详情 |
| DELETE | /comparisons/{id} | 删除比较记录 |

### 父提交比较请求

```json
{
  "compare_mode": "parent",
  "target_commit": "目标Commit完整SHA",
  "parent_index": 0
}
```

parent_index 使用从零开始的序号。

初始提交不存在父提交时，按照空文件树比较规则处理。

### 自定义比较请求

```json
{
  "compare_mode": "custom",
  "base_commit": "基准Commit完整SHA",
  "target_commit": "目标Commit完整SHA"
}
```

### 比较响应

至少包含：

- comparison_id
- project_id
- compare_mode
- base_kind
- base_commit_sha
- target_commit_sha
- status
- statistics
- warnings
- created_at
- completed_at

创建比较接口不需要一次性返回所有文件的完整 Patch。

文件列表和文件详情通过独立接口获取。

### 文件列表查询

支持：

- 分页。
- 文件路径搜索。
- 变更类型筛选。
- 是否为二进制文件筛选。
- 新增及删除行数排序。

### 文件详情查询

返回：

- 文件元数据。
- 原始 Patch。
- 结构化 Hunk。
- 行号信息。
- 截断状态。
- 分析警告。

必须校验 file_id 确实属于对应 comparison_id。

### 删除比较记录

仅删除 AgentGuard 保存的比较记录和关联数据。

不得修改 Git Commit 或原始仓库。

## 24. 任务 04.18：异常处理

复用现有统一异常处理机制。

建议新增以下错误码：

| 错误码 | HTTP 状态码 |
|---|---|
| PROJECT_NOT_FOUND | 404 |
| REPOSITORY_UNAVAILABLE | 409 |
| COMMIT_NOT_FOUND | 404 |
| INVALID_COMMIT_REFERENCE | 400 |
| INVALID_PARENT_INDEX | 400 |
| INVALID_COMPARE_MODE | 422 |
| COMPARISON_NOT_FOUND | 404 |
| CHANGED_FILE_NOT_FOUND | 404 |
| GIT_EXECUTION_FAILED | 500 |
| GIT_OPERATION_TIMEOUT | 504 |
| GIT_UNAVAILABLE | 503 |
| ANALYSIS_BUSY | 429 |

分析结果部分截断不一定属于 HTTP 错误。

应通过 partial 状态、truncated 字段及 warnings 表达实际限制。

不得向前端暴露：

- 内部异常堆栈。
- 敏感系统环境变量。
- 未经处理的完整 Git 错误输出。
- 不必要的本地系统信息。

## 25. 任务 04.19：前端 API 封装

新增：

frontend/src/api/commits.js

提供：

- getBranches()
- getCommits()
- getCommitDetail()
- getCommitParents()

新增：

frontend/src/api/changes.js

提供：

- createComparison()
- getComparisons()
- getComparison()
- getChangedFiles()
- getChangedFileDetail()
- deleteComparison()

复用 Phase 02 的 Axios 实例。

保持与后端实际接口契约一致。

Git 比较请求可以设置独立超时策略。

避免沿用不适合长时间比较操作的普通请求超时值。

不得自动重复提交创建比较请求。

## 26. 任务 04.20：Pinia 状态管理

### commits Store

管理：

- selectedProject
- selectedBranch
- branches
- commits
- currentCommit
- selectedBaseCommit
- selectedTargetCommit
- page
- pageSize
- total
- loading
- error

### changes Store

管理：

- compareMode
- currentComparison
- changedFiles
- selectedFile
- fileDiff
- statistics
- warnings
- loading
- error
- comparisonHistory

要求：

- 切换项目时清理旧项目状态。
- 切换分支时重新加载 Commit 列表。
- 防止旧请求覆盖新请求。
- 防止重复提交比较任务。
- 正确处理加载失败。
- 支持重新加载文件详情。
- 不将完整 Patch 长期保存到 localStorage。
- 不将前端缓存作为业务数据事实来源。

## 27. 任务 04.21：Git Commit 历史页面

文件：

frontend/src/views/commits/CommitHistory.vue

建议路由：

/projects/:projectId/commits

页面包含：

### 顶部区域

- 项目名称。
- 仓库路径。
- 当前仓库状态。
- 返回项目详情。
- 分支选择器。
- 刷新按钮。

### 筛选区域

- 提交信息搜索。
- SHA 搜索。
- 作者筛选。
- 时间范围筛选。

### Commit 列表

展示：

- 短 SHA。
- 提交摘要。
- 作者。
- 提交时间。
- 是否为合并提交。
- 是否为初始提交。

操作：

- 查看提交详情。
- 复制完整 SHA。
- 分析此次提交。
- 设为基准版本。
- 设为目标版本。

支持分页、加载状态、空仓库状态及异常提示。

不需要本期实现复杂 Git 分支拓扑图。

## 28. 任务 04.22：Commit 详情组件

文件：

frontend/src/components/git/CommitDetail.vue

展示：

- 完整 SHA。
- 完整提交信息。
- 作者。
- 作者时间。
- 提交者。
- 提交时间。
- 父提交列表。
- 是否为合并提交。
- 是否为初始提交。

提供：

- 复制 SHA。
- 查看父提交。
- 以该提交作为目标版本。
- 以该提交作为基准版本。
- 分析该提交引入的变更。

对于合并提交，应明确显示默认父提交及其他可选父提交。

## 29. 任务 04.23：Commit 比较选择页面

文件：

frontend/src/views/changes/ChangeAnalysis.vue

建议路由：

/changes

页面支持选择已注册项目。

提供两种比较模式：

### 分析单次提交

- 选择目标 Commit。
- 自动读取父提交。
- 合并提交时允许选择父提交。
- 初始提交时展示空文件树说明。

### 自定义版本比较

- 选择 Base Commit。
- 选择 Target Commit。
- 支持交换比较方向。
- 展示两个版本的摘要和提交时间。

提供开始比较按钮。

比较开始前必须确认：

- 已选择有效项目。
- 已选择有效目标 Commit。
- 自定义模式已选择有效基准 Commit。
- 父提交索引有效。
- 当前没有重复提交中的请求。

比较完成后跳转至变更详情页面。

## 30. 任务 04.24：代码变更详情页面

文件：

frontend/src/views/changes/ChangeDetail.vue

建议路由：

/changes/:comparisonId

页面采用三部分布局。

### 顶部比较信息

展示：

- 项目名称。
- Base Commit。
- Target Commit。
- 比较模式。
- 比较时间。
- 比较状态。
- 分析警告。

### 变更统计区域

展示：

- 变更文件总数。
- 新增文件数。
- 修改文件数。
- 删除文件数。
- 重命名文件数。
- 新增代码行数。
- 删除代码行数。
- 二进制文件数。

所有统计必须来自真实比较结果。

### 文件列表与 Diff 区域

左侧：

- 变更文件列表。
- 文件路径。
- 变更类型。
- 新增及删除行数。
- 文件搜索。
- 变更类型筛选。

右侧：

- 当前文件路径。
- 旧路径和新路径。
- 文件变更类型。
- 代码 Diff。
- Hunk 分段。
- 新旧行号。
- 文件警告。

文件详情按需加载，不一次性请求全部 Patch。

## 31. 任务 04.25：DiffViewer 组件

文件：

frontend/src/components/diff/DiffViewer.vue

实现类似 GitHub 的代码差异展示。

本期必须支持 Unified Diff 单栏模式。

左右并排 Split Diff 可以作为可选增强功能，但不得影响核心交付。

展示示例：

```diff
@@ -12,4 +12,5 @@
 def calculate_price(price):
-    return price
+    discount = 0.1
+    return price * (1 - discount)
```

界面要求：

- 新增行使用浅绿色背景。
- 删除行使用浅红色背景。
- 上下文行使用普通背景。
- Hunk 标题使用独立样式。
- 显示旧行号。
- 显示新行号。
- 使用等宽字体。
- 支持长代码横向滚动。
- 支持空行。
- 支持中文代码注释。
- 支持复制代码或 Patch。
- 支持大文件截断提示。
- 二进制文件显示明确说明。
- 无内容变化的重命名文件显示相应提示。

不得直接通过 v-html 渲染未经处理的仓库内容。

源代码必须作为不可信文本处理。

如果引入代码高亮工具，必须确保其输出不会导致 XSS。

不在本期引入重量级在线代码编辑器。

## 32. 任务 04.26：比较历史页面

文件：

frontend/src/views/changes/ChangeHistory.vue

建议路由：

/changes/history

展示：

- 项目名称。
- 基准版本。
- 目标版本。
- 比较模式。
- 变更文件数。
- 新增及删除行数。
- 比较状态。
- 创建时间。

支持：

- 按项目筛选。
- 分页。
- 查看比较详情。
- 删除比较记录。

历史结果必须使用保存时的确定版本和分析参数。

不得因当前分支 HEAD 变化而自动替换历史比较版本。

此页面仅展示 Git 比较历史，不等同于后续完整 Agent 分析历史。

## 33. 任务 04.27：项目管理页面集成

更新 Phase 03 项目详情页面。

启用以下业务入口：

- Git 提交历史。
- 代码变更分析。
- Git 比较历史。

从项目详情进入对应页面时，应自动携带当前项目 ID。

对于空仓库：

- 可以进入提交历史页面。
- 显示暂无提交。
- 禁用需要有效 Commit 的比较操作。

对于异常仓库：

- 提示仓库不可用。
- 不发起无效的实时 Git 分析。
- 允许查看已经保存的历史比较记录。

## 34. 任务 04.28：Dashboard 更新

在现有 Dashboard 中增加真实 Git 比较统计：

- 已保存的比较记录数量。
- 最近比较时间。
- 最近比较记录列表。

如果需要新增统计 API，应采用明确、轻量的接口设计。

不得使用虚假数据。

风险数量、Agent 执行次数、测试通过率等功能仍标注为待开发。

## 35. 任务 04.29：后端自动化测试

使用 pytest 和 tmp_path 创建独立 Git 测试仓库。

所有写入性 Git 操作仅允许发生在明确创建的临时测试仓库中。

### Git Commit 测试

覆盖：

- 普通 Commit。
- 初始 Commit。
- 多父提交。
- 空仓库。
- Detached HEAD。
- 中文提交信息。
- 多行提交信息。
- 无效 Commit SHA。
- 分支查询。
- Commit 分页。
- Commit 搜索。
- 时间筛选。

### Git Diff 测试

覆盖：

- 新增文件。
- 修改文件。
- 删除文件。
- 重命名文件。
- 复制文件检测。
- 二进制文件。
- 文件类型变化。
- 文件权限变化。
- 中文文件名。
- 空格文件名。
- 多文件变更。
- 多 Hunk。
- 无内容变化的重命名。
- 初始提交比较。
- 合并提交不同父提交比较。
- 自定义版本比较。
- 非祖先关系版本比较。
- 反向比较。
- 相同 Commit 比较。
- 超大 Patch。
- Git 操作超时。
- 无效仓库。

平台不支持的文件权限或符号链接测试，应记录跳过原因，不得伪造通过结果。

### Diff Parser 测试

覆盖：

- 新增行号。
- 删除行号。
- 上下文行号。
- 多 Hunk 行号。
- Hunk 行数省略。
- 空行。
- 文件末尾无换行符。
- CRLF。
- Unicode。
- 特殊字符。
- 元数据不计入行数。
- 截断 Patch 的明确处理。

### 数据库测试

覆盖：

- Commit 唯一约束。
- 比较记录创建。
- 变更文件持久化。
- 关联数据查询。
- 数据库迁移。
- 事务回滚。
- 项目删除关联处理。
- 比较记录删除。
- 历史数据重启后保留。

### API 测试

覆盖全部新增接口的：

- 正常请求。
- 无效参数。
- 不存在的项目。
- 不存在的 Commit。
- 无效父提交。
- 不存在的比较记录。
- 文件与比较记录关联错误。
- 仓库不可用。
- 分页边界。
- 比较超时。
- 部分分析结果。

执行：

```powershell
.\.venv\Scripts\python.exe -m pytest -v

.\.venv\Scripts\python.exe -m ruff check .

.\.venv\Scripts\python.exe -m ruff format --check .
```

确保前三期已有测试继续通过。

## 36. 任务 04.30：前端自动化测试

复用已有前端测试基础设施。

至少覆盖：

- 分支列表加载。
- Commit 历史加载。
- Commit 分页。
- Commit 搜索。
- Commit 详情展示。
- 空仓库状态。
- 父提交选择。
- 合并提交选择。
- 自定义版本比较。
- 交换比较方向。
- 重复提交防护。
- 比较失败处理。
- 变更统计展示。
- 文件列表筛选。
- Diff 行号展示。
- 二进制文件提示。
- 截断提示。
- 恶意 HTML 内容安全展示。
- 历史比较记录查询。
- 删除比较记录。

执行：

```powershell
npm run test

npm run build
```

保留已有前端测试。

## 37. 任务 04.31：实际前后端联调

创建独立临时 Git 测试项目。

构造多个真实 Commit，至少包含：

- 初始提交。
- 新增 Python 文件。
- 修改 Python 文件。
- 删除文件。
- 重命名文件。
- 二进制文件变更。

通过真实前端页面执行：

1. 注册临时 Git 项目。
2. 进入项目详情。
3. 查看分支列表。
4. 查看 Commit 历史。
5. 查看 Commit 详情。
6. 选择一个目标 Commit。
7. 使用默认父提交比较。
8. 查看变更统计。
9. 查看文件变更列表。
10. 查看代码 Diff。
11. 验证新旧行号。
12. 选择两个任意 Commit。
13. 执行自定义版本比较。
14. 交换版本并再次比较。
15. 查看历史比较记录。
16. 重启后端。
17. 确认历史比较记录仍然存在。
18. 删除比较记录。
19. 确认原始 Git 仓库未被修改。

比较前后应验证测试仓库的 HEAD、工作区内容及暂存区状态保持不变。

真实联调结果应与 Git 命令独立查询结果进行交叉验证。

如果无法使用真实浏览器，应明确记录 BLOCKED 或 NOT RUN。

不得使用 Mock 测试代替真实联调结果。

## 38. 任务 04.32：后续 Agent Tools 接口预留

本期不实现 Agent，但 Git 工具层必须能够被未来 Agent 模块复用。

建议形成以下稳定能力：

```python
get_repository_info(...)

list_commits(...)

get_commit(...)

get_commit_parents(...)

compare_commits(...)

get_changed_files(...)

get_file_diff(...)
```

设计要求：

- 输入参数明确。
- 返回结构化数据。
- 不依赖 HTTP 请求对象。
- 不依赖前端状态。
- 不直接依赖 LangChain。
- 具备明确异常类型。
- 支持独立单元测试。
- 支持后续 Pydantic Tool Schema 封装。

未来 Phase 08 可以将上述函数封装为 LangChain Tools。

未来 Phase 09 可以由 Code Analyzer Agent 和 Dependency Agent 调用。

本期不得提前使用 @tool 装饰器或创建 Agent 工作流。

## 39. 任务 04.33：开发文档更新

新增：

docs/architecture/git-analysis-design.md

内容包含：

- Git 工具层设计。
- Commit 数据结构。
- 分支读取机制。
- 父提交比较机制。
- 自定义比较机制。
- 初始提交处理。
- 合并提交处理。
- Git Diff 解析机制。
- Diff Hunk 行号计算。
- 文件变更分类。
- 数据持久化设计。
- 性能限制。
- Git 安全策略。
- 后续 Agent Tools 接入方式。

更新：

- README.md
- docs/architecture/database-design.md

说明新增功能、API、数据库迁移、配置项、测试方式及当前限制。

不得在文档中记录用户真实私有仓库内容、作者邮箱或敏感路径。

## 40. 本期验收标准

| 编号 | 验收项目 | 验收要求 |
|---|---|---|
| AC-01 | 前置检查 | 已检查前三期成果 |
| AC-02 | 分支读取 | 正确获取 Git 分支 |
| AC-03 | Commit 历史 | 正确读取真实提交 |
| AC-04 | Commit 详情 | 元数据完整准确 |
| AC-05 | Commit 分页 | 正常运行 |
| AC-06 | Commit 搜索 | 正常运行 |
| AC-07 | 父提交读取 | 正确识别父提交 |
| AC-08 | 默认比较 | 第一父提交比较正确 |
| AC-09 | 自定义比较 | 任意两个版本比较正确 |
| AC-10 | 初始提交 | 空文件树比较正确 |
| AC-11 | 合并提交 | 支持选择父提交 |
| AC-12 | 相同版本 | 返回有效空差异 |
| AC-13 | 反向比较 | 新增删除方向正确 |
| AC-14 | 新增文件 | 正确识别 |
| AC-15 | 修改文件 | 正确识别 |
| AC-16 | 删除文件 | 正确识别 |
| AC-17 | 重命名文件 | 正确识别 |
| AC-18 | 复制检测 | 行为及限制明确 |
| AC-19 | 二进制文件 | 不伪造文本差异 |
| AC-20 | 特殊路径 | 支持中文及空格 |
| AC-21 | Hunk 解析 | 结构化结果正确 |
| AC-22 | 行号解析 | 新旧行号正确 |
| AC-23 | 变更统计 | 与真实 Git 结果一致 |
| AC-24 | 数据库迁移 | 成功且保留已有数据 |
| AC-25 | 数据持久化 | 比较结果可重新查询 |
| AC-26 | Commit API | 正常运行 |
| AC-27 | 比较 API | 正常运行 |
| AC-28 | Commit 历史页面 | 正常展示 |
| AC-29 | 版本选择页面 | 正常运行 |
| AC-30 | DiffViewer | 正确展示代码差异 |
| AC-31 | 文件筛选 | 正常运行 |
| AC-32 | 比较历史 | 正常查询 |
| AC-33 | 项目页面集成 | 入口正常 |
| AC-34 | Dashboard | 真实数据展示 |
| AC-35 | 性能限制 | 超限行为明确 |
| AC-36 | 超时处理 | 有效清理资源 |
| AC-37 | Git 安全 | 原始仓库未被修改 |
| AC-38 | 前端安全 | 不可信代码安全渲染 |
| AC-39 | 后端测试 | 已定义测试通过 |
| AC-40 | Ruff | 检查及格式验证通过 |
| AC-41 | 前端测试 | 已定义测试通过 |
| AC-42 | 前端构建 | 构建成功 |
| AC-43 | 实际联调 | 完整业务流程验证 |
| AC-44 | 工具复用 | Git 工具独立可调用 |
| AC-45 | 配置规范 | 未创建 dotenv 文件 |
| AC-46 | 开发文档 | 已更新 |
| AC-47 | 开发总结 | 已生成 |
| AC-48 | 阶段范围 | 未提前实现 AST 或 Agent |

验收状态统一使用：

- PASS
- FAIL
- BLOCKED
- NOT RUN

每项必须记录真实验证依据。

## 41. 本期禁止事项

- 禁止创建 .env 或 .env.example。
- 禁止修改用户系统环境变量。
- 禁止硬编码敏感信息。
- 禁止修改用户原始 Git 仓库。
- 禁止自动切换 Git 分支。
- 禁止执行被分析项目代码。
- 禁止自动执行 Git 网络操作。
- 禁止绕过 Git 安全机制。
- 禁止删除正式数据库。
- 禁止无限制读取大型仓库。
- 禁止伪造 Git Diff。
- 禁止伪造代码变更统计。
- 禁止伪造测试结果。
- 禁止提前实现 AST。
- 禁止提前实现 LangChain 或 LangGraph。
- 禁止提前实现 AI 风险分析。
- 禁止擅自 Git Commit 或 Push。
- 禁止为了通过测试而绕过实际功能。

## 42. 本期最终交付

生成：

docs/acceptance/Phase-04-summary.md

开发总结必须包含：

### 42.1 前置阶段检查

- 前三期实际检查结果。
- 已发现的遗留问题。
- 本期是否修改已有模块。
- 修改原因及影响范围。

### 42.2 实际完成内容

说明已经实现的 Git 管理和代码差异分析功能。

### 42.3 文件变更清单

列出新增及修改文件和职责。

### 42.4 Git 工具设计

说明：

- 分支读取。
- Commit 读取。
- 版本解析。
- Git Diff。
- Diff Parser。
- 结构化输出。
- 性能限制。
- 安全机制。

### 42.5 数据库设计

记录：

- commits 表。
- change_comparisons 表。
- change_files 表。
- 索引及约束。
- 迁移版本。

### 42.6 API 接口

列出实际接口及请求响应结构。

### 42.7 前端功能

记录：

- Commit 历史页面。
- Commit 详情。
- 版本选择。
- 代码差异页面。
- DiffViewer。
- 比较历史。
- Dashboard 更新。

### 42.8 实际测试结果

记录：

- 后端测试数量。
- 后端测试通过数量。
- 前端测试数量。
- 前端测试通过数量。
- 失败及跳过数量。
- Ruff 检查结果。
- 前端构建结果。
- 数据库迁移结果。
- 实际联调结果。
- Git 仓库只读验证结果。

### 42.9 验收结果

逐项填写 AC-01 至 AC-48 的验收状态和验证依据。

### 42.10 已知问题

记录：

- 尚未实现的能力。
- 大型仓库限制。
- 特殊文件限制。
- Git 版本兼容问题。
- 环境阻塞。
- 未完成测试。

### 42.11 下一阶段

Phase 05 — AST 代码结构分析。

本期完成后停止开发，等待用户确认。

## 43. Codex 最终执行指令

请完整阅读 AGENTS.md 和本开发任务书。

首先检查前三期实际开发成果，然后按照以下顺序开展开发：

1. 检查现有工程。
2. 完善 Git 工具层。
3. 实现 Git 分支读取。
4. 实现 Commit 历史读取。
5. 实现 Commit 详情读取。
6. 实现版本解析。
7. 实现父提交比较。
8. 实现自定义版本比较。
9. 实现 Git Diff。
10. 实现 Diff Hunk 解析。
11. 实现文件级结构化数据。
12. 实现变更统计。
13. 实现数据库模型。
14. 完成 Alembic 数据库迁移。
15. 实现数据访问层。
16. 实现业务服务层。
17. 实现 Commit API。
18. 实现比较 API。
19. 完成后端自动化测试。
20. 实现前端 API 封装。
21. 实现 Pinia 状态管理。
22. 实现 Commit 历史页面。
23. 实现 Commit 详情组件。
24. 实现版本选择页面。
25. 实现代码差异展示页面。
26. 实现 DiffViewer。
27. 实现比较历史页面。
28. 更新项目管理页面。
29. 更新 Dashboard。
30. 完成前后端实际联调。
31. 执行全部自动化测试。
32. 执行 Ruff 和前端构建。
33. 更新项目文档。
34. 逐项完成验收。
35. 生成 Phase-04-summary.md。

请实际执行开发任务，不要仅输出代码示例。

最终交付一个能够读取本地 Git Commit 历史、选择任意两个版本、计算真实代码差异、提取结构化文件和行级变更信息，并通过 Vue 3 页面展示分析结果的完整 Git 代码变更分析模块。

所有 Git 工具必须具备独立复用能力，为后续 AST 分析和 AI Agent Tool Calling 提供基础。

完成 Phase 04 后停止开发，不得提前进入 Phase 05。

现在开始执行 Phase 04。
