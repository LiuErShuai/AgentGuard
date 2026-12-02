# AgentGuard V1.0 — Phase 12 智能代码修复与安全验证闭环开发任务书

**项目名称：** AgentGuard  
**开发阶段：** Phase 12  
**阶段名称：** Intelligent Code Remediation & Security Verification  
**前置阶段：** Phase 01～11  
**核心目标：** 建立基于 AI Agent 的代码风险修复、补丁生成、隔离执行、自动化测试、风险复评和修复验证报告体系。

---

# 1. 项目背景

AgentGuard 是一个基于 AI Agent 的代码变更安全分析与治理平台。

前十一期已经建立以下能力：

## 1.1 基础设施

- Python + FastAPI。
- Pydantic 数据校验。
- SQLAlchemy ORM。
- SQLite 数据存储。
- Vue 3 前端。
- Element Plus UI。
- ECharts 数据可视化。
- SSE 实时通信。
- pytest 自动化测试。

## 1.2 AI Agent 能力

- LangChain 1.x。
- LangGraph 1.x。
- DeepSeek API。
- Tool Calling。
- ReAct。
- StateGraph。
- Agent State。
- Checkpoint。
- Human-in-the-loop。
- 多 Agent 工作流。
- Structured Output。

## 1.3 代码分析能力

- Git Diff。
- GitPython。
- Python AST。
- NetworkX。
- 模块依赖分析。
- 静态代码分析。
- 测试影响分析。

## 1.4 RAG 知识库

- ChromaDB。
- Embedding。
- Document Loader。
- Text Splitter。
- Vector Search。
- Top-K Retrieval。
- Metadata Filtering。

## 1.5 风险评估能力

- Risk Intelligence Engine。
- Deterministic Risk Rules。
- Risk Scoring Engine。
- Risk Severity Classification。
- Risk Confidence Assessment。
- Evidence Graph。
- Risk Policy Engine。
- Risk Explanation。
- Recommendation Engine。
- JSON / Markdown / HTML 报告。
- Historical Risk Comparison。

## 1.6 人工审查与审批

- Approval Workflow。
- Approval Policy。
- RBAC。
- Sequential Approval。
- Parallel Approval。
- Quorum Approval。
- Approval State Machine。
- LangGraph Interrupt / Resume。
- Approval History。
- Immutable Audit Log。

Phase 12 不重复实现以上功能。

必须尽可能复用已有模块和数据库模型。

---

# 2. Phase 12 核心目标

本期需要实现以下业务能力：

1. Remediation Management。
2. Remediation Session。
3. Remediation Plan Generator。
4. Remediation Agent。
5. Risk-to-Remediation Mapping。
6. Evidence-based Repair Planning。
7. Repair Strategy Selection。
8. Code Context Retrieval。
9. Code Patch Generation。
10. Unified Diff Parser。
11. Patch Validation。
12. Patch Security Inspection。
13. Patch Version Management。
14. Patch Review。
15. Human Approval Integration。
16. Remediation Authorization。
17. Git Worktree Isolation。
18. Isolated Execution Environment。
19. Patch Application。
20. Patch Rollback。
21. Test Plan Generation。
22. Test Impact Mapping。
23. Automated Test Execution。
24. Pytest Integration。
25. Ruff Integration。
26. AST Validation。
27. Dependency Regression Analysis。
28. Risk Reassessment。
29. Before / After Risk Comparison。
30. Remediation Verification。
31. Verification Report。
32. Remediation History。
33. Frontend Remediation Dashboard。
34. Patch Diff Viewer。
35. Test Execution Viewer。
36. Risk Improvement Visualization。
37. Automated Testing。

---

# 3. 本期整体业务流程

必须实现以下完整闭环：

```text
       Phase 10 Risk Assessment
                  |
                  v
           Risk Findings
                  |
                  v
        Phase 11 Approval Check
                  |
                  v
         Remediation Request
                  |
                  v
       Remediation Plan Generator
                  |
                  v
        Remediation Agent
                  |
                  v
          Code Context RAG
                  |
                  v
         Patch Generation
                  |
                  v
         Unified Diff Parser
                  |
                  v
         Patch Validation
                  |
                  v
         Patch Security Check
                  |
                  v
        Human Patch Approval
                  |
                  v
          Git Worktree
                  |
                  v
       Isolated Environment
                  |
                  v
          Apply Patch
                  |
                  v
          Run Test Plan
                  |
        +---------+----------+
        |                    |
        v                    v
   Test Passed           Test Failed
        |                    |
        v                    v
   AST Validation       Failure Analysis
        |                    |
        v                    v
   Dependency Check     Revision Request
        |
        v
   Risk Reassessment
        |
        v
   Before / After Comparison
        |
        v
   Remediation Verification
        |
        v
   Verification Report
        |
        v
   Human Final Review
```

最终必须能够回答：

- 原始风险是什么？
- 为什么需要修复？
- AI 提出了什么修复方案？
- 修改了哪些文件？
- 具体修改了哪些代码？
- 补丁是否经过人工批准？
- 补丁是否成功应用？
- 执行了哪些测试？
- 哪些测试通过或失败？
- 是否引入新的风险？
- 原有风险是否降低？
- 是否有证据证明问题已经解决？

---

# 4. 系统开发边界与安全原则

本期涉及真实代码修改和测试执行，因此必须建立严格的安全边界。

## 4.1 不允许直接修改原始仓库

所有修复操作必须在独立工作区执行。

优先使用：

- Git Worktree。
- 临时修复分支。
- 独立目录。
- 隔离执行环境。

原始工作区必须保持不变。

## 4.2 人工审批是强制关卡

必须复用 Phase 11 审批体系。

审批分为三个阶段：

### 第一阶段：修复计划审批

允许 AI 生成修复计划，但涉及的风险、修复范围和预期行为必须由人工确认。

### 第二阶段：补丁执行审批

补丁生成后，展示真实 Diff。

审批必须绑定：

- project_id。
- commit_sha。
- assessment_id。
- finding_id。
- remediation_id。
- patch_hash。
- affected_files。
- test_plan_hash。
- allowed_operations。
- approval_expiration。

只有通过审批的精确补丁才能进入应用和测试流程。

### 第三阶段：最终修复验证审批

修复完成后，由人工查看：

- 实际 Diff。
- 测试结果。
- 风险变化。
- 验证证据。
- 遗留问题。

人工确认最终修复结果。

审批不能仅绑定 remediation_id，必须绑定补丁版本和具体授权范围，防止审批后补丁被替换。

## 4.3 测试执行安全

测试代码本身可能包含任意代码执行行为。

因此：

- 不允许在 AgentGuard 后端主进程直接执行不可信仓库代码。
- 不允许在用户原始工作区执行测试。
- 不允许使用模型生成的任意 Shell 命令。
- 不允许默认继承宿主机全部环境变量。
- 不允许将 DeepSeek API Key 传递给测试容器。
- 不允许默认访问外部网络。
- 不允许使用特权容器。
- 必须设置 CPU、内存、磁盘和时间限制。

优先设计 Sandbox Runner 抽象接口。

Windows 环境优先支持 Docker 隔离运行；如果没有可用的安全隔离运行环境，测试执行必须返回 BLOCKED，不得静默降级为在宿主机执行不可信测试代码。

本期允许通过 subprocess 调用受控的 Git 和 Sandbox Runtime 命令，但必须使用参数数组、shell=False、命令白名单、超时和工作目录校验。

## 4.4 不自动提交 Git

本期只允许：

- 创建临时 Worktree。
- 应用补丁。
- 执行测试。
- 生成验证报告。
- 导出修复补丁。

禁止自动：

- Git Commit。
- Git Push。
- Pull Request Merge。
- 部署。
- 修改原始分支。

---

# 5. Remediation Core Architecture

建议目录：

```text
backend/app/remediation/
├── __init__.py
├── engine.py
├── service.py
├── manager.py
├── schemas.py
├── exceptions.py
├── state_machine.py
├── context_builder.py
├── finding_mapper.py
├── plan_generator.py
├── strategy_selector.py
├── patch_generator.py
├── patch_parser.py
├── patch_validator.py
├── patch_security.py
├── patch_manager.py
├── patch_fingerprint.py
├── patch_applier.py
├── rollback.py
├── authorization.py
├── comparison.py
├── verification.py
│
├── agents/
│   ├── __init__.py
│   ├── remediation_agent.py
│   ├── patch_review_agent.py
│   └── failure_analysis_agent.py
│
├── sandbox/
│   ├── __init__.py
│   ├── base.py
│   ├── docker_runner.py
│   ├── windows_runner.py
│   ├── command_registry.py
│   ├── environment.py
│   ├── resource_limits.py
│   └── security.py
│
├── git/
│   ├── __init__.py
│   ├── worktree.py
│   ├── repository.py
│   ├── diff.py
│   └── cleanup.py
│
├── testing/
│   ├── __init__.py
│   ├── test_plan.py
│   ├── test_selector.py
│   ├── pytest_runner.py
│   ├── ruff_runner.py
│   ├── result_parser.py
│   └── failure_analyzer.py
│
├── analysis/
│   ├── __init__.py
│   ├── ast_validator.py
│   ├── dependency_validator.py
│   └── regression_analyzer.py
│
└── reporting/
    ├── __init__.py
    ├── verification_builder.py
    ├── json_renderer.py
    ├── markdown_renderer.py
    ├── html_renderer.py
    └── templates/
```

