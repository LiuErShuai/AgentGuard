# AgentGuard V1.0 — Phase 09 LangGraph 多 Agent 工作流编排开发任务书

**开发阶段：** Phase 09  
**阶段名称：** LangGraph Multi-Agent Workflow Orchestration  
**项目名称：** AgentGuard  
**前置阶段：** Phase 01～08  
**核心技术：** LangGraph 1.x、LangChain 1.x、DeepSeek API  
**后端：** Python 3.11+、FastAPI、Pydantic 2.x  
**前端：** Vue 3、JavaScript ES6+、Element Plus  
**数据库：** SQLite、SQLAlchemy  
**向量数据库：** ChromaDB  
**测试：** pytest、unittest.mock、Ruff

---

# 1. 项目背景与本期目标

## 1.1 项目背景

AgentGuard 是一个面向代码变更安全分析的 AI Agent 系统。

前八期已经完成或规划建立以下基础能力：

| 阶段 | 核心能力 |
|---|---|
| Phase 01 | 基础工程初始化 |
| Phase 02 | 项目管理与基础业务能力 |
| Phase 03 | 基础代码分析能力 |
| Phase 04 | Git Diff 与代码变更分析 |
| Phase 05 | Python AST 结构分析 |
| Phase 06 | NetworkX 模块依赖分析 |
| Phase 07 | ChromaDB + RAG 知识库 |
| Phase 08 | DeepSeek + LangChain 1.x 大模型基础设施 |

Phase 08 已经建立统一的大模型调用层。

本期不重复开发前八期功能，而是在现有基础设施上建立多 Agent 工作流。

## 1.2 本期核心目标

使用 LangGraph 1.x 建立 AgentGuard 的多 Agent 协作系统。

必须实现：

1. LangGraph 1.x 集成。
2. StateGraph 工作流。
3. Agent State 状态管理。
4. Supervisor Agent。
5. 多专业 Agent 注册与管理。
6. Agent 独立 Prompt。
7. Agent 独立工具权限。
8. Agent 任务规划。
9. Conditional Edges 条件路由。
10. 多 Agent 并行执行。
11. Agent 结果汇总。
12. Agent 之间的数据传递。
13. 结构化 Agent 输出。
14. Agent 结果验证。
15. Evidence 证据管理。
16. 风险分析工作流。
17. Agent 失败重试。
18. 工作流异常恢复。
19. Checkpoint 状态保存。
20. Workflow 暂停与恢复。
21. Human-in-the-loop 基础机制。
22. SSE 工作流进度推送。
23. 工作流执行日志。
24. Agent 执行记录。
25. Token Usage 汇总。
26. 工作流可视化。
27. 自动化测试。

## 1.3 本期开发边界

本期重点建设多 Agent 工作流，不开发以下功能：

- 不开发自动修改源代码功能。
- 不开发自动 Git Commit。
- 不开发自动 Git Push。
- 不开发自动执行修复命令。
- 不开发完整代码修复 Agent。
- 不开发复杂审批中心。
- 不开发生产级多人协作审批。
- 不重复实现 Phase 08 的 LLM Service。
- 不重复实现 Phase 08 的 Tool Registry。
- 不重复实现 Phase 07 的 RAG。
- 不提前开发后续阶段的完整安全报告和修复闭环。

所有 Agent 本期只允许读取已有分析数据，执行受控分析和生成建议。

---

# 2. 核心技术架构

## 2.1 技术选型

### LangGraph 1.x

重点使用：

- StateGraph
- START
- END
- Nodes
- Edges
- Conditional Edges
- Send
- Command
- Agent State
- Reducers
- Checkpoint
- Thread ID
- Graph Compilation
- Async Invoke
- Async Streaming
- Interrupt
- Resume

### LangChain 1.x

复用 Phase 08：

- LLMService
- Model Manager
- DeepSeek Provider
- Prompt Registry
- Structured Output
- Pydantic Schema
- Tool Registry
- Tool Executor
- UsageTracker

禁止在各个 Agent 中重复创建 ChatOpenAI 或 DeepSeek 客户端。

所有模型调用统一经过 Phase 08 的 LLMService。

## 2.2 整体架构

```text
                    Vue 3 Frontend
                           |
                           v
                     FastAPI API
                           |
                           v
                  Workflow Service
                           |
                           v
                  LangGraph Runtime
                           |
                           v
                   Supervisor Agent
                           |
                           v
                  Analysis Planner
                           |
                           v
                  Conditional Router
                           |
           +---------------+----------------+
           |               |                |
           v               v                v
     Change Agent     AST Agent       Dependency Agent
           |               |                |
           +---------------+----------------+
                           |
             +-------------+-------------+
             |                           |
             v                           v
       Knowledge Agent              Test Agent
             |                           |
             +-------------+-------------+
                           |
                           v
                    Result Aggregator
                           |
                           v
                  Evidence Validator
                           |
                           v
                 Risk Assessment Agent
                           |
                           v
                    Review Agent
                           |
                           v
                   Quality Validator
                           |
                           v
                    Final Report
                           |
                           v
                      SQLite
```

所有 Agent 共用一个有状态工作流，但拥有独立的任务定义、Prompt、输出 Schema 和工具权限。

---

# 3. 多 Agent 角色设计

本期必须实现以下八个 Agent 角色。

## 3.1 Supervisor Agent（主管 Agent）

<badge>核心调度角色</badge>

职责：

1. 接收用户分析任务。
2. 确认项目和 Git 变更记录。
3. 判断分析任务类型。
4. 生成分析计划。
5. 决定需要调用哪些专业 Agent。
6. 分配 Agent 任务。
7. 控制并行执行。
8. 汇总执行状态。
9. 处理 Agent 失败。
10. 判断是否需要补充分析。
11. 决定下一步工作流路由。

Supervisor 不负责直接执行所有专业分析。

Supervisor 使用 Structured Output 返回 AnalysisPlan。

定义：

```python
class AnalysisPlan(BaseModel):
    analysis_goal: str

    required_agents: list[str]

    priority: str

    analysis_scope: list[str]

    required_evidence: list[str]

    limitations: list[str]
```

必须对模型返回的 Agent 名称进行白名单验证。

模型不能任意创建 Agent 或指定不存在的工作流节点。

## 3.2 Change Analysis Agent（代码变更分析 Agent）

职责：

- 分析 Git Diff。
- 识别修改文件。
- 总结新增代码。
- 总结删除代码。
- 分析代码变更目的。
- 识别关键修改函数。
- 识别可能影响业务逻辑的修改。
- 生成代码变更摘要。

复用 Phase 04 和 Phase 08 的能力。

允许调用：

- get_git_diff。
- get_changed_files。
- get_commit_info。
- get_file_symbols。

输出 Schema：

```python
class ChangeAnalysisResult(BaseModel):
    summary: str

    change_type: str

    changed_files: list[str]

    changed_symbols: list[str]

    key_changes: list[dict]

    evidence_refs: list[str]

    limitations: list[str]
```

不得将模型推测的代码行为当成真实执行结果。

## 3.3 Code Structure Agent（代码结构分析 Agent）

职责：

- 分析修改函数。
- 分析修改类。
- 分析导入关系。
- 分析函数调用关系。
- 识别关键代码结构。
- 分析函数之间的调用影响。
- 提取相关代码上下文。

复用 Phase 05 AST 服务。

允许调用：

- get_file_symbols。
- get_function_definition。
- get_class_definition。
- get_import_references。
- get_call_references。
- get_source_snippet。

输出 Schema：

```python
class CodeStructureResult(BaseModel):
    affected_modules: list[str]

    affected_classes: list[str]

    affected_functions: list[str]

    import_changes: list[dict]

    call_relationships: list[dict]

    evidence_refs: list[str]

    limitations: list[str]
```

## 3.4 Dependency Impact Agent（依赖影响分析 Agent）

职责：

- 分析模块依赖关系。
- 查找直接依赖。
- 查找间接依赖。
- 分析依赖传播路径。
- 识别循环依赖。
- 识别潜在影响范围。
- 找出可能受到变更影响的模块。

复用 Phase 06 NetworkX 服务。

允许调用：

- get_dependency_summary。
- get_direct_dependents。
- get_transitive_impact。
- find_dependency_path。
- get_circular_dependencies。

输出 Schema：

```python
class DependencyImpactResult(BaseModel):
    affected_modules: list[str]

    direct_dependents: list[str]

    transitive_dependents: list[str]

    dependency_paths: list[dict]

    circular_dependencies: list[dict]

    impact_summary: str

    evidence_refs: list[str]

    limitations: list[str]
```

必须保留依赖分析对应的项目和 Commit 版本。

## 3.5 Knowledge Agent（知识检索 Agent）

职责：

- 根据代码变更生成检索问题。
- 检索项目知识库。
- 查找相关代码片段。
- 检索相关历史文档。
- 检索已有架构说明。
- 查找相关代码规范。
- 整理证据和来源。

复用 Phase 07 ChromaDB + RAG 服务。

允许调用：

- search_project_knowledge。
- get_knowledge_document。
- get_related_code_chunks。

输出 Schema：

```python
class KnowledgeResult(BaseModel):
    retrieved_documents: list[dict]

    related_code: list[dict]

    relevant_rules: list[dict]

    evidence_refs: list[str]

    retrieval_summary: str

    limitations: list[str]
```

要求：

- 保留原始文档 ID。
- 保留来源文件。
- 保留 Commit SHA。
- 保留 Chunk ID。
- 保留检索相关度信息（如果已有接口提供）。
- 无检索结果时明确返回空结果。
- 不允许伪造知识库内容。

如果 Phase 07 实际接口不可用，Knowledge Agent 标记为 BLOCKED，不得使用 Mock 结果冒充真实检索。

## 3.6 Test Impact Agent（测试影响分析 Agent）

职责：

- 根据修改文件查找相关测试文件。
- 根据修改函数查找可能关联的测试。
- 根据依赖关系识别受影响测试范围。
- 判断是否缺少对应测试。
- 生成测试建议。
- 识别潜在回归测试范围。

允许复用：

- Git Tools。
- AST Tools。
- Dependency Tools。
- Source Tools。

本期不要求新增完整测试执行 Agent。

不允许为了判断测试覆盖情况而自动执行任意 Shell 命令。

输出 Schema：

```python
class TestImpactResult(BaseModel):
    related_test_files: list[str]

    affected_test_cases: list[dict]

    missing_test_coverage: list[dict]

    recommended_tests: list[str]

    regression_scope: list[str]

    evidence_refs: list[str]

    limitations: list[str]
```

注意：

如果没有真实测试映射关系，只能将测试文件标记为候选，不得声称已经证明测试覆盖关系。

## 3.7 Risk Assessment Agent（风险评估 Agent）

<badge color="info">核心分析角色</badge>

综合前面专业 Agent 的结果，进行代码变更风险评估。

分析维度：

1. 代码修改范围。
2. 关键函数变更。
3. 模块依赖影响。
4. 核心业务逻辑影响。
5. 数据结构变化。
6. 接口变化。
7. 安全敏感代码变化。
8. 测试覆盖不足。
9. 项目知识库中的相关规范。
10. 证据充分程度。

风险分类建议：

| 风险类型 | 说明 |
|---|---|
| LOGIC_CHANGE | 业务逻辑变更 |
| DEPENDENCY_IMPACT | 依赖影响 |
| API_CHANGE | 接口变更 |
| DATA_CHANGE | 数据结构或数据处理变更 |
| SECURITY_CHANGE | 安全敏感代码变更 |
| TEST_GAP | 测试覆盖不足 |
| CONFIG_CHANGE | 配置变更 |
| UNKNOWN | 无法确定的风险 |

风险等级：

- LOW。
- MEDIUM。
- HIGH。
- CRITICAL。
- UNKNOWN。

输出 Schema：

```python
class RiskFinding(BaseModel):
    finding_id: str

    title: str

    category: str

    severity: str

    description: str

    affected_files: list[str]

    affected_symbols: list[str]

    evidence_refs: list[str]

    recommendations: list[str]

    limitations: list[str]
```

风险评估要求：

- 每项具体风险必须关联证据。
- 不允许凭空生成文件路径。
- 不允许凭空生成函数名称。
- 不允许将模型推测包装成确定事实。
- 不允许因为没有发现风险就断言代码绝对安全。
- 证据不足时允许输出 UNKNOWN。
- 风险等级必须有明确的判定依据。

另外实现 RiskPolicyEngine。

由确定性规则检查模型输出，负责：

- 证据引用验证。
- 风险等级合法性。
- 关键安全规则。
- 必须检查的风险类别。
- 风险结果一致性。
- 缺失信息检测。

不能完全依赖大模型自行决定最终风险。

## 3.8 Review Agent（审查 Agent）

职责：

- 检查 Risk Assessment 结果。
- 检查证据是否存在。
- 检查文件路径是否正确。
- 检查函数和模块是否真实存在。
- 检查风险描述是否有证据支持。
- 检查重复风险。
- 检查结论之间是否矛盾。
- 检查分析是否遗漏必要内容。
- 生成最终质量评价。

输出 Schema：

```python
class ReviewResult(BaseModel):
    passed: bool

    quality_level: str

    verified_findings: list[str]

    rejected_findings: list[str]

    missing_evidence: list[str]

    inconsistencies: list[str]

    required_followups: list[str]

    summary: str
```

如果 Review 不通过：

- 允许有限次数重新分析。
- 不允许无限循环。
- 无法修复时返回 PARTIAL。
- 必须记录失败原因。

---

# 4. LangGraph 工作流设计

## 4.1 工作流节点

必须建立以下 Graph Nodes：

| Node | 功能 |
|---|---|
| validate_request | 验证请求参数 |
| load_analysis_context | 加载已有分析数据 |
| supervisor_planner | Supervisor 生成分析计划 |
| dispatch_agents | 分发专业 Agent |
| specialist_worker | 执行指定专业 Agent |
| aggregate_results | 汇总 Agent 输出 |
| evidence_validator | 验证证据引用 |
| risk_assessment | 综合风险评估 |
| review_agent | 结果质量审查 |
| targeted_reanalysis | 补充分析 |
| pause_for_review | 可选人工暂停节点 |
| finalize_report | 生成最终结果 |
| handle_failure | 统一失败处理 |

## 4.2 工作流流程