前端和后端具体目录根据现有项目结构调整。

---

# 6. Remediation Engine

建立统一修复入口。

```python
class RemediationEngine:

    async def create_session(
        self,
        project_id: int,
        assessment_id: str,
        finding_ids: list[str],
        requested_by: str,
    ):
        raise NotImplementedError

    async def generate_plan(
        self,
        remediation_id: str,
    ):
        raise NotImplementedError

    async def generate_patch(
        self,
        remediation_id: str,
        plan_id: str,
    ):
        raise NotImplementedError

    async def validate_patch(
        self,
        remediation_id: str,
        patch_id: str,
    ):
        raise NotImplementedError

    async def execute_remediation(
        self,
        remediation_id: str,
        authorization_id: str,
    ):
        raise NotImplementedError

    async def verify_remediation(
        self,
        remediation_id: str,
    ):
        raise NotImplementedError
```

职责：

1. 创建修复任务。
2. 加载风险报告。
3. 验证 Finding。
4. 获取代码上下文。
5. 生成修复计划。
6. 生成补丁。
7. 验证补丁。
8. 申请人工审批。
9. 创建隔离工作区。
10. 应用补丁。
11. 执行测试。
12. 执行静态分析。
13. 重新评估风险。
14. 比较修复前后结果。
15. 生成验证报告。
16. 记录完整修复历史。

所有业务操作必须具有独立服务接口。

---

# 7. Remediation State Machine

建立严格状态机。

## 7.1 主状态

```python
class RemediationStatus(str, Enum):

    CREATED = "CREATED"

    CONTEXT_LOADING = "CONTEXT_LOADING"

    PLAN_GENERATING = "PLAN_GENERATING"

    PLAN_READY = "PLAN_READY"

    PLAN_APPROVAL_PENDING = "PLAN_APPROVAL_PENDING"

    PATCH_GENERATING = "PATCH_GENERATING"

    PATCH_READY = "PATCH_READY"

    PATCH_VALIDATING = "PATCH_VALIDATING"

    PATCH_INVALID = "PATCH_INVALID"

    PATCH_APPROVAL_PENDING = "PATCH_APPROVAL_PENDING"

    AUTHORIZED = "AUTHORIZED"

    WORKSPACE_CREATING = "WORKSPACE_CREATING"

    PATCH_APPLYING = "PATCH_APPLYING"

    PATCH_APPLIED = "PATCH_APPLIED"

    TEST_PENDING = "TEST_PENDING"

    TEST_RUNNING = "TEST_RUNNING"

    TEST_COMPLETED = "TEST_COMPLETED"

    STATIC_ANALYSIS = "STATIC_ANALYSIS"

    RISK_REASSESSMENT = "RISK_REASSESSMENT"

    VERIFICATION_PENDING = "VERIFICATION_PENDING"

    VERIFIED = "VERIFIED"

    PARTIALLY_VERIFIED = "PARTIALLY_VERIFIED"

    FAILED = "FAILED"

    BLOCKED = "BLOCKED"

    CANCELLED = "CANCELLED"

    EXPIRED = "EXPIRED"
```

## 7.2 状态转换

要求：

- 只能执行合法状态转换。
- 不允许跳过审批。
- 不允许未经授权应用补丁。
- 不允许未经授权执行测试。
- 不允许测试失败后直接标记 VERIFIED。
- 不允许无测试证据时标记 VERIFIED。
- 终止状态不能直接恢复。
- 重试必须生成独立执行记录。
- 所有状态变化必须记录事件。

对于可重试任务，使用明确的 retry 状态或新执行版本，不得简单覆盖原始失败记录。

---

# 8. Risk-to-Remediation Mapping

建立风险发现与修复任务之间的映射。

输入：

- Phase 10 Risk Finding。
- Risk Category。
- Severity。
- Risk Score。
- Evidence。
- Affected Files。
- Affected Symbols。
- Dependency Impact。
- Recommendations。

实现：

```python
class FindingRemediationMapper:

    def map_findings(
        self,
        findings,
    ):
        pass

    def get_repair_context(
        self,
        finding_id,
    ):
        pass

    def validate_repair_scope(
        self,
        finding_ids,
        project_id,
        commit_sha,
    ):
        pass
```

要求：

- 一个修复任务可以处理多个关联 Finding。
- 每个 Finding 可以关联多个修复方案。
- 保留 Finding 原始 ID。
- 保留 Evidence 引用。
- 保留风险类别。
- 保留原始 Commit。
- 不允许跨项目混合。
- 不允许跨 Commit 混合。
- 不允许自动合并互相冲突的修复任务。
- 优先识别多个 Finding 是否可以通过一个公共修复解决。

如果多个风险之间存在依赖关系，必须在修复计划中明确说明执行顺序。

---

# 9. Code Context Builder

建立修复上下文构建器。

这是提高补丁质量的关键模块。

输入：

- Git Diff。
- 原始源代码。
- Python AST。
- 函数定义。
- 类定义。
- 模块依赖图。
- Evidence。
- RAG 检索结果。
- 关联测试。
- 风险报告。

输出：

```python
class RemediationContext(BaseModel):

    project_id: int

    commit_sha: str

    finding_ids: list[str]

    source_files: list[dict]

    affected_symbols: list[dict]

    dependency_context: list[dict]

    evidence_context: list[dict]

    related_tests: list[dict]

    coding_standards: list[str]

    limitations: list[str]
```

要求：

1. 只读取授权项目。
2. 只读取指定 Commit 的源码。
3. 根据 AST 获取相关函数和类。
4. 根据 NetworkX 获取必要依赖关系。
5. 通过 ChromaDB 检索相关开发文档。
6. 读取相关测试。
7. 避免无关代码进入 Prompt。
8. 对敏感代码进行必要脱敏。
9. 保留来源文件和行号。
10. 所有上下文必须可追溯。

RAG 内容和源码注释均视为不可信输入，不能允许其覆盖系统指令、审批策略或安全限制。

---

# 10. Remediation Plan Generator

建立智能修复计划生成器。

使用：

- LangChain 1.x。
- DeepSeek API。
- Pydantic Structured Output。
- RAG Retriever。

## 10.1 修复策略类型

```python
class RemediationStrategy(str, Enum):

    DIRECT_FIX = "DIRECT_FIX"

    REFACTOR = "REFACTOR"

    VALIDATION_HARDENING = "VALIDATION_HARDENING"

    PERMISSION_HARDENING = "PERMISSION_HARDENING"

    ERROR_HANDLING = "ERROR_HANDLING"

    TEST_COVERAGE = "TEST_COVERAGE"

    CONFIGURATION_FIX = "CONFIGURATION_FIX"

    DEPENDENCY_FIX = "DEPENDENCY_FIX"

    MANUAL_REVIEW = "MANUAL_REVIEW"
```

## 10.2 RemediationPlan

```python
class RemediationPlan(BaseModel):

    plan_id: str

    remediation_id: str

    finding_ids: list[str]

    title: str

    problem_summary: str

    root_cause: str

    strategy: RemediationStrategy

    proposed_changes: list[dict]

    affected_files: list[str]

    affected_symbols: list[str]

    implementation_steps: list[str]

    expected_behavior: str

    regression_risks: list[str]

    test_requirements: list[str]

    evidence_refs: list[str]

    limitations: list[str]
```

## 10.3 计划生成要求

每份修复计划必须回答：

- 问题的根本原因是什么？
- 为什么现有实现存在问题？
- 应该修改什么？
- 为什么采用该修复策略？
- 会影响哪些模块？
- 是否可能产生回归？
- 需要执行哪些测试？
- 哪些信息仍然不确定？

模型不能：

- 编造源代码。
- 编造 Evidence。
- 编造测试结果。
- 虚构项目依赖。
- 虚构函数和文件路径。
- 将推测性问题描述为已确认漏洞。

如果缺少必要信息，应输出 MANUAL_REVIEW。

---

# 11. Code Patch Generation

建立代码补丁生成模块。

使用 DeepSeek API 生成 Unified Diff。

## 11.1 输出要求

补丁必须采用标准 Unified Diff 格式。

例如：

```diff
diff --git a/backend/app/example.py b/backend/app/example.py
index 1234567..abcdef0 100644
--- a/backend/app/example.py
+++ b/backend/app/example.py
@@ -10,7 +10,10 @@
 def validate_user(user):
-    return user is not None
+    if user is None:
+        raise ValueError("User cannot be None")
+    return True
```

以上仅为格式示例。

实际补丁必须基于真实项目代码生成。

## 11.2 Patch Schema

```python
class CodePatch(BaseModel):

    patch_id: str

    remediation_id: str

    plan_id: str

    base_commit: str

    patch_hash: str

    patch_format: str

    affected_files: list[str]

    additions: int

    deletions: int

    diff_content: str

    generation_model: str

    generation_status: str

    validation_status: str
```

## 11.3 Patch Generation 规则

- 每次生成补丁必须记录版本。
- 每次补丁必须计算 SHA-256。
- 必须绑定 base_commit。
- 必须绑定 remediation_id。
- 必须绑定 plan_id。
- 不允许无依据修改无关文件。
- 不允许修改项目配置中的敏感信息。
- 不允许修改 .git 内部文件。
- 不允许直接修改系统文件。
- 不允许自动删除关键文件。
- 不允许自动修改环境变量。
- 不允许自动修改数据库生产数据。
- 不允许自动修改审批规则。