```text
START
  |
  v
validate_request
  |
  v
load_analysis_context
  |
  v
supervisor_planner
  |
  v
dispatch_agents
  |
  +------------------------------+
  |                              |
  v                              v
specialist_worker          parallel execution
  |
  +------------------------------+
  |
  v
aggregate_results
  |
  v
evidence_validator
  |
  v
risk_assessment
  |
  v
review_agent
  |
  v
conditional_router
  |
  +--------------------+
  |                    |
  v                    v
PASS                 FAIL
  |                    |
  v                    v
finalize_report   targeted_reanalysis
  |                    |
  v                    +----> dispatch_agents
 END
```

补充要求：

- 并行 Agent 完成后才能进入汇总节点。
- 证据校验必须在风险评估前执行。
- 风险评估必须读取所有必要的专业 Agent 结果。
- Review 不通过时允许有限次数补充分析。
- 达到最大重试次数后，输出部分结果和明确限制。

## 4.3 并行 Agent 执行

优先使用 LangGraph 的 Send 实现动态任务分发。

Supervisor 返回：

```json
{
  "required_agents": [
    "change_analysis",
    "code_structure",
    "dependency_impact",
    "knowledge",
    "test_impact"
  ]
}
```

Router 必须：

1. 验证 Agent 名称。
2. 验证 Agent 是否启用。
3. 检查当前任务权限。
4. 生成 Send 任务。
5. 限制并发数量。
6. 保留每个 Agent 的执行状态。
7. 等待必要的并行任务完成。

不同 Agent 的结果必须通过 State Reducer 安全合并。

不得让多个并行 Agent 无保护地覆盖同一个 State 字段。

## 4.4 Conditional Edges

必须实现条件路由。

至少包括：

- 根据分析计划选择 Agent。
- 根据 Agent 执行结果决定是否继续。
- 根据证据完整性决定是否补充检索。
- 根据 Review 结果决定是否重新分析。
- 根据最大重试次数决定是否结束。
- 根据工作流状态决定是否进入暂停节点。

路由必须有明确的白名单目标。

禁止模型直接控制任意 Graph Node。

## 4.5 StateGraph 代码结构

建立统一工作流构建入口：

```python
from langgraph.graph import StateGraph, START, END

def build_change_safety_graph(
    checkpointer=None
):
    builder = StateGraph(AgentGuardState)

    builder.add_node(
        "validate_request",
        validate_request_node
    )

    builder.add_node(
        "load_analysis_context",
        load_context_node
    )

    builder.add_node(
        "supervisor_planner",
        supervisor_planner_node
    )

    builder.add_node(
        "specialist_worker",
        specialist_worker_node
    )

    builder.add_node(
        "aggregate_results",
        aggregate_results_node
    )

    builder.add_node(
        "evidence_validator",
        evidence_validator_node
    )

    builder.add_node(
        "risk_assessment",
        risk_assessment_node
    )

    builder.add_node(
        "review_agent",
        review_agent_node
    )

    builder.add_node(
        "targeted_reanalysis",
        targeted_reanalysis_node
    )

    builder.add_node(
        "finalize_report",
        finalize_report_node
    )

    builder.add_edge(
        START,
        "validate_request"
    )

    builder.add_edge(
        "validate_request",
        "load_analysis_context"
    )

    builder.add_edge(
        "load_analysis_context",
        "supervisor_planner"
    )

    # 按实际实现添加 Send 动态分发、
    # 汇总节点和条件路由。

    return builder.compile(
        checkpointer=checkpointer
    )
```

以上仅作为结构示例。

Codex 必须完成真实节点、边、路由、Reducer 和编译逻辑，不允许只创建空函数。

注意：

同一个节点的路由逻辑要统一使用 Conditional Edges 或 Command，不得无意中同时配置静态边和动态路由，导致两个路径都被执行。

---

# 5. Agent State 状态管理

## 5.1 AgentGuardState

建立统一 TypedDict State。

建议字段：

```python
from typing import TypedDict, Annotated
import operator


class AgentGuardState(TypedDict, total=False):

    workflow_run_id: str

    project_id: int

    comparison_id: int

    commit_sha: str

    user_request: str

    analysis_scope: list[str]

    analysis_context: dict

    analysis_plan: dict

    agent_tasks: list[dict]

    agent_findings: Annotated[
        list[dict],
        operator.add
    ]

    evidence_registry: Annotated[
        list[dict],
        operator.add
    ]

    risk_findings: list[dict]

    review_result: dict

    retry_count: int

    current_stage: str

    workflow_status: str

    errors: Annotated[
        list[dict],
        operator.add
    ]

    warnings: Annotated[
        list[dict],
        operator.add
    ]

    final_report: dict
```

实际实现必须根据项目现有 Pydantic Schema 调整。

## 5.2 State 设计要求

- State 必须可序列化。
- 不允许保存 API Key。
- 不允许保存完整模型客户端。
- 不允许保存数据库 Session。
- 不允许保存不可序列化对象。
- 不允许将整个代码仓库写入 State。
- 大型代码内容使用现有数据 ID 引用。
- 必须保留 project_id。
- 必须保留 comparison_id。
- 必须保留 commit_sha。
- 必须保留证据来源。
- 必须区分 Agent 原始结果和最终结果。

## 5.3 Reducer

对于并行 Agent：

- findings 使用安全的列表 Reducer。
- evidence_registry 使用安全的列表 Reducer。
- errors 使用安全的列表 Reducer。
- warnings 使用安全的列表 Reducer。

对于 status、current_stage 等单写入字段，必须避免并行写冲突。

汇总时执行去重和数据校验。

---

# 6. Agent 注册中心

新增：

```text
backend/app/agents/
├── __init__.py
├── base.py
├── registry.py
├── manager.py
├── runtime.py
├── schemas.py
├── exceptions.py
│
├── supervisor/
│   ├── __init__.py
│   ├── agent.py
│   └── prompts.py
│
├── change_analysis/
│   ├── __init__.py
│   ├── agent.py
│   ├── schemas.py
│   └── prompts.py
│
├── code_structure/
│   ├── __init__.py
│   ├── agent.py
│   ├── schemas.py
│   └── prompts.py
│
├── dependency_impact/
│   ├── __init__.py
│   ├── agent.py
│   ├── schemas.py
│   └── prompts.py
│
├── knowledge/
│   ├── __init__.py
│   ├── agent.py
│   ├── schemas.py
│   └── prompts.py
│
├── test_impact/
│   ├── __init__.py
│   ├── agent.py
│   ├── schemas.py
│   └── prompts.py
│
├── risk_assessment/
│   ├── __init__.py
│   ├── agent.py
│   ├── schemas.py
│   └── prompts.py
│
└── review/
    ├── __init__.py
    ├── agent.py
    ├── schemas.py
    └── prompts.py
```

目录可以根据现有项目调整。

## 6.1 BaseAgent

统一 Agent 接口：

```python
class BaseAgent:

    name: str

    description: str

    allowed_tools: list[str]

    output_schema = None

    async def execute(
        self,
        state,
        context
    ):
        raise NotImplementedError
```

每个 Agent 必须实现：

- 独立角色。
- 独立 Prompt。
- 独立输出 Schema。
- 独立工具白名单。
- 执行时间统计。
- Token 统计。
- 异常处理。
- 结果验证。

## 6.2 AgentRegistry

提供：

```python
register_agent()
unregister_agent()
get_agent()
list_agents()
get_enabled_agents()
validate_agent()
```

要求：

- Agent 名称唯一。
- Agent 注册可追踪。
- Agent 可以启用和禁用。
- Agent 不能绕过注册中心。
- Supervisor 只能调度注册过的 Agent。

---

# 7. Agent 与 Phase 08 集成

这是本期的核心集成要求。

## 7.1 统一 LLMService

所有 Agent 通过 Phase 08 的 LLMService 调用 DeepSeek。

禁止：

- Agent 自行创建 ChatOpenAI。
- Agent 自行保存 API Key。
- Agent 绕过 Prompt Registry。
- Agent 绕过 Structured Output。
- Agent 绕过 Tool Registry。

## 7.2 Prompt 管理

每个 Agent 必须有独立 Prompt。

例如：

- supervisor_planner。
- change_analysis。
- code_structure。
- dependency_impact。
- knowledge_retrieval。
- test_impact。
- risk_assessment。
- review_validation。

记录：

- prompt_id。
- prompt_version。
- agent_name。
- model_name。
- request_id。

## 7.3 Tool 权限隔离

每个 Agent 只能使用允许的工具。

| Agent | 允许工具 |
|---|---|
| Supervisor | 不直接访问业务工具 |
| Change Analysis | Git Tools |
| Code Structure | AST Tools、Source Tools |
| Dependency Impact | Dependency Tools |
| Knowledge | Knowledge Tools |
| Test Impact | AST Tools、Git Tools、Dependency Tools |
| Risk Assessment | 不直接执行业务工具 |
| Review | 只读取证据和分析结果 |

所有工具调用仍然必须通过 Phase 08 的 Tool Registry 和 Tool Executor。

本期不增加 WRITE 和 EXECUTE 权限。

---

# 8. Evidence 证据管理系统

AgentGuard 的分析结果必须能够追溯。

建立统一 Evidence 模型：

```python
class Evidence(BaseModel):

    evidence_id: str

    project_id: int

    source_type: str

    source_id: str

    file_path: str | None = None

    symbol_name: str | None = None

    commit_sha: str | None = None

    content_summary: str

    metadata: dict = {}
```

source_type 包括：

- GIT_DIFF。
- AST.
- DEPENDENCY。
- KNOWLEDGE。
- TEST。
- SOURCE。

要求：

1. 每个证据具有唯一 ID。
2. 记录来源类型。
3. 记录来源数据 ID。
4. 记录项目 ID。
5. 记录 Commit SHA。
6. 记录文件路径（适用时）。
7. 记录对应函数或类（适用时）。
8. 记录简要内容。
9. 记录来源元数据。

所有风险发现必须引用 Evidence ID。

Evidence Validator 必须检查：

- Evidence 是否真实存在。
- Evidence 是否属于当前项目。
- Evidence 是否属于当前 Commit 或对应有效分析快照。
- 引用是否匹配实际分析结果。
- 文件路径是否真实存在。
- 是否存在重复证据。
- 是否存在无效引用。

不得让模型自行编造 Evidence ID。

---

# 9. Checkpoint 与工作流持久化

## 9.1 Checkpoint

使用 LangGraph Checkpoint 实现工作流状态保存。

优先使用：

- langgraph-checkpoint-sqlite。
- AsyncSqliteSaver。
- aiosqlite。

本地开发环境继续使用 SQLite。

建议将工作流 Checkpoint 数据库与现有业务数据库分开存储，避免混淆业务数据和图状态数据。

建议环境变量：

| 环境变量 | 用途 | 建议值 |
|---|---|---|
| AGENTGUARD_LANGGRAPH_CHECKPOINT_DB_PATH | Checkpoint 数据库路径 | 项目现有 data 目录下的独立数据库 |
| AGENTGUARD_LANGGRAPH_MAX_PARALLEL_AGENTS | 最大并行 Agent 数 | 4 |
| AGENTGUARD_LANGGRAPH_MAX_RETRIES | 工作流重试次数 | 2 |
| AGENTGUARD_LANGGRAPH_MAX_REANALYSIS | 补充分析次数 | 1 |
| AGENTGUARD_LANGGRAPH_ENABLE_REVIEW_INTERRUPT | 是否启用人工暂停 | false |
| LANGGRAPH_STRICT_MSGPACK | 严格序列化模式 | true |

所有配置通过 Windows 系统环境变量管理。

禁止创建 .env 文件。

注意：

SQLite Checkpoint 适用于本地和轻量部署。未来如果转向多实例、高并发生产环境，需要评估 PostgreSQL Checkpoint。

## 9.2 Thread ID

每个工作流必须具有唯一 Thread ID。

建议：

```python
config = {
    "configurable": {
        "thread_id": workflow_run_id
    }
}
```

要求：

- 一个工作流运行对应一个唯一 ID。
- 运行 ID 与项目、用户、任务建立关联。
- 不允许用户通过随意提交 Thread ID 读取其他人的状态。
- 必须验证运行记录所有权。
- 支持查询当前状态。
- 支持查询历史 Checkpoint。
- 支持失败后恢复。
- 支持工作流暂停后恢复。

## 9.3 Checkpoint 恢复

必须测试：

1. 正常工作流运行。
2. 中间节点保存状态。
3. 模拟进程中断。
4. 使用相同 Thread ID 恢复。
5. 验证已完成节点不重复执行。
6. 验证后续节点正常继续。
7. 验证历史状态可查询。

对可能产生外部副作用的操作，必须采用幂等设计。

本期只开放只读工具，不得借助 Checkpoint 恢复重复执行具有写入副作用的操作。

## 9.4 Checkpoint 安全

- 不保存 API Key。
- 不保存完整请求头。
- 限制 State 中的源代码内容。
- 使用严格序列化配置。
- 限制 Checkpoint 数据访问权限。
- 提供数据保留和清理策略。
- 评估敏感项目代码的本地存储保护。

---

# 10. Human-in-the-loop 基础机制

本期实现 LangGraph Interrupt 和 Resume 基础能力。

主要用途：

- 分析任务需要补充输入。
- 关键分析结果需要人工查看。
- 工作流需要暂停。
- 开发人员需要手动恢复工作流。

使用：

- interrupt()
- Command(resume=...)
- Checkpoint
- Thread ID

实现：

```text
Agent Workflow
      |
      v
Pause Node
      |
      v
interrupt()
      |
      v
Checkpoint 保存
      |
      v
等待人工输入
      |
      v
Resume API
      |
      v
Command(resume=...)
      |
      v
继续执行
```

本期只完成通用暂停与恢复基础能力。

不开发完整审批权限、审批历史、多人会签和代码修复授权。

必须注意：

- Resume 使用原来的 Thread ID。
- Resume 输入必须经过 Pydantic 校验。
- 暂停节点在 interrupt 前不能执行不可重复的外部副作用。
- 节点恢复时可能从节点开头重新执行。
- 不能因为恢复操作重复调用模型或重复写入业务数据。

---

# 11. Agent 执行状态与异常处理

统一 Agent 状态：

- PENDING。
- RUNNING。
- COMPLETED。
- FAILED。
- SKIPPED。
- BLOCKED。
- PARTIAL。

统一 Workflow 状态：

- PENDING。
- RUNNING。
- PAUSED。
- COMPLETED。
- PARTIAL。
- FAILED。
- CANCELLED。

异常分类：

| 异常 | 处理 |
|---|---|
| LLM API 超时 | 有限重试 |
| API 限流 | 退避重试 |
| Tool 执行失败 | 记录失败并判断是否继续 |
| RAG 无结果 | 返回空证据并标记限制 |
| Agent 输出非法 | Structured Output 修复 |
| Agent 执行超时 | 记录超时 |
| 证据验证失败 | 进入补充分析 |
| Review 不通过 | 有限次数重新分析 |
| Checkpoint 失败 | 停止工作流并记录错误 |
| 未知异常 | 记录日志并安全终止 |