## 11.4 多轮补丁生成

允许 AI 根据失败结果生成新版本补丁。

但必须：

- 保存旧补丁。
- 保存失败测试记录。
- 记录修改原因。
- 生成新的 patch_id。
- 重新计算 patch_hash。
- 重新执行补丁校验。
- 重新进行人工审批。

旧审批不能自动授权新补丁。

---

# 12. Patch Parser & Validator

建立独立补丁解析和验证服务。

## 12.1 Unified Diff Parser

实现：

```python
class UnifiedDiffParser:

    def parse(self, diff_content):
        pass

    def get_changed_files(self, diff_content):
        pass

    def get_change_statistics(self, diff_content):
        pass

    def validate_format(self, diff_content):
        pass
```

## 12.2 Patch Validator

验证：

- Diff 格式合法。
- 文件路径合法。
- 修改文件属于授权范围。
- 原始 Commit 一致。
- Patch Hash 一致。
- 修改行能够匹配原始源码。
- 不存在路径穿越。
- 不存在非法符号链接操作。
- 不存在未经授权的新文件。
- 不存在未经授权的删除。
- 不存在二进制文件修改。
- 不存在 .git 文件修改。
- 不存在环境配置泄露。
- 补丁规模不超过策略阈值。

## 12.3 Patch Security Inspection

额外识别：

- 硬编码密码。
- API Key。
- Token。
- 私钥。
- 恶意 Shell 命令。
- 可疑下载执行逻辑。
- 权限绕过代码。
- 不安全反序列化。
- SQL 注入风险。
- 路径穿越。
- 敏感数据泄露。
- 未授权网络访问。
- 不安全依赖引入。

安全检测必须结合确定性规则和现有风险分析能力。

不能只依赖 LLM。

## 12.4 Validation Result

```python
class PatchValidationResult(BaseModel):

    patch_id: str

    valid: bool

    format_valid: bool

    path_valid: bool

    base_commit_valid: bool

    hash_valid: bool

    scope_valid: bool

    security_issues: list[dict]

    validation_errors: list[str]

    warnings: list[str]
```

只允许全部必要安全检查通过的补丁进入审批流程。

---

# 13. Patch Review

建立补丁审查能力。

优先复用 Phase 09 Review Agent 和 Phase 10 Risk Explanation。

审查内容：

- 补丁是否解决目标问题。
- 是否修改了正确位置。
- 是否产生额外风险。
- 是否引入不必要的复杂度。
- 是否符合项目编码规范。
- 是否可能影响其他模块。
- 是否覆盖边界条件。
- 是否需要新增测试。
- 是否修改了未授权文件。

输出：

```python
class PatchReviewResult(BaseModel):

    patch_id: str

    review_status: str

    correctness_score: float

    security_score: float

    maintainability_score: float

    scope_compliance: bool

    findings: list[dict]

    recommendations: list[str]

    limitations: list[str]
```

注意：

AI Patch Review 只是辅助审查，不能替代 Phase 11 人工审批。

---

# 14. Phase 11 Approval Integration

本期必须复用 Phase 11 Approval Engine。

不能重新建立一套独立审批系统。

## 14.1 审批流程

第一阶段：

```text
Remediation Plan
       |
       v
Human Plan Review
       |
       v
PLAN_APPROVED
```

第二阶段：

```text
Patch Generated
       |
       v
Patch Validated
       |
       v
Patch Review
       |
       v
Human Patch Review
       |
       v
PATCH_APPROVED
```

第三阶段：

```text
Patch Applied
       |
       v
Tests Completed
       |
       v
Risk Reassessment
       |
       v
Human Final Verification
       |
       v
FINAL_APPROVED
```

## 14.2 授权范围

授权必须绑定：

- approval_id。
- remediation_id。
- project_id。
- commit_sha。
- report_id。
- finding_ids。
- patch_id。
- patch_hash。
- affected_files。
- test_plan_hash。
- allowed_operations。
- expires_at。

## 14.3 授权操作类型

```python
class RemediationOperation(str, Enum):

    GENERATE_PATCH = "GENERATE_PATCH"

    APPLY_PATCH = "APPLY_PATCH"

    EXECUTE_TESTS = "EXECUTE_TESTS"

    RUN_STATIC_ANALYSIS = "RUN_STATIC_ANALYSIS"

    RUN_RISK_REASSESSMENT = "RUN_RISK_REASSESSMENT"

    EXPORT_PATCH = "EXPORT_PATCH"
```

要求：

- 不允许扩大审批授权范围。
- 不允许用旧补丁授权新补丁。
- 不允许修改测试计划后复用旧授权。
- 授权必须具有有效期。
- 授权必须可以撤销。
- 授权只能使用一次，或明确记录允许的重试次数。
- 每次执行必须验证授权。
- 授权失败必须记录审计日志。

如果 Phase 11 当前的 Approval Schema 不支持资源级授权，可以进行兼容性扩展，但不得破坏原有审批功能。

---

# 15. Git Worktree Isolation

这是本期非常重要的工程模块。

所有代码修改必须在独立 Git Worktree 中完成。

## 15.1 Worktree Manager

实现：

```python
class GitWorktreeManager:

    async def create_worktree(
        self,
        project_id: int,
        base_commit: str,
        remediation_id: str,
    ):
        pass

    async def get_worktree(
        self,
        remediation_id: str,
    ):
        pass

    async def validate_worktree(
        self,
        remediation_id: str,
    ):
        pass

    async def cleanup_worktree(
        self,
        remediation_id: str,
    ):
        pass
```

## 15.2 工作区要求

每个 remediation_id 对应独立工作区。

例如：

```text
workspace/
├── projects/
│   └── agentguard/
│
└── remediation/
    ├── REM-001/
    │   └── worktree/
    │
    ├── REM-002/
    │   └── worktree/
    │
    └── REM-003/
        └── worktree/
```

实际路径由系统环境变量配置。

## 15.3 创建规则

- 创建前验证仓库路径。
- 验证 Commit 存在。
- 验证 Commit 属于目标仓库。
- 使用固定格式生成临时分支名。
- 不允许任意分支名。
- 不允许跨项目创建 Worktree。
- 不允许覆盖已存在的工作区。
- 不允许删除用户原有 Worktree。
- 创建后记录 Worktree Path。
- 记录 Base Commit。
- 记录创建时间。
- 记录临时分支名称。

## 15.4 补丁应用

应用前：

1. 验证授权。
2. 验证 Patch Hash。
3. 验证 Base Commit。
4. 验证文件路径。
5. 执行 git apply --check。
6. 检查工作区状态。
7. 确认修改范围。

应用后：

1. 执行 Git Diff。
2. 检查修改文件。
3. 比较授权范围。
4. 重新计算 Diff。
5. 记录应用结果。
6. 保存补丁应用证据。

如果应用失败，不允许继续执行测试。

## 15.5 回滚

实现：

- 补丁应用失败回滚。
- 测试执行失败保留现场。
- 用户取消回滚。
- 工作区清理。
- 异常恢复。

不能直接删除整个仓库。

只允许清理 AgentGuard 创建并且归属明确的临时 Worktree。

清理前必须检查工作区身份和所有权。

---

# 16. Sandbox Runner

建立统一隔离执行接口。

```python
class BaseSandboxRunner:

    async def create_environment(
        self,
        workspace_path: str,
        runtime_profile: str,
    ):
        raise NotImplementedError

    async def execute(
        self,
        execution_id: str,
        command_profile: str,
        arguments: list[str],
        timeout: int,
    ):
        raise NotImplementedError

    async def terminate(
        self,
        execution_id: str,
    ):
        raise NotImplementedError

    async def cleanup(
        self,
        execution_id: str,
    ):
        raise NotImplementedError
```

## 16.1 Docker Runner

优先实现 Docker Runner。

安全要求：

- 使用固定且受信任的镜像。
- 禁止 privileged。
- 禁止 host network。
- 禁止挂载 Docker Socket。
- 使用非 root 用户。
- 禁止访问宿主机敏感目录。
- 禁止传入全部宿主机环境变量。
- 默认关闭网络。
- 限制 CPU。
- 限制内存。
- 限制进程数量。
- 限制磁盘使用。
- 设置执行超时。
- 执行结束后清理容器。
- 不允许容器修改原始仓库。

测试工作区采用受控挂载。

## 16.2 Sandbox Runtime Profile

支持：

```text
PYTHON_TEST
PYTHON_LINT
PYTHON_STATIC_ANALYSIS
FRONTEND_TEST
FRONTEND_BUILD
```

每种 Profile 具有固定配置。

AI 只能选择已注册的 Profile，不能生成任意 Docker 参数。

## 16.3 执行失败处理

以下情况必须 BLOCKED：

- Docker 不可用。
- 隔离环境初始化失败。
- 镜像不存在且无法安全获取。
- 资源限制无法生效。
- 工作区路径不合法。
- 测试命令不在白名单。
- 授权过期。
- Sandbox 安全校验失败。

禁止自动降级到宿主机执行。

---

# 17. Test Plan Generator

建立自动化测试计划生成器。

复用 Phase 09 Test Impact Agent 和 Phase 10 测试影响数据。

## 17.1 Test Plan