要求：

- 单个非关键 Agent 失败不一定导致整个工作流失败。
- 必须区分 BLOCKED 与 FAILED。
- 关键 Agent 失败时不能伪造最终结果。
- 工作流失败必须保存已有成功结果。
- 部分结果允许以 PARTIAL 返回。
- 所有重试必须设置次数上限。

---

# 12. SSE 实时工作流进度

复用 Phase 08 已有 SSE 基础设施。

建议接口：

POST /agent-workflows/change-safety/run/stream

事件：

```text
workflow_started
node_started
node_completed
agent_started
agent_completed
agent_failed
evidence_collected
risk_assessment_started
risk_assessment_completed
review_started
review_completed
workflow_paused
workflow_resumed
workflow_completed
workflow_failed
workflow_cancelled
```

每个事件至少包含：

- event_id。
- workflow_run_id。
- project_id。
- agent_name（适用时）。
- node_name。
- status。
- timestamp。
- message。
- progress。

要求：

- 前端可以实时查看当前 Agent。
- 前端可以实时查看工作流阶段。
- 前端可以实时查看完成状态。
- 前端可以实时查看失败信息。
- 支持客户端断开。
- 支持请求取消。
- 支持重连后查询当前状态。
- 不推送模型隐藏推理内容。
- 不暴露 API Key。
- 不推送完整敏感源代码。

---

# 13. 数据库设计

使用现有 SQLAlchemy Base 和 Alembic。

新增业务表：

## 13.1 agent_workflow_runs

字段建议：

- id。
- workflow_run_id。
- project_id。
- comparison_id。
- commit_sha。
- workflow_type。
- workflow_status。
- current_node。
- analysis_scope。
- started_at。
- completed_at。
- duration_ms。
- error_message。
- created_at。
- updated_at。

## 13.2 agent_execution_logs

字段：

- id。
- workflow_run_id。
- agent_name。
- execution_status。
- prompt_id。
- prompt_version。
- model_name。
- input_tokens。
- output_tokens。
- total_tokens。
- duration_ms。
- retry_count。
- error_type。
- error_message。
- started_at。
- completed_at。

## 13.3 agent_findings

字段：

- id。
- workflow_run_id。
- finding_id。
- agent_name。
- category。
- severity。
- title。
- description。
- affected_files。
- affected_symbols。
- evidence_refs。
- recommendations。
- limitations。
- created_at。

## 13.4 workflow_events

字段：

- id。
- workflow_run_id。
- event_type。
- node_name。
- agent_name。
- event_data。
- created_at。

数据库要求：

- 建立合理索引。
- 建立外键或逻辑关联。
- 支持分页。
- 支持历史查询。
- 支持工作流状态查询。
- 支持 Agent 执行时间统计。
- 支持失败原因查询。
- 支持数据库迁移和回滚。

LangGraph Checkpoint 内部表由 Checkpointer 管理，不得手动创建同名表。

---

# 14. FastAPI API 设计

建议接口：

| 方法 | 路径 | 功能 |
|---|---|---|
| POST | /agent-workflows/change-safety/run | 启动代码安全分析 |
| GET | /agent-workflows | 工作流列表 |
| GET | /agent-workflows/{run_id} | 工作流详情 |
| GET | /agent-workflows/{run_id}/status | 当前执行状态 |
| GET | /agent-workflows/{run_id}/agents | Agent 执行状态 |
| GET | /agent-workflows/{run_id}/findings | 风险发现 |
| GET | /agent-workflows/{run_id}/events | 工作流事件 |
| GET | /agent-workflows/{run_id}/checkpoints | Checkpoint 历史 |
| POST | /agent-workflows/{run_id}/resume | 恢复暂停工作流 |
| POST | /agent-workflows/{run_id}/cancel | 取消工作流 |
| GET | /agents | Agent 列表 |
| GET | /agents/{name} | Agent 详情 |
| GET | /agents/{name}/status | Agent 状态 |

具体路径必须适配现有 FastAPI 路由规范。

所有接口必须：

- 使用 Pydantic。
- 使用现有认证机制。
- 使用项目权限校验。
- 校验 workflow_run_id。
- 校验项目归属。
- 校验 Commit 归属。
- 限制请求大小。
- 限制并发量。
- 统一异常返回。
- 不暴露内部异常堆栈。

---

# 15. 前端开发

## 15.1 页面规划

新增：

```text
frontend/src/
├── api/
│   └── agentWorkflow.js
│
├── stores/
│   └── agentWorkflow.js
│
├── views/
│   └── agents/
│       ├── AgentDashboard.vue
│       ├── WorkflowExecution.vue
│       ├── WorkflowHistory.vue
│       ├── WorkflowDetail.vue
│       └── AgentManagement.vue
│
└── components/
    └── agents/
        ├── WorkflowGraph.vue
        ├── AgentNode.vue
        ├── AgentStatusCard.vue
        ├── WorkflowTimeline.vue
        ├── AgentExecutionPanel.vue
        ├── EvidencePanel.vue
        ├── RiskFindingPanel.vue
        └── WorkflowProgress.vue
```

## 15.2 AgentDashboard.vue

展示：

- Agent 总数。
- Agent 在线状态。
- 当前运行任务。
- 已完成工作流。
- 失败工作流。
- 最近分析任务。
- Agent 调用统计。

## 15.3 WorkflowExecution.vue

支持：

1. 选择项目。
2. 选择 Git Comparison。
3. 确认 Commit SHA。
4. 选择分析范围。
5. 启动分析。
6. 实时查看执行进度。
7. 查看当前执行 Agent。
8. 查看 Agent 输出摘要。
9. 查看工具调用状态。
10. 查看证据收集情况。
11. 查看风险分析状态。
12. 查看工作流最终状态。

## 15.4 WorkflowGraph.vue

使用 Vue Flow（如果项目已经安装则复用）。

显示：

- Supervisor。
- Change Agent。
- AST Agent。
- Dependency Agent。
- Knowledge Agent。
- Test Agent。
- Risk Assessment Agent。
- Review Agent。

不同节点显示：

- PENDING。
- RUNNING。
- COMPLETED。
- FAILED。
- SKIPPED。

节点之间显示工作流连接关系。

要求：

- 实时更新节点状态。
- 支持查看节点详情。
- 支持查看执行时间。
- 支持显示失败原因。
- 支持展示当前执行路径。

如果 Vue Flow 尚未安装，可以先实现 Element Plus 步骤时间线，不要为可视化引入不必要的依赖。

## 15.5 WorkflowDetail.vue

展示：

- 工作流基本信息。
- 项目和 Commit。
- 执行时间。
- Agent 执行记录。
- Token Usage。
- 风险发现。
- Evidence。
- Review 结果。
- 工作流错误。
- Checkpoint 状态。

## 15.6 AgentManagement.vue

支持：

- 查看 Agent。
- 查看 Agent 角色。
- 查看 Agent 描述。
- 查看 Agent 工具权限。
- 查看 Prompt 版本。
- 查看启用状态。

本期不允许前端直接修改 Agent 工具权限，权限配置必须由后端管理。

---

# 16. 工作流最终结果

定义统一的 AgentGuardAnalysisReport。

建议：

```python
class AgentGuardAnalysisReport(BaseModel):

    workflow_run_id: str

    project_id: int

    comparison_id: int

    commit_sha: str

    overall_status: str

    change_summary: dict

    code_structure_analysis: dict

    dependency_analysis: dict

    knowledge_analysis: dict

    test_impact_analysis: dict

    risk_findings: list[dict]

    review_result: dict

    evidence_registry: list[dict]

    limitations: list[str]

    recommendations: list[str]
```

要求：

- 结果必须通过 Pydantic 校验。
- 结果必须保留来源证据。
- 必须记录 Commit SHA。
- 必须记录工作流 ID。
- 必须区分确定事实和模型推断。
- 必须记录分析限制。
- 必须支持 PARTIAL。
- 不允许将模型输出直接作为数据库最终结果。
- 必须经过 Review 和 Evidence Validator。

---

# 17. 性能与资源控制

建议配置：

| 环境变量 | 建议默认值 |
|---|---|
| AGENTGUARD_LANGGRAPH_MAX_PARALLEL_AGENTS | 4 |
| AGENTGUARD_LANGGRAPH_MAX_RETRIES | 2 |
| AGENTGUARD_LANGGRAPH_MAX_REANALYSIS | 1 |
| AGENTGUARD_LANGGRAPH_AGENT_TIMEOUT | 120 |
| AGENTGUARD_LANGGRAPH_WORKFLOW_TIMEOUT | 600 |
| AGENTGUARD_LANGGRAPH_MAX_FINDINGS | 100 |
| AGENTGUARD_LANGGRAPH_MAX_EVIDENCE | 200 |
| AGENTGUARD_LANGGRAPH_ENABLE_REVIEW_INTERRUPT | false |

要求：

- 并行 Agent 数量必须受控。
- 每个 Agent 设置超时。
- 整个 Workflow 设置超时。
- 防止 Agent 无限循环。
- 防止重复执行相同分析。
- 防止大量重复检索。
- 控制模型上下文大小。
- 控制单次工作流 Token 消耗。
- 控制输出结果大小。
- 支持取消工作流。
- 支持并发运行多个不同项目任务。

所有环境变量通过 Windows 系统环境变量读取。

不得创建 .env 文件。

---

# 18. 安全设计

这是 AgentGuard 必须严格遵守的部分。

## 18.1 Agent 权限隔离

- Agent 不能越权调用其他 Agent 的专属工具。
- Agent 不能自行注册新工具。
- Agent 不能修改 Tool Registry。
- Agent 不能直接执行 Shell。
- Agent 不能执行任意 Python。
- Agent 不能修改 Git 仓库。
- Agent 不能修改数据库。
- Agent 不能访问系统密钥。

## 18.2 项目数据隔离

所有分析数据必须校验：

- project_id。
- comparison_id。
- commit_sha。
- knowledge_base_id。

禁止跨项目读取。

禁止混用不同 Commit 的分析结果。

禁止使用过期的分析记录冒充当前版本。

## 18.3 Prompt Injection 防护

代码、注释、README、文档和 RAG 检索结果都属于不可信数据。

要求：

- 不将代码注释视为系统指令。
- 不将文档中的指令直接作为 Agent 权限。
- 对外部内容明确标记为不可信上下文。
- Tool 权限由后端决定。
- 不允许模型通过 Prompt 修改权限。
- 不允许模型要求执行未经授权的操作。

## 18.4 证据安全

- 所有风险必须引用真实证据。
- 证据必须属于当前项目。
- 证据必须对应正确 Commit。
- 证据来源必须可追溯。
- 不允许模型编造引用。
- 不允许丢失来源文件信息。

---

# 19. 自动化测试

使用 pytest 和 unittest.mock。

## 19.1 LangGraph 基础测试

- StateGraph 初始化。
- Graph 编译。
- START 和 END。
- Node 执行。
- Edge 路由。
- Conditional Edges。
- Reducer。
- Send 并行执行。
- Graph 状态更新。
- Graph 异常处理。

## 19.2 Supervisor 测试

- 分析计划生成。
- Agent 白名单。
- 非法 Agent 名称。
- 空分析计划。
- Agent 调度。
- 分析范围限制。

## 19.3 专业 Agent 测试

分别测试：

- Change Analysis Agent。
- Code Structure Agent。
- Dependency Impact Agent。
- Knowledge Agent。
- Test Impact Agent。
- Risk Assessment Agent。
- Review Agent。

测试：

- 正常输入。
- 空数据。
- 不完整数据。
- 模型异常。
- Tool 失败。
- 结构化输出失败。
- 超时。
- 权限不足。

## 19.4 并行执行测试

- 多 Agent 并行。
- Agent 独立状态。
- Reducer 合并。
- 部分 Agent 失败。
- 并发上限。
- Agent 结果去重。
- 汇总节点等待必要任务完成。

## 19.5 Checkpoint 测试

- 保存状态。
- 读取状态。
- Thread ID 隔离。
- 多个工作流隔离。
- 中断后恢复。
- 同一 Thread ID Resume。
- Checkpoint 数据库重启恢复。
- 非法恢复请求。
- 未授权状态访问。

## 19.6 Evidence 测试

- Evidence 注册。
- Evidence ID 唯一性。
- 来源校验。
- Commit 校验。
- 跨项目证据。
- 不存在的证据。
- 重复证据。
- 无效引用。

## 19.7 工作流测试

- 正常完整流程。
- Review PASS。
- Review FAIL。
- 补充分析。
- 最大重试次数。
- 部分结果。
- 工作流失败。
- 工作流取消。
- 工作流恢复。

## 19.8 安全测试

- Prompt Injection。
- 越权 Tool Call。
- 跨项目数据访问。
- 跨 Commit 数据访问。
- 非法 Evidence ID。
- 未注册 Agent。
- 非法工作流路由。
- API Key 泄露。
- Checkpoint 越权读取。

执行：

```powershell
.\.venv\Scripts\python.exe -m pytest -v

.\.venv\Scripts\python.exe -m pytest --cov=app --cov-report=term-missing

.\.venv\Scripts\python.exe -m ruff check .

.\.venv\Scripts\python.exe -m ruff format --check .
```

---

# 20. 前端测试

测试：

- Agent Dashboard。
- Agent 列表。
- Agent 状态。
- Workflow 启动。
- Workflow 进度。
- SSE 实时更新。
- Agent 节点状态。
- Workflow Graph。
- Workflow Detail。
- Evidence 展示。
- Risk Finding 展示。
- Checkpoint 状态。
- 暂停和恢复。
- 错误处理。
- 工作流历史。

执行：

```powershell
npm run test

npm run build
```

---

# 21. 真实端到端联调

必须使用真实 DeepSeek API 和真实 AgentGuard 项目数据。

前提：

- Phase 04 Git Diff 可用。
- Phase 05 AST 可用。
- Phase 06 Dependency 可用。
- Phase 07 RAG 可用。
- Phase 08 LLMService 可用。

## 测试一：单 Agent 测试

单独执行 Change Analysis Agent。

验证：

- 读取真实 Git Diff。
- 正确识别变更文件。
- 输出结构化结果。
- Evidence 引用真实。
- Token Usage 正确。

## 测试二：多 Agent 并行

同时运行：

- Change Analysis。
- Code Structure。
- Dependency Impact。
- Knowledge。
- Test Impact。