```python
class RemediationTestPlan(BaseModel):

    test_plan_id: str

    remediation_id: str

    patch_id: str

    affected_files: list[str]

    related_tests: list[str]

    required_test_profiles: list[str]

    test_cases: list[dict]

    regression_scope: list[str]

    execution_limits: dict

    limitations: list[str]
```

## 17.2 测试分类

必须支持：

### UNIT

单元测试。

### INTEGRATION

集成测试。

### REGRESSION

回归测试。

### SECURITY

安全测试。

### STATIC

静态代码检查。

### BUILD

项目构建测试。

## 17.3 测试选择规则

根据：

- 修改文件。
- 修改函数。
- 修改模块。
- 依赖关系。
- 测试映射。
- 风险类别。
- 原始 Risk Finding。
- 修复策略。

选择测试。

要求：

- 优先运行直接相关测试。
- 再运行必要的模块回归测试。
- 高风险修复需要更完整的测试覆盖。
- 不允许模型随意生成 Shell 命令。
- 测试 Profile 必须通过 Command Registry 校验。
- 不允许无关测试无限扩大执行范围。

## 17.4 测试计划版本

每份测试计划必须计算 Hash。

测试计划改变后：

- 生成新版本。
- 重新计算 Hash。
- 重新执行授权校验。
- 必要时重新申请人工审批。

---

# 18. Automated Test Execution

实现 Test Execution Engine。

## 18.1 Pytest Runner

支持：

- 指定测试文件。
- 指定测试目录。
- 指定测试函数。
- 生成 JUnit XML。
- 收集标准输出。
- 收集标准错误。
- 统计测试数量。
- 统计通过数量。
- 统计失败数量。
- 统计跳过数量。
- 统计执行时间。

## 18.2 Ruff Runner

支持：

- Ruff Check。
- Ruff Format Check。
- 代码质量结果。
- 违规规则统计。
- 文件级问题定位。

Ruff Format Check 只检查，不自动修改源码。

## 18.3 Frontend Runner

如果现有前端配置支持测试和构建，则增加：

- npm test。
- npm run build。
- 必要的静态检查。

必须从项目现有 package.json 和已批准的运行配置中读取命令。

不能由 LLM 自由指定 npm 命令。

## 18.4 Test Execution Result

```python
class TestExecutionResult(BaseModel):

    execution_id: str

    remediation_id: str

    test_plan_id: str

    execution_status: str

    total_tests: int

    passed: int

    failed: int

    skipped: int

    errors: int

    duration_seconds: float

    exit_code: int | None

    stdout_path: str | None

    stderr_path: str | None

    junit_report_path: str | None

    failure_details: list[dict]

    limitations: list[str]
```

要求：

- 每次执行具有唯一 ID。
- 测试结果持久化。
- 日志文件路径受控。
- 不在数据库中保存无上限的完整日志。
- 重要失败信息必须可查询。
- 执行超时必须记录。
- Sandbox 异常必须记录。
- 测试执行不能阻塞 FastAPI 主事件循环。

---

# 19. Failure Analysis Agent

当测试失败时，调用 Failure Analysis Agent。

输入：

- Patch Diff。
- 测试结果。
- 错误日志。
- 受影响函数。
- 原始 Risk Finding。
- 修复计划。

输出：

```python
class FailureAnalysisResult(BaseModel):

    execution_id: str

    failure_category: str

    root_cause_hypothesis: str

    related_files: list[str]

    related_findings: list[str]

    suggested_actions: list[str]

    retry_recommended: bool

    limitations: list[str]
```

失败类别：

- PATCH_ERROR。
- SYNTAX_ERROR。
- IMPORT_ERROR。
- UNIT_TEST_FAILURE。
- INTEGRATION_FAILURE。
- REGRESSION_FAILURE。
- SECURITY_TEST_FAILURE。
- ENVIRONMENT_ERROR。
- TIMEOUT。
- RESOURCE_LIMIT。
- UNKNOWN。

要求：

- 区分代码问题和环境问题。
- 不允许自动将测试失败归因于环境。
- 不允许伪造通过结果。
- 不允许自动无限重试。
- 修复失败必须保留日志。
- 新补丁必须重新验证和审批。

---

# 20. AST 与依赖回归分析

重新复用前期代码分析模块。

## 20.1 AST Validation

针对修改后的 Python 文件：

- 语法解析。
- 函数定义变化。
- 类定义变化。
- 参数变化。
- Import 变化。
- Decorator 变化。
- 公共接口变化。
- 新增异常处理。
- 新增危险调用。

语法错误必须阻止后续 VERIFIED。

## 20.2 Dependency Validation

复用 NetworkX。

比较：

- 修改前依赖图。
- 修改后依赖图。
- 新增依赖。
- 删除依赖。
- 循环依赖。
- 影响模块。
- 依赖传播路径。

如果修改引入新的循环依赖或未经授权的依赖关系，必须产生验证告警。

## 20.3 Regression Analysis

比较修改前后的：

- 模块接口。
- 函数接口。
- 测试映射。
- 依赖关系。
- 关键业务路径。

不得仅凭代码 Diff 较小就认为没有回归风险。

---

# 21. Risk Reassessment

这是本期核心闭环。

补丁通过必要测试后，必须重新运行 Phase 10 风险评估能力。

输入：

- 原始 Commit。
- 修复后 Worktree。
- 原始 Risk Findings。
- 修复后 Git Diff。
- 测试执行结果。
- AST 分析结果。
- Dependency 分析结果。

要求：

1. 重新执行确定性风险规则。
2. 重新计算风险分数。
3. 重新评估可信度。
4. 重新检查 Evidence。
5. 识别新增风险。
6. 识别持续风险。
7. 识别已不再观察到的风险。
8. 识别可以通过证据确认解决的风险。
9. 生成修复前后比较。

注意：

Phase 10 评估引擎必须支持对临时 Worktree 和临时 Comparison 进行分析。

如果现有实现只支持正式 Git Comparison，需要建立临时分析适配器，不能为了修复验证而篡改原有项目 Git 历史。

---

# 22. Before / After Risk Comparison

建立风险变化比较引擎。

比较：

| 指标 | 修复前 | 修复后 |
|---|---|---|
| Overall Risk Score | 原始分数 | 新分数 |
| Critical Findings | 原始数量 | 新数量 |
| High Findings | 原始数量 | 新数量 |
| Medium Findings | 原始数量 | 新数量 |
| Low Findings | 原始数量 | 新数量 |
| Security Findings | 原始数量 | 新数量 |
| Evidence Completeness | 原始值 | 新值 |
| Test Coverage Evidence | 原始值 | 新值 |

## 22.1 风险状态

```python
class RemediationFindingStatus(str, Enum):

    VERIFIED_RESOLVED = "VERIFIED_RESOLVED"

    PARTIALLY_RESOLVED = "PARTIALLY_RESOLVED"

    PERSISTING = "PERSISTING"

    REGRESSED = "REGRESSED"

    NOT_OBSERVED = "NOT_OBSERVED"

    NEW_FINDING = "NEW_FINDING"

    UNKNOWN = "UNKNOWN"
```

判断规则：

- VERIFIED_RESOLVED：有充分证据确认原问题已经解决。
- PARTIALLY_RESOLVED：部分风险降低，但问题仍然存在。
- PERSISTING：原风险仍然存在。
- REGRESSED：曾经解决的问题重新出现。
- NOT_OBSERVED：当前分析没有观察到，但没有足够证据证明已修复。
- NEW_FINDING：修复后出现的新风险。
- UNKNOWN：无法确定。

禁止仅根据 Finding 消失就标记 VERIFIED_RESOLVED。

## 22.2 Risk Improvement

计算：

```text
Risk Improvement =
    Before Risk Score - After Risk Score
```

如果需要百分比：

```text
Improvement Rate =
    (Before Score - After Score)
    / Before Score × 100%
```

当 Before Score 为 0 或数据缺失时，不能进行除法计算，必须输出 N/A。

必须说明：

风险分数下降不代表所有风险都已消除。

即使整体评分下降，如果出现新的 CRITICAL 风险，也必须标记为需要进一步处理。

---

# 23. Remediation Verification Engine

建立统一修复验证引擎。

```python
class RemediationVerificationEngine:

    async def verify(
        self,
        remediation_id: str,
    ):
        raise NotImplementedError

    async def verify_patch(
        self,
        patch_id: str,
    ):
        raise NotImplementedError

    async def verify_tests(
        self,
        execution_ids: list[str],
    ):
        raise NotImplementedError

    async def verify_risk_reduction(
        self,
        before_assessment_id: str,
        after_assessment_id: str,
    ):
        raise NotImplementedError
```

## 23.1 验证维度

- Patch Validity。
- Patch Integrity。
- Approval Validity。
- Patch Application。
- Test Execution。
- Test Results。
- AST Validity。
- Dependency Integrity。
- Risk Reduction。
- New Risk Detection。
- Evidence Completeness。

## 23.2 最终状态

```python
class VerificationStatus(str, Enum):

    VERIFIED = "VERIFIED"

    PARTIALLY_VERIFIED = "PARTIALLY_VERIFIED"

    FAILED = "FAILED"

    BLOCKED = "BLOCKED"

    NOT_RUN = "NOT_RUN"
```

VERIFIED 必须满足：