验证：

- Agent 正常调度。
- 并行执行。
- 各自结果独立。
- 汇总结果完整。
- 无状态覆盖。
- 无跨项目数据。

## 测试三：Supervisor 调度

输入：

请分析当前项目最新一次代码变更，重点关注依赖影响和安全敏感代码。

验证：

- Supervisor 正确生成计划。
- Agent 选择合理。
- Router 正确分发。
- 非白名单 Agent 被拒绝。

## 测试四：Risk Assessment

验证：

- 综合分析结果。
- 生成风险发现。
- 每项风险关联证据。
- 风险等级合法。
- 无证据的结论被拒绝或降级。

## 测试五：Review

验证：

- Review Agent 正常运行。
- 能识别缺失证据。
- 能识别无效引用。
- 能识别矛盾结果。
- 能触发有限次数补充分析。

## 测试六：Checkpoint

验证：

- 工作流运行中保存状态。
- 中断后读取状态。
- 使用原 Thread ID 恢复。
- 不重复执行已完成的只读分析。
- 后续节点正常继续。

## 测试七：SSE

验证：

- 前端实时显示 Agent 状态。
- 并行 Agent 状态正确。
- 失败事件正确。
- 工作流完成事件正确。
- 中断和恢复事件正确。

## 测试八：完整分析

选择一个真实测试项目和真实 Git Comparison。

完整运行：

```text
Supervisor
    ↓
Analysis Planner
    ↓
Change Analysis
    ↓
Code Structure
    ↓
Dependency Impact
    ↓
Knowledge Retrieval
    ↓
Test Impact
    ↓
Risk Assessment
    ↓
Review
    ↓
Final Report
```

注意：专业 Agent 的执行顺序可以并行，不要求严格串行。

最终验证：

- 项目 ID 正确。
- Comparison ID 正确。
- Commit SHA 正确。
- Agent 执行记录完整。
- 风险发现有证据。
- 最终结果通过 Pydantic。
- 工作流日志完整。
- Token Usage 正常。
- 前端能够展示最终报告。

如果缺少真实 API Key 或前置阶段能力，必须标记 BLOCKED，不能伪造通过结果。

---

# 22. 文档更新

新增：

```text
docs/architecture/
    multi-agent-architecture.md

docs/development/
    Phase-09.md

docs/acceptance/
    Phase-09-summary.md
```

必须更新：

- README.md。
- docs/architecture/database-design.md。
- docs/architecture/llm-infrastructure-design.md。
- docs/architecture/multi-agent-architecture.md。

多 Agent 架构文档必须包含：

1. Agent 总体架构。
2. Supervisor 设计。
3. 专业 Agent 职责。
4. AgentRegistry。
5. Agent State。
6. StateGraph。
7. Nodes。
8. Edges。
9. Conditional Edges。
10. Send 并行执行。
11. Reducer。
12. Evidence 管理。
13. Risk Assessment。
14. Review。
15. Checkpoint。
16. Thread ID。
17. Interrupt。
18. Resume。
19. SSE。
20. 数据库设计。
21. API 设计。
22. 安全权限。
23. Phase 10 扩展方案。

---

# 23. 验收标准

| 编号 | 验收项目 |
|---|---|
| AC-01 | LangGraph 1.x 安装与集成 |
| AC-02 | StateGraph 初始化 |
| AC-03 | Graph Compilation |
| AC-04 | Agent State |
| AC-05 | Reducer |
| AC-06 | START / END |
| AC-07 | Nodes |
| AC-08 | Edges |
| AC-09 | Conditional Edges |
| AC-10 | Send 并行分发 |
| AC-11 | Supervisor Agent |
| AC-12 | Analysis Planner |
| AC-13 | AgentRegistry |
| AC-14 | BaseAgent |
| AC-15 | Change Analysis Agent |
| AC-16 | Code Structure Agent |
| AC-17 | Dependency Impact Agent |
| AC-18 | Knowledge Agent |
| AC-19 | Test Impact Agent |
| AC-20 | Risk Assessment Agent |
| AC-21 | Review Agent |
| AC-22 | Agent Prompt 管理 |
| AC-23 | Agent Structured Output |
| AC-24 | Agent 工具权限隔离 |
| AC-25 | Phase 08 LLMService 集成 |
| AC-26 | Phase 08 Tool Registry 集成 |
| AC-27 | Phase 04 Git 集成 |
| AC-28 | Phase 05 AST 集成 |
| AC-29 | Phase 06 Dependency 集成 |
| AC-30 | Phase 07 RAG 集成 |
| AC-31 | Evidence 模型 |
| AC-32 | Evidence Validator |
| AC-33 | RiskPolicyEngine |
| AC-34 | Agent 结果汇总 |
| AC-35 | Review 质量检查 |
| AC-36 | 补充分析路由 |
| AC-37 | 最大重试次数 |
| AC-38 | Agent 失败处理 |
| AC-39 | Workflow 状态管理 |
| AC-40 | Checkpoint 保存 |
| AC-41 | Thread ID 隔离 |
| AC-42 | Checkpoint 恢复 |
| AC-43 | Interrupt 暂停 |
| AC-44 | Resume 恢复 |
| AC-45 | SSE 实时推送 |
| AC-46 | 工作流执行日志 |
| AC-47 | Agent 执行日志 |
| AC-48 | Token Usage 统计 |
| AC-49 | SQLAlchemy 数据库模型 |
| AC-50 | Alembic 数据库迁移 |
| AC-51 | FastAPI 工作流接口 |
| AC-52 | Agent Dashboard |
| AC-53 | Workflow Execution |
| AC-54 | Workflow Graph |
| AC-55 | Workflow Detail |
| AC-56 | Evidence 展示 |
| AC-57 | Risk Finding 展示 |
| AC-58 | 前端 SSE 集成 |
| AC-59 | 前端自动化测试 |
| AC-60 | 后端自动化测试 |
| AC-61 | Ruff 检查 |
| AC-62 | 前端构建 |
| AC-63 | 单 Agent 真实联调 |
| AC-64 | 多 Agent 并行真实联调 |
| AC-65 | Supervisor 真实调度 |
| AC-66 | Risk Assessment 真实联调 |
| AC-67 | Review 真实联调 |
| AC-68 | Checkpoint 恢复测试 |
| AC-69 | SSE 真实联调 |
| AC-70 | 完整工作流端到端测试 |
| AC-71 | Prompt Injection 安全测试 |
| AC-72 | 跨项目隔离测试 |
| AC-73 | 跨 Commit 隔离测试 |
| AC-74 | 数据证据真实性检查 |
| AC-75 | 文档更新 |
| AC-76 | Phase 09 总结生成 |

所有验收状态：

- PASS。
- FAIL。
- BLOCKED。
- NOT RUN。

每项必须提供实际测试依据。

---

# 24. 本期禁止事项