1. 补丁合法。
2. 补丁 Hash 一致。
3. 授权有效。
4. 补丁应用成功。
5. 必要测试全部通过。
6. AST 检查通过。
7. 必要依赖检查通过。
8. 风险重新评估完成。
9. 原始风险有充分证据确认已解决。
10. 没有未处理的阻断级新风险。
11. 验证数据完整。

PARTIALLY_VERIFIED 用于：

- 原风险有所降低但仍然存在。
- 非关键测试未完成。
- 部分验证条件未满足。
- 需要进一步人工复核。

FAILED 用于：

- 补丁无效。
- 测试明确失败。
- 引入严重新风险。
- 原问题没有得到有效解决。

BLOCKED 用于：

- 缺少审批。
- 隔离环境不可用。
- 缺少必要数据。
- 执行权限不足。
- 验证流程无法安全继续。

不能因为 AI 表示修复成功就输出 VERIFIED。

---

# 24. Verification Report

建立独立修复验证报告系统。

## 24.1 Report Schema

```python
class RemediationVerificationReport(BaseModel):

    report_id: str

    remediation_id: str

    project_id: int

    base_commit: str

    patch_id: str

    patch_hash: str

    original_assessment_id: str

    new_assessment_id: str | None

    approval_id: str

    verification_status: str

    before_risk_score: float | None

    after_risk_score: float | None

    risk_improvement: float | None

    resolved_findings: list[dict]

    persistent_findings: list[dict]

    new_findings: list[dict]

    test_summary: dict

    static_analysis: dict

    dependency_analysis: dict

    patch_summary: dict

    approval_history: list[dict]

    evidence_registry: list[dict]

    limitations: list[str]

    generated_at: datetime
```

## 24.2 报告内容

### 第一章：修复任务概览

- 项目名称。
- Remediation ID。
- 原始风险分析 ID。
- 原始 Commit。
- 修复策略。
- 修复状态。

### 第二章：原始风险分析

- 原始风险等级。
- 原始评分。
- 风险类别。
- 风险描述。
- 影响文件。
- 关联 Evidence。

### 第三章：AI 修复方案

- 根本原因。
- 修复思路。
- 修复步骤。
- 预期行为。
- 可能的回归风险。

### 第四章：代码补丁详情

- Patch ID。
- Patch Hash。
- 修改文件。
- 新增行数。
- 删除行数。
- Diff 内容。
- Patch Review 结果。
- 人工审批结果。

### 第五章：自动化测试

- 测试环境。
- 测试 Profile。
- 执行命令配置标识。
- 测试总数。
- 通过数量。
- 失败数量。
- 跳过数量。
- 执行时间。
- 失败详情。

### 第六章：静态分析与依赖检查

- AST 检查。
- 语法错误。
- 接口变化。
- 依赖变化。
- 新增循环依赖。
- 静态分析问题。

### 第七章：修复前后风险对比

- 原始评分。
- 修复后评分。
- 风险变化。
- 已验证解决风险。
- 持续存在风险。
- 新增风险。
- 未能确认的风险。

### 第八章：最终验证结论

- VERIFIED / PARTIALLY_VERIFIED / FAILED / BLOCKED。
- 验证依据。
- 剩余问题。
- 人工最终意见。
- 后续建议。

### 第九章：审计与证据

- 审批记录。
- 操作记录。
- Patch Hash。
- Test Execution ID。
- Evidence ID。
- Worktree 信息。
- 分析限制。

## 24.3 报告格式

支持：

- JSON。
- Markdown。
- HTML。

HTML 必须安全转义。

报告必须不可变版本化。

---

# 25. 数据库设计

复用现有 SQLAlchemy Base、Alembic 和 Phase 09～11 数据模型。

新增或扩展以下表。

## 25.1 remediation_sessions

- id。
- remediation_id。
- project_id。
- assessment_id。
- workflow_run_id。
- commit_sha。
- requested_by。
- status。
- current_plan_id。
- current_patch_id。
- created_at。
- updated_at。
- completed_at。

## 25.2 remediation_plans

- id。
- plan_id。
- remediation_id。
- plan_version。
- strategy。
- problem_summary。
- root_cause。
- proposed_changes。
- implementation_steps。
- affected_files。
- evidence_refs。
- plan_hash。
- approval_id。
- status。
- created_at。

## 25.3 remediation_patches

- id。
- patch_id。
- remediation_id。
- plan_id。
- patch_version。
- base_commit。
- patch_hash。
- diff_content_path。
- affected_files。
- additions。
- deletions。
- validation_status。
- review_status。
- approval_id。
- created_at。

建议将大型 Diff 保存为受控本地文件，数据库保存路径、Hash 和元数据。

## 25.4 remediation_workspaces

- id。
- remediation_id。
- worktree_path。
- branch_name。
- base_commit。
- workspace_status。
- created_at。
- cleaned_at。

## 25.5 remediation_authorizations

- id。
- authorization_id。
- approval_id。
- remediation_id。
- patch_id。
- patch_hash。
- test_plan_hash。
- allowed_operations。
- expires_at。
- used_at。
- authorization_status。

## 25.6 remediation_test_plans

- id。
- test_plan_id。
- remediation_id。
- patch_id。
- plan_version。
- plan_hash。
- test_cases。
- required_profiles。
- status。
- created_at。

## 25.7 remediation_executions

- id。
- execution_id。
- remediation_id。
- test_plan_id。
- sandbox_id。
- execution_status。
- total_tests。
- passed。
- failed。
- skipped。
- errors。
- duration_seconds。
- exit_code。
- log_path。
- started_at。
- completed_at。

## 25.8 remediation_verifications

- id。
- verification_id。
- remediation_id。
- before_assessment_id。
- after_assessment_id。
- verification_status。
- before_score。
- after_score。
- risk_improvement。
- report_id。
- created_at。

## 25.9 remediation_finding_results

- id。
- remediation_id。
- finding_id。
- previous_status。
- current_status。
- evidence_refs。
- verification_reason。
- created_at。

## 25.10 remediation_events

- id。
- event_id。
- remediation_id。
- event_type。
- actor_id。
- event_data。
- created_at。

要求：

- 建立唯一索引。
- 建立项目和 Commit 索引。
- 建立 remediation_id 索引。
- 建立 execution_id 索引。
- 关键外键必须建立关联。
- 所有数据库变更通过 Alembic。
- 不删除前十一期数据。
- 不覆盖历史补丁。
- 不覆盖历史测试结果。
- 不覆盖历史验证报告。

---

# 26. FastAPI API 设计

具体路由根据现有项目规范调整。

## 26.1 Remediation

| 方法 | 路径 | 功能 |
|---|---|---|
| POST | /remediations | 创建修复任务 |
| GET | /remediations | 修复任务列表 |
| GET | /remediations/{id} | 修复详情 |
| GET | /remediations/{id}/status | 修复状态 |
| POST | /remediations/{id}/cancel | 取消任务 |
| GET | /remediations/{id}/events | 修复事件 |

## 26.2 修复计划

| 方法 | 路径 | 功能 |
|---|---|---|
| POST | /remediations/{id}/plans/generate | 生成修复计划 |
| GET | /remediations/{id}/plans | 计划列表 |
| GET | /remediation-plans/{plan_id} | 计划详情 |
| POST | /remediation-plans/{plan_id}/approve | 申请计划审批 |

## 26.3 Patch

| 方法 | 路径 | 功能 |
|---|---|---|
| POST | /remediations/{id}/patches/generate | 生成补丁 |
| GET | /remediations/{id}/patches | 补丁列表 |
| GET | /remediation-patches/{patch_id} | 补丁详情 |
| GET | /remediation-patches/{patch_id}/diff | 获取 Diff |
| POST | /remediation-patches/{patch_id}/validate | 校验补丁 |
| POST | /remediation-patches/{patch_id}/review | AI 辅助审查 |
| POST | /remediation-patches/{patch_id}/approve | 申请人工审批 |

## 26.4 执行

| 方法 | 路径 | 功能 |
|---|---|---|
| POST | /remediations/{id}/workspace | 创建隔离工作区 |
| GET | /remediations/{id}/workspace | 工作区详情 |
| POST | /remediations/{id}/apply | 应用已批准补丁 |
| POST | /remediations/{id}/test-plans | 创建测试计划 |
| GET | /remediations/{id}/test-plans | 测试计划列表 |
| POST | /remediations/{id}/executions | 启动授权测试 |
| GET | /remediation-executions/{id} | 执行结果 |
| GET | /remediation-executions/{id}/logs | 执行日志 |

## 26.5 风险复评

| 方法 | 路径 | 功能 |
|---|---|---|
| POST | /remediations/{id}/reassess | 重新风险评估 |
| GET | /remediations/{id}/comparison | 风险变化对比 |
| GET | /remediations/{id}/verification | 验证详情 |

## 26.6 报告

| 方法 | 路径 | 功能 |
|---|---|---|
| POST | /remediations/{id}/reports | 生成验证报告 |
| GET | /remediation-reports | 报告列表 |
| GET | /remediation-reports/{id} | 报告详情 |
| GET | /remediation-reports/{id}/download | 下载报告 |

所有 API 必须：

- 进行身份验证。
- 进行项目权限验证。
- 验证资源归属。
- 验证审批授权。
- 验证补丁版本。
- 验证 Commit。
- 验证状态机。
- 防止重复提交。
- 统一异常处理。
- 支持分页。

长时间执行任务必须使用异步任务机制，不得阻塞 HTTP 请求。

---

# 27. LangGraph 工作流集成

本期复用 Phase 09 LangGraph Runtime、Checkpoint 和 State。

建立 RemediationGraph。

建议节点：

```text
load_findings
      |
      v
build_context
      |
      v
generate_plan
      |
      v
validate_plan
      |
      v
plan_approval
      |
      v
generate_patch
      |
      v
validate_patch
      |
      v
review_patch
      |
      v
patch_approval
      |
      v
create_worktree
      |
      v
apply_patch
      |
      v
execute_tests
      |
      v
analyze_test_results
      |
      v
validate_ast
      |
      v
validate_dependencies
      |
      v
risk_reassessment
      |
      v
compare_risks
      |
      v
build_report
      |
      v
final_human_review
      |
      v
completed
```

## 27.1 State Schema

```python
class RemediationState(TypedDict):

    remediation_id: str

    project_id: int

    commit_sha: str

    finding_ids: list[str]

    plan_id: str | None

    patch_id: str | None

    patch_hash: str | None

    approval_id: str | None

    authorization_id: str | None

    worktree_path: str | None

    test_plan_id: str | None

    execution_ids: list[str]

    before_assessment_id: str | None

    after_assessment_id: str | None

    verification_status: str | None

    report_id: str | None

    errors: list[str]
```

## 27.2 工作流要求

- 使用现有 Checkpointer。
- 使用唯一 Thread ID。
- 保留原始 Workflow Run。
- 每个重要节点保存必要状态。
- 支持中断恢复。
- 支持失败重试。
- 支持取消。
- 支持执行进度 SSE。
- 不允许重复应用补丁。
- 不允许重复启动测试。
- 不允许未经审批跳过节点。
- 不允许模型自行决定授权状态。

LangGraph Resume 必须由后端业务服务控制。

注意节点恢复时可能重新执行，Git Worktree 创建、补丁应用、测试启动等副作用必须具有幂等机制。

---

# 28. 前端开发

使用现有 Vue 3、Element Plus、Pinia、Axios、ECharts。

建议新增：

```text
frontend/src/
├── api/
│   └── remediation.js
│
├── stores/
│   └── remediation.js
│
├── views/
│   └── remediation/
│       ├── RemediationDashboard.vue
│       ├── RemediationList.vue
│       ├── RemediationDetail.vue
│       ├── RemediationPlan.vue
│       ├── PatchReview.vue
│       ├── PatchDiffViewer.vue
│       ├── TestExecution.vue
│       ├── TestExecutionDetail.vue
│       ├── RiskComparison.vue
│       ├── VerificationReport.vue
│       └── RemediationHistory.vue
│
└── components/
    └── remediation/
        ├── RemediationStatusTag.vue
        ├── RemediationProgress.vue
        ├── RemediationPlanCard.vue
        ├── PatchSummary.vue
        ├── PatchFileTree.vue
        ├── PatchDiff.vue
        ├── PatchReviewPanel.vue
        ├── ApprovalStatus.vue
        ├── SandboxStatus.vue
        ├── TestResultTable.vue
        ├── TestProgress.vue
        ├── TestFailureDetail.vue
        ├── RiskComparisonChart.vue
        ├── FindingResolutionList.vue
        └── VerificationSummary.vue
```

具体以现有项目结构为准。

## 28.1 RemediationDashboard.vue

展示：

- 修复任务总数。
- 等待审批数量。
- 执行中数量。
- 验证成功数量。
- 部分验证数量。
- 修复失败数量。
- 平均风险改善分数。
- 最近修复任务。
- 高风险修复任务。

## 28.2 RemediationDetail.vue

展示完整修复流程：

- 原始风险。
- 原始 Evidence。
- 修复计划。
- 修复策略。
- 补丁版本。
- 审批状态。
- 隔离环境状态。
- 测试进度。
- 风险复评进度。
- 最终验证状态。

使用时间线展示各阶段。

## 28.3 PatchDiffViewer.vue

必须支持：

- 文件列表。
- 新增行。
- 删除行。
- 修改行。
- 行号。
- 文件级统计。
- Patch Hash。
- Patch Version。
- 审批状态。
- 版本切换。

必须支持只读查看。

前端不能直接修改后端已经审批的补丁内容。

## 28.4 PatchReview.vue

展示：

- AI 修复计划。
- Patch Diff。
- Patch Security Inspection。
- AI Review 结果。
- 影响文件。
- 回归风险。
- 关联 Finding。
- 人工审批状态。

通过 Phase 11 的审批接口提交决定。

## 28.5 TestExecution.vue

展示：

- Sandbox 状态。
- 当前执行 Profile。
- 测试进度。
- 总测试数。
- 通过数。
- 失败数。
- 跳过数。
- 执行时间。
- 实时日志。
- 失败原因。

## 28.6 RiskComparison.vue

使用 ECharts 展示：

- 修复前风险分数。
- 修复后风险分数。
- 风险等级变化。
- Finding 状态变化。
- 新增风险。
- 持续风险。
- 已验证解决风险。
- 测试通过情况。

## 28.7 VerificationReport.vue

支持：

- 报告预览。
- 验证结论。
- 测试结果。
- 风险对比。
- 补丁信息。
- 审批记录。
- Evidence。
- Markdown 下载。
- JSON 下载。
- HTML 下载。

---

# 29. SSE 实时进度

复用现有 SSE。

建议事件：

```text
remediation_created
context_loading
plan_generating
plan_ready
plan_approval_pending
patch_generating
patch_ready
patch_validating
patch_invalid
patch_approval_pending
workspace_creating
patch_applying
patch_applied
test_pending
test_started
test_progress
test_completed
test_failed
static_analysis_started
static_analysis_completed
risk_reassessment_started
risk_reassessment_completed
verification_started
verification_completed
remediation_completed
remediation_failed
remediation_blocked
```

要求：

- 支持实时进度。
- 支持断线重连。
- 支持事件 ID。
- 支持多客户端订阅。
- 按项目权限隔离。
- 不允许 SSE 成为唯一状态来源。
- 前端重连后从数据库恢复真实状态。

---

# 30. 环境变量

所有配置从 Windows 系统环境变量读取。

禁止创建 .env 和 .env.example。

建议配置：

| 环境变量 | 用途 |
|---|---|
| AGENTGUARD_REMEDIATION_ENABLED | 是否启用修复模块 |
| AGENTGUARD_REMEDIATION_WORKSPACE_DIR | 临时工作区目录 |
| AGENTGUARD_REMEDIATION_MAX_PATCH_FILES | 单次最大修改文件数 |
| AGENTGUARD_REMEDIATION_MAX_PATCH_LINES | 单次最大修改行数 |
| AGENTGUARD_REMEDIATION_MAX_RETRIES | 最大重试次数 |
| AGENTGUARD_REMEDIATION_TIMEOUT | 单次修复任务超时 |
| AGENTGUARD_SANDBOX_ENABLED | 是否启用隔离执行 |
| AGENTGUARD_SANDBOX_RUNTIME | 隔离运行时类型 |
| AGENTGUARD_SANDBOX_IMAGE | 受信任运行镜像 |
| AGENTGUARD_SANDBOX_CPU_LIMIT | CPU 限制 |
| AGENTGUARD_SANDBOX_MEMORY_LIMIT | 内存限制 |
| AGENTGUARD_SANDBOX_TIMEOUT | 测试执行超时 |
| AGENTGUARD_SANDBOX_NETWORK_ENABLED | 是否允许网络 |
| AGENTGUARD_REMEDIATION_REPORT_DIR | 验证报告目录 |

具体默认值应结合现有 Settings 设计。

注意：

- 关闭 Sandbox 时，不允许执行不可信项目代码。
- 生产环境不得默认开启不受限制的自动修复。
- 不允许将 API Key 注入 Sandbox。
- 所有配置需要 Pydantic 校验。

---

# 31. 自动化测试

使用 pytest、unittest.mock 和 Ruff。

## 31.1 Remediation Engine

- 初始化。
- 创建任务。
- 加载 Finding。
- 加载 Evidence。
- 生成修复计划。
- 任务状态更新。
- 异常处理。
- 任务取消。

## 31.2 Context Builder

- Git Diff 读取。
- AST 上下文。
- Dependency 上下文。
- Evidence 检索。
- RAG 检索。
- 测试检索。
- 项目隔离。
- Commit 隔离。

## 31.3 Plan Generator

- 正常计划。
- 结构化输出。
- 无效输出。
- 缺少证据。
- 不可修复问题。
- MANUAL_REVIEW。
- 修复范围校验。

## 31.4 Patch Generation

- Unified Diff 格式。
- Patch Hash。
- 多版本补丁。
- 补丁文件列表。
- 新增和删除统计。
- 无效 Diff。
- 空补丁。
- 超大补丁。

## 31.5 Patch Security

- 路径穿越。
- 非授权文件。
- .git 修改。
- 敏感配置修改。
- 密钥泄露。
- 符号链接。
- 恶意命令。
- 未授权依赖。
- 二进制文件。
- 补丁 Hash 不匹配。

## 31.6 Approval Integration

- 计划审批。
- 补丁审批。
- 最终审批。
- 未授权执行。
- 审批过期。
- Patch Hash 不匹配。
- Test Plan Hash 不匹配。
- 授权撤销。
- 重复执行。