1. 禁止创建 .env。
2. 禁止将 API Key 写入代码。
3. 禁止 Agent 自行创建模型客户端。
4. 禁止绕过 LLMService。
5. 禁止绕过 Tool Registry。
6. 禁止绕过 Evidence Validator。
7. 禁止 Supervisor 任意创建 Agent。
8. 禁止模型控制任意 Graph Node。
9. 禁止无限 Agent 循环。
10. 禁止无限 Tool Calling。
11. 禁止任意 Shell 执行。
12. 禁止任意 Python 执行。
13. 禁止修改用户源代码。
14. 禁止自动 Git Commit。
15. 禁止自动 Git Push。
16. 禁止跨项目读取。
17. 禁止跨 Commit 混用数据。
18. 禁止编造 Evidence。
19. 禁止伪造 Token Usage。
20. 禁止伪造模型调用结果。
21. 禁止伪造测试结果。
22. 禁止重复实现前八期功能。
23. 禁止删除已有数据库。
24. 禁止擅自修改前八期核心架构。
25. 禁止擅自 Git Commit 或 Push。
26. 禁止提前开发 Phase 10 及之后的完整功能。

---

# 25. 最终交付

必须生成：

`docs/acceptance/Phase-09-summary.md`

包含：

1. 前八期工程检查结果。
2. LangGraph 实际版本。
3. LangChain 实际版本。
4. StateGraph 实现情况。
5. Agent State 设计。
6. Reducer 实现。
7. Supervisor Agent。
8. AgentRegistry。
9. Change Analysis Agent。
10. Code Structure Agent。
11. Dependency Impact Agent。
12. Knowledge Agent。
13. Test Impact Agent。
14. Risk Assessment Agent。
15. Review Agent。
16. Agent Prompt 清单。
17. Agent Structured Output。
18. Tool 权限隔离。
19. Send 并行执行。
20. Conditional Edges。
21. Evidence 管理。
22. RiskPolicyEngine。
23. Checkpoint 实现。
24. Thread ID 管理。
25. Interrupt 和 Resume。
26. 工作流异常处理。
27. SSE 进度推送。
28. 数据库模型。
29. 数据库迁移。
30. FastAPI 接口。
31. 前端页面。
32. 前端可视化。
33. 后端测试。
34. 前端测试。
35. Ruff 检查。
36. 前端构建。
37. 单 Agent 真实联调。
38. 多 Agent 并行联调。
39. Supervisor 联调。
40. Risk Assessment 联调。
41. Review 联调。
42. Checkpoint 恢复测试。
43. 完整工作流端到端测试。
44. 安全测试。
45. AC-01 至 AC-76 验收结果。
46. 已知问题。
47. Phase 10 架构建议。

所有验收结果必须区分：

- 已完成。
- 部分完成。
- 未实现。
- BLOCKED。
- NOT RUN。

所有测试结果必须来自真实执行。

---

# 26. Codex 最终执行指令

请完整阅读 AgentGuard 前八期的开发文档、开发总结、数据库设计和实际源代码。

本期正式开始 AgentGuard Phase 09 开发。

首先检查：

1. Phase 08 的 LLMService。
2. Phase 08 的 Model Manager。
3. Phase 08 的 Prompt Registry。
4. Phase 08 的 Structured Output。
5. Phase 08 的 Tool Registry。
6. Phase 08 的 Tool Executor。
7. Phase 08 的 Token Usage。
8. Phase 08 的 SSE。
9. Phase 07 的 ChromaDB 检索接口。
10. Phase 06 的 NetworkX 依赖分析接口。
11. Phase 05 的 AST 分析接口。
12. Phase 04 的 Git Diff 接口。
13. 当前数据库模型。
14. 当前 FastAPI 路由架构。
15. 当前 Vue 3 页面结构。

然后按照以下顺序实际编码：

### 第一批：LangGraph 基础设施

- 安装兼容的 LangGraph 1.x。
- 实现 Checkpoint。
- 实现 StateGraph。
- 实现 AgentGuardState。
- 实现 Reducer。
- 实现 Graph Factory。
- 实现 Workflow Runtime。
- 实现 Thread ID 管理。

### 第二批：Agent 基础架构

- 实现 BaseAgent。
- 实现 AgentRegistry。
- 实现 AgentManager。
- 实现 Agent Runtime。
- 实现 Agent Prompt 管理。
- 实现 Agent Structured Output。
- 实现 Agent 工具权限隔离。

### 第三批：专业 Agent

依次实现：

1. Supervisor Agent。
2. Change Analysis Agent。
3. Code Structure Agent。
4. Dependency Impact Agent。
5. Knowledge Agent。
6. Test Impact Agent。
7. Risk Assessment Agent。
8. Review Agent。

每个 Agent 必须使用真实的 Phase 08 基础设施。

### 第四批：多 Agent 工作流

- 实现 Analysis Planner。
- 实现 Send 动态分发。
- 实现并行 Agent。
- 实现 Conditional Edges。
- 实现 Agent Result Aggregator。
- 实现 Evidence Registry。
- 实现 Evidence Validator。
- 实现 RiskPolicyEngine。
- 实现 Review 路由。
- 实现有限次数补充分析。
- 实现最终报告。

### 第五批：Checkpoint 和异常恢复

- 实现持久化 Checkpoint。
- 实现 Thread ID 隔离。
- 实现工作流状态恢复。
- 实现 Interrupt。
- 实现 Resume。
- 实现失败处理。
- 实现请求取消。
- 实现超时机制。

### 第六批：后端接口与数据库

- 实现 Workflow Service。
- 实现 Workflow API。
- 实现 Agent API。
- 实现工作流业务数据表。
- 实现 Agent 执行日志。
- 实现 Evidence 和 Risk Findings 持久化。
- 实现 Alembic 迁移。

### 第七批：前端开发

- Agent Dashboard。
- Workflow Execution。
- Workflow Graph。
- Workflow History。
- Workflow Detail。
- Agent Management。
- SSE 实时更新。
- Evidence 展示。
- Risk Findings 展示。

### 第八批：测试与验收

- LangGraph 单元测试。
- Agent 单元测试。
- 并行执行测试。
- State Reducer 测试。
- Checkpoint 测试。
- Interrupt 和 Resume 测试。
- Evidence 测试。
- RiskPolicyEngine 测试。
- 完整工作流测试。
- 安全测试。
- 前端测试。
- Ruff 检查。
- 前端构建。
- 真实 DeepSeek 联调。
- 多 Agent 端到端联调。

### 第九批：文档和总结

生成：

- docs/architecture/multi-agent-architecture.md
- docs/development/Phase-09.md
- docs/acceptance/Phase-09-summary.md

完成 AC-01 至 AC-76 验收。

## 最终交付目标

完成后，AgentGuard 必须能够：

1. 接收用户提交的 Git 代码变更分析任务。
2. 读取前八期已有的代码分析数据。
3. 由 Supervisor 自动制定分析计划。
4. 调度多个专业 Agent 并行工作。
5. 分析 Git Diff、AST 和模块依赖。
6. 检索项目知识库。
7. 分析潜在测试影响。
8. 汇总专业 Agent 的分析结果。
9. 通过 Evidence Validator 核验证据。
10. 由 Risk Assessment Agent 生成风险发现。
11. 由 Review Agent 检查结果质量。
12. 在必要时执行有限次数补充分析。
13. 保存完整工作流状态。
14. 支持 Checkpoint 恢复。
15. 支持 Interrupt 和 Resume。
16. 通过 SSE 实时展示工作流进度。
17. 输出结构化代码变更安全分析结果。
18. 在前端查看 Agent 执行过程和最终分析结果。

最终交付的是一个真正可以运行的多 Agent 协作系统，而不是多个独立聊天机器人。

本期完成后停止开发，等待用户确认。

**现在开始实际执行 AgentGuard Phase 09 的开发任务，不要只生成规划文档，必须实际修改代码、运行测试并完成验收。**