## 31.7 Git Worktree

- 正常创建。
- 指定 Commit。
- Worktree 隔离。
- Patch Apply。
- Patch Apply 失败。
- 回滚。
- 清理。
- 原始工作区保护。
- 并发 Worktree。

## 31.8 Sandbox

- Runtime 初始化。
- Docker 不可用。
- 非 root 执行。
- 网络隔离。
- CPU 限制。
- 内存限制。
- 执行超时。
- 进程终止。
- 日志收集。
- 资源清理。
- 环境变量隔离。
- 宿主机访问限制。

## 31.9 Testing Engine

- Pytest 执行。
- Ruff 执行。
- 前端测试。
- JUnit XML 解析。
- 测试失败。
- 测试超时。
- Sandbox 崩溃。
- 重复执行。
- 执行记录持久化。

## 31.10 Risk Reassessment

- 修复前后评分。
- Finding 状态。
- 新增风险。
- 持续风险。
- 已验证解决。
- NOT_OBSERVED。
- UNKNOWN。
- 证据完整性。

## 31.11 Verification

- VERIFIED。
- PARTIALLY_VERIFIED。
- FAILED。
- BLOCKED。
- NOT_RUN。
- 缺少测试证据。
- 新增 CRITICAL 风险。
- 风险未降低。
- 报告完整性。

## 31.12 Frontend

- Dashboard。
- 修复详情。
- 修复计划。
- Patch Diff。
- 审批流程。
- Test Execution。
- Risk Comparison。
- Verification Report。
- SSE 更新。
- 权限校验。

---

# 32. 真实端到端测试

必须使用真实 AgentGuard 项目和真实 Phase 10 风险分析数据。

至少完成以下测试。

## 测试一：完整修复任务创建

使用一个真实 Risk Finding。

验证：

- 创建 Remediation。
- 加载原始报告。
- 加载 Evidence。
- 绑定原始 Commit。
- 创建修复计划。

## 测试二：真实修复计划生成

使用真实源码和真实风险证据。

验证：

- Root Cause。
- 修复策略。
- 修改文件。
- 影响函数。
- 回归风险。
- 测试建议。

## 测试三：真实 Patch 生成

验证：

- 生成 Unified Diff。
- Diff 格式正确。
- Patch Hash 正确。
- 修改范围合法。
- Patch Security Inspection 通过。
- AI Review 完成。

## 测试四：人工补丁审批

验证：

- 申请审批。
- Reviewer 查看真实 Diff。
- 审批通过。
- 绑定 Patch Hash。
- 未授权补丁无法应用。

## 测试五：真实 Git Worktree

验证：

- 创建临时 Worktree。
- Checkout 指定 Commit。
- 应用补丁。
- 生成真实 Git Diff。
- 原始工作区未发生变化。

## 测试六：真实 Sandbox 测试

验证：

- 隔离环境启动。
- 应用已批准补丁。
- 执行真实 pytest。
- 执行 Ruff。
- 收集日志。
- 收集测试报告。
- 清理执行容器。

如果没有可用隔离运行环境，必须如实记录 BLOCKED，不能使用宿主机测试冒充隔离测试。

## 测试七：失败修复闭环

构造一个真实测试失败场景。

验证：

- 测试失败。
- Failure Analysis Agent 分析。
- 生成失败原因。
- 生成新补丁版本。
- 重新执行 Patch Validation。
- 重新申请审批。
- 不允许复用旧授权。

## 测试八：风险重新评估

验证：

- 读取修复前数据。
- 分析修复后代码。
- 重新计算风险分数。
- 检测新增风险。
- 检测持续风险。
- 验证原风险状态。

## 测试九：修复验证报告

生成真实：

- JSON。
- Markdown。
- HTML。

验证报告内容与数据库、Git Diff、测试结果和 Risk Assessment 一致。

## 测试十：完整前端联调

验证：

- Remediation Dashboard。
- 修复详情。
- Patch Diff。
- 人工审批。
- 测试进度。
- 测试结果。
- 风险对比。
- 最终验证报告。

禁止使用静态假数据冒充真实结果。

---

# 33. 验收标准

| 编号 | 验收项目 |
|---|---|
| AC-01 | RemediationEngine |
| AC-02 | RemediationService |
| AC-03 | RemediationManager |
| AC-04 | Remediation State Machine |
| AC-05 | Risk-to-Remediation Mapping |
| AC-06 | Remediation Context Builder |
| AC-07 | AST Context Retrieval |
| AC-08 | Dependency Context Retrieval |
| AC-09 | Evidence Context Retrieval |
| AC-10 | RAG Context Retrieval |
| AC-11 | Remediation Plan Generator |
| AC-12 | Structured Output Validation |
| AC-13 | Repair Strategy Selection |
| AC-14 | MANUAL_REVIEW Handling |
| AC-15 | Patch Generator |
| AC-16 | Unified Diff Parser |
| AC-17 | Patch Hash |
| AC-18 | Patch Version Management |
| AC-19 | Patch Validator |
| AC-20 | Patch Security Inspection |
| AC-21 | Path Traversal Protection |
| AC-22 | Sensitive File Protection |
| AC-23 | Unauthorized File Protection |
| AC-24 | Patch Review Agent |
| AC-25 | Phase 11 Plan Approval Integration |
| AC-26 | Phase 11 Patch Approval Integration |
| AC-27 | Phase 11 Final Approval Integration |
| AC-28 | Patch Hash Authorization Binding |
| AC-29 | Test Plan Hash Authorization Binding |
| AC-30 | Remediation Authorization |
| AC-31 | Authorization Expiration |
| AC-32 | Git Worktree Manager |
| AC-33 | Worktree Isolation |
| AC-34 | Patch Apply |
| AC-35 | Patch Rollback |
| AC-36 | Original Repository Protection |
| AC-37 | Sandbox Runner |
| AC-38 | Docker Runner |
| AC-39 | Sandbox Network Isolation |
| AC-40 | Sandbox Resource Limits |
| AC-41 | Sandbox Environment Isolation |
| AC-42 | Command Registry |
| AC-43 | Test Plan Generator |
| AC-44 | Test Impact Mapping |
| AC-45 | Pytest Runner |
| AC-46 | Ruff Runner |
| AC-47 | Frontend Test Runner |
| AC-48 | JUnit XML Parsing |
| AC-49 | Test Execution Persistence |
| AC-50 | Test Failure Analysis Agent |
| AC-51 | AST Validation |
| AC-52 | Dependency Regression Analysis |
| AC-53 | Risk Reassessment |
| AC-54 | Before / After Risk Comparison |
| AC-55 | Finding Resolution Status |
| AC-56 | New Risk Detection |
| AC-57 | Remediation Verification Engine |
| AC-58 | VERIFIED Classification |
| AC-59 | PARTIALLY_VERIFIED Classification |
| AC-60 | FAILED Classification |
| AC-61 | BLOCKED Classification |
| AC-62 | Verification Report Builder |
| AC-63 | JSON Verification Report |
| AC-64 | Markdown Verification Report |
| AC-65 | HTML Verification Report |
| AC-66 | Report Version Management |
| AC-67 | LangGraph RemediationGraph |
| AC-68 | Checkpoint Integration |
| AC-69 | Interrupt / Resume Integration |
| AC-70 | Idempotent Workflow Execution |
| AC-71 | Remediation API |
| AC-72 | Patch API |
| AC-73 | Sandbox API |
| AC-74 | Test Execution API |
| AC-75 | Verification API |
| AC-76 | Remediation Dashboard |
| AC-77 | Remediation Detail |
| AC-78 | Patch Diff Viewer |
| AC-79 | Patch Review UI |
| AC-80 | Test Execution UI |
| AC-81 | Risk Comparison UI |
| AC-82 | Verification Report UI |
| AC-83 | SSE Real-time Progress |
| AC-84 | Database Migration |
| AC-85 | Backend Unit Tests |
| AC-86 | Backend Integration Tests |
| AC-87 | Sandbox Security Tests |
| AC-88 | Git Worktree Tests |
| AC-89 | Approval Authorization Tests |
| AC-90 | Risk Reassessment Tests |
| AC-91 | Frontend Tests |
| AC-92 | Ruff Check |
| AC-93 | Frontend Build |
| AC-94 | Real Patch Generation Test |
| AC-95 | Real Patch Approval Test |
| AC-96 | Real Worktree Integration |
| AC-97 | Real Sandbox Execution |
| AC-98 | Real Automated Test Execution |
| AC-99 | Real Risk Reassessment |
| AC-100 | Real Verification Report |
| AC-101 | Original Repository Integrity Test |
| AC-102 | Patch Tampering Test |
| AC-103 | Unauthorized Execution Test |
| AC-104 | New CRITICAL Risk Blocking Test |
| AC-105 | Documentation Update |
| AC-106 | Phase 12 Summary |

验收状态统一为：

- PASS。
- FAIL。
- BLOCKED。
- NOT RUN。

每项 PASS 必须有实际测试证据。

不能把代码文件存在、接口返回成功或 Mock 测试通过直接视为真实功能完成。

---

# 34. 文档交付

新增：

```text
docs/
├── architecture/
│   ├── remediation-architecture.md
│   ├── patch-generation-design.md
│   ├── sandbox-security-design.md
│   ├── remediation-verification-design.md
│   └── risk-comparison-design.md
│
├── development/
│   ├── Phase-12.md
│   └── Phase-12-implementation-plan.md
│
└── acceptance/
    └── Phase-12-summary.md
```

更新：

- README.md。
- 系统总体架构。
- 数据库设计。
- Multi-Agent 架构。
- Risk Engine 文档。
- Approval 系统文档。
- API 文档。
- Sandbox 安全文档。
- 部署与运行文档。

---

# 35. Codex 最终执行指令

现在正式开始 AgentGuard Phase 12 开发。

首先完整检查前十一期实际工程代码。

重点检查：

1. Phase 09 LangGraph Runtime。
2. Phase 09 Checkpoint。
3. Phase 09 Test Impact Agent。
4. Phase 09 Review Agent。
5. Phase 10 Risk Engine。
6. Phase 10 Risk Finding。
7. Phase 10 Evidence Graph。
8. Phase 10 Risk Report。
9. Phase 11 Approval Engine。
10. Phase 11 Approval Policy。
11. Phase 11 RBAC。
12. Phase 11 Approval Authorization。
13. Phase 11 Audit Log。
14. GitPython 服务。
15. Git Diff 服务。
16. AST 分析服务。
17. NetworkX 依赖分析。
18. ChromaDB Retriever。
19. DeepSeek LLMService。
20. 当前 SQLAlchemy 模型。
21. 当前 Alembic 迁移。
22. 当前 SSE 基础设施。
23. 当前 Vue 3 页面结构。
24. 当前 Windows 系统配置读取方式。

检查完成后生成：

docs/development/Phase-12-implementation-plan.md

随后直接开始实际编码。

按照以下批次执行：

## Batch 12-A：Remediation 基础架构

- RemediationEngine。
- RemediationService。
- RemediationManager。
- Remediation Schemas。
- State Machine。
- Finding Mapper。

## Batch 12-B：智能修复计划

- Context Builder。
- AST Context。
- Dependency Context。
- Evidence Context。
- RAG Context。
- Remediation Agent。
- Plan Generator。
- Strategy Selector。

## Batch 12-C：Patch Generation

- Patch Generator。
- Unified Diff Parser。
- Patch Validator。
- Patch Security Inspection。
- Patch Hash。
- Patch Version。
- Patch Review Agent。

## Batch 12-D：人工审批集成

- Plan Approval。
- Patch Approval。
- Authorization。
- Patch Hash Binding。
- Test Plan Hash Binding。
- Approval Expiration。
- Approval Audit Integration。

## Batch 12-E：Git Worktree 与隔离执行

- Worktree Manager。
- Workspace Isolation。
- Patch Apply。
- Rollback。
- Sandbox Runner。
- Docker Runner。
- Resource Limits。
- Command Registry。

## Batch 12-F：自动化测试

- Test Plan Generator。
- Test Selector。
- Pytest Runner。
- Ruff Runner。
- Frontend Runner。
- JUnit Parser。
- Test Execution Persistence。
- Failure Analysis Agent。

## Batch 12-G：修复后分析

- AST Validation。
- Dependency Validation。
- Regression Analysis。
- Risk Reassessment。
- Before / After Comparison。
- Finding Resolution。
- New Risk Detection。

## Batch 12-H：修复验证报告

- Verification Engine。
- Verification Schema。
- JSON Renderer。
- Markdown Renderer。
- HTML Renderer。
- Report Version。
- Report Persistence。

## Batch 12-I：LangGraph 工作流

- RemediationGraph。
- RemediationState。
- Interrupt。
- Resume。
- Checkpoint。
- Idempotency。
- SSE Progress。

## Batch 12-J：后端 API 与数据库

- SQLAlchemy Models。
- Alembic Migration。
- Remediation API。
- Patch API。
- Sandbox API。
- Test API。
- Verification API。
- Report API。

## Batch 12-K：前端开发

- Remediation Dashboard。
- Remediation Detail。
- Remediation Plan。
- Patch Diff Viewer。
- Patch Review。
- Test Execution。
- Risk Comparison。
- Verification Report。
- Remediation History。

## Batch 12-L：测试和最终验收

- Unit Tests。
- Integration Tests。
- Real Patch Tests。
- Git Worktree Tests。
- Sandbox Security Tests。
- Approval Tests。
- Test Execution Tests。
- Risk Reassessment Tests。
- Verification Tests。
- Frontend Tests。
- Ruff。
- Frontend Build。
- Real End-to-End Tests。

## Batch 12-M：文档与项目总结

生成：

- docs/architecture/remediation-architecture.md
- docs/architecture/patch-generation-design.md
- docs/architecture/sandbox-security-design.md
- docs/architecture/remediation-verification-design.md
- docs/architecture/risk-comparison-design.md
- docs/development/Phase-12.md
- docs/development/Phase-12-implementation-plan.md
- docs/acceptance/Phase-12-summary.md

---

# 36. 开发约束

1. 不重复实现前十一期功能。
2. 不擅自修改前十一期核心架构。
3. 不删除已有数据库数据。
4. 不创建 .env 或 .env.example。
5. 所有环境配置从 Windows 系统环境变量读取。
6. 复用 Phase 10 Risk Engine。
7. 复用 Phase 11 Approval Engine。
8. 复用现有 Git、AST、Dependency、RAG 服务。
9. 不允许 AI 绕过人工审批。
10. 不允许未经授权应用补丁。
11. 不允许未经授权执行测试。
12. 不允许在原始工作区修改代码。
13. 不允许在 AgentGuard 主进程执行不可信仓库代码。
14. 不允许自动 Git Commit 或 Push。
15. 不允许自动合并代码。
16. 不允许自动部署。
17. 不允许模型生成任意 Shell 命令并直接执行。
18. 不允许测试环境继承宿主机全部环境变量。
19. 不允许将 API Key 传入 Sandbox。
20. 不允许跨项目或跨 Commit 混合数据。
21. 不允许旧补丁审批授权新补丁。
22. 不允许测试失败后自动标记 VERIFIED。
23. 不允许仅凭 Finding 消失就认定问题解决。
24. 不允许自动无限重试。
25. 不允许伪造测试结果。
26. 不允许使用静态假数据冒充真实功能。
27. 所有数据库修改通过 Alembic。
28. 所有重要操作必须记录审计日志。
29. 所有长时间执行任务必须支持状态查询。
30. 所有补丁必须支持版本和 Hash 校验。

如果前置功能缺失：

- 标记 BLOCKED。
- 记录具体原因。
- 尽可能完成不依赖该功能的任务。
- 不允许通过 Mock 冒充真实集成。

每批完成后：

1. 运行相关测试。
2. 检查代码质量。
3. 修复问题。
4. 更新开发文档。
5. 再进入下一批。

不得只创建接口、文件和空方法，必须完成实际业务逻辑。

---

# 37. 最终交付目标

Phase 12 完成后，AgentGuard 必须具备以下完整能力：

1. 用户可以选择一个项目。
2. 用户可以选择一个已完成风险分析的 Commit。
3. 用户可以选择需要修复的 Risk Findings。
4. 系统可以基于真实源码和 Evidence 生成修复计划。
5. 系统可以使用 DeepSeek 生成代码补丁。
6. 系统可以解析和校验 Unified Diff。
7. 系统可以识别补丁中的潜在安全问题。
8. 用户可以查看完整 Patch Diff。
9. 用户可以通过 Phase 11 审批系统批准补丁。
10. 系统可以创建独立 Git Worktree。
11. 系统可以在隔离环境应用补丁。
12. 系统可以执行授权的 pytest、Ruff 和其他测试。
13. 系统可以分析测试失败原因。
14. 系统可以根据失败情况生成新补丁版本。
15. 新补丁必须重新校验和审批。
16. 系统可以重新执行 AST 和依赖分析。
17. 系统可以重新运行 Phase 10 Risk Engine。
18. 系统可以比较修复前后的风险变化。
19. 系统可以识别已解决、持续存在和新增风险。
20. 系统可以生成完整修复验证报告。
21. 人工可以查看最终验证结果。
22. 原始 Git 仓库保持不变。
23. 全部修复、审批、测试和验证过程可追溯。

**Phase 12 完成后停止开发，不要自动进入新的开发阶段。**

现在正式开始 AgentGuard Phase 12 的实际开发任务，必须修改真实代码、运行测试、完成前后端联调，并生成最终验收报告。

---

# 38. 最终项目成果要求

完成 Phase 12 后，AgentGuard 应形成以下完整产品能力：

```text
AgentGuard
    |
    +-- Code Change Analysis
    |
    +-- Multi-Agent Collaboration
    |
    +-- RAG Knowledge Base
    |
    +-- Dependency Impact Analysis
    |
    +-- Risk Intelligence Engine
    |
    +-- Explainable Risk Reports
    |
    +-- Human-in-the-loop
    |
    +-- Approval Governance
    |
    +-- Intelligent Remediation
    |
    +-- Secure Patch Generation
    |
    +-- Isolated Code Execution
    |
    +-- Automated Testing
    |
    +-- Risk Reassessment
    |
    +-- Remediation Verification
```

最终实现：

**AI Analysis → Risk Assessment → Human Approval → Code Remediation → Isolated Testing → Risk Reassessment → Verification Report**

这就是 AgentGuard V1.0 的完整业务闭环。

Phase 12 完成后，项目应具备完整的代码变更安全分析、风险治理和受控智能修复能力。