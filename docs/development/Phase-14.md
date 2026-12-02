# AgentGuard V1.0 — Phase 14 统一报告系统、数据可视化与用户体验优化开发任务书

**项目名称：** AgentGuard  
**开发阶段：** Phase 14  
**阶段名称：** Unified Reporting, Data Visualization & User Experience  
**前置阶段：** Phase 01～13  
**核心技术：** FastAPI、Pydantic、SQLAlchemy、SQLite、Vue 3、Pinia、Element Plus、ECharts  
**开发环境：** Windows  
**测试工具：** pytest、unittest.mock、Ruff  
**开发目标：** 整合前十三期业务成果，建立统一报告中心、数据统计体系、可视化 Dashboard 和完整用户操作流程。

---

# 1. 项目背景

AgentGuard 是一个基于 AI Agent 的代码变更安全分析、风险治理和智能修复验证平台。

前十三期已经规划并开展以下业务能力建设：

- Git 项目管理。
- Commit 版本管理。
- Git Diff 分析。
- Python AST 静态分析。
- NetworkX 依赖影响分析。
- ChromaDB RAG 知识库。
- DeepSeek 模型调用。
- LangChain 1.x。
- LangGraph 多 Agent 工作流。
- Evidence 证据管理。
- 智能风险评估。
- 确定性风险评分。
- 人工审查与审批。
- 智能修复计划。
- 代码补丁生成。
- 隔离测试执行。
- 风险重新评估。
- 修复验证报告。
- 异步任务调度。
- SSE 实时进度。
- 任务历史和执行日志。

当前各业务模块可能已经具有独立的报告、统计接口和前端页面。

本期重点不再开发新的核心业务算法，而是解决：

1. 报告格式不统一。
2. 报告入口分散。
3. 页面之间缺少有效关联。
4. 数据统计口径不一致。
5. 测试结果报告不完整。
6. Dashboard 未充分展示真实业务数据。
7. 风险和依赖图可视化体验不足。
8. 用户操作流程复杂。
9. 前端组件重复。
10. 系统界面风格不统一。

最终形成一个可完整演示、可日常使用、可追溯分析结果的软件产品。

---

# 2. 开发前置要求

开发前必须阅读：

- AGENTS.md。
- README.md。
- docs/development/Phase-01.md 至 Phase-13.md。
- docs/acceptance/Phase-01-summary.md 至 Phase-13-summary.md。
- docs/architecture/database-design.md。
- docs/architecture/multi-agent-architecture.md。
- docs/architecture/risk-engine-architecture.md。
- docs/architecture/approval-system-architecture.md。
- docs/architecture/remediation-architecture.md。
- docs/architecture/task-management-design.md。
- docs/architecture/unified-sse-design.md。

如果部分文档不存在，检查实际工程代码，不得猜测已有实现。

重点检查：

1. Phase 02 MainLayout。
2. Phase 03 项目管理页面。
3. Phase 04 Git Diff 页面。
4. Phase 05 AST 分析页面。
5. Phase 06 Dependency Graph。
6. Phase 07 Knowledge Base 页面。
7. Phase 08 LLM Playground。
8. Phase 09 Agent Workflow 页面。
9. Phase 10 Risk Report。
10. Phase 11 Approval Dashboard。
11. Phase 12 Verification Report。
12. Phase 13 Task Center。
13. 独立测试计划与测试执行入口。
14. 现有报告生成接口。
15. 现有报告下载接口。
16. 现有数据库报告相关表。
17. 当前 ECharts 使用方式。
18. 当前 Vue Router 路由结构。
19. 当前 Pinia Store。
20. 当前统一 API 请求封装。
21. 当前权限和认证机制。
22. 当前全局样式。

检查完成后生成：

docs/development/Phase-14-implementation-plan.md

明确：

- 已有报告类型。
- 已有统计接口。
- 已有可视化组件。
- 页面重复情况。
- 数据来源。
- 页面关联关系。
- 可直接复用的功能。
- 需要整合的功能。
- 原始软件需求遗漏项。
- 实际实施方案。

检查完成后直接开始编码，不需要等待用户逐批确认。

---

# 3. 本期核心开发目标

必须实现：

1. Unified Report Service。
2. Report Registry。
3. Report Data Adapter。
4. Report Metadata。
5. Report Version Management。
6. Code Change Analysis Report。
7. Dependency Impact Report。
8. Risk Assessment Report。
9. Test Plan Report。
10. Test Execution Report。
11. Remediation Verification Report。
12. Comprehensive Analysis Report。
13. Report Center。
14. Report Search。
15. Report Filtering。
16. Report Preview。
17. Report Download。
18. Report History。
19. JSON Export。
20. Markdown Export。
21. HTML Export。
22. Unified Statistics Service。
23. Project Dashboard。
24. Global Dashboard。
25. Risk Visualization。
26. Dependency Graph Visualization。
27. Evidence Graph Visualization。
28. Agent Workflow Visualization。
29. Test Result Visualization。
30. Remediation Comparison。
31. Task Statistics。
32. Unified Frontend Layout。
33. Unified Navigation。
34. Cross-page Navigation。
35. Global Project Context。
36. Commit Context Management。
37. Loading State。
38. Empty State。
39. Error State。
40. Responsive Layout。
41. User Experience Optimization。
42. Automated Testing。

本期不重复实现已有报告引擎。

应通过统一报告适配器和报告目录管理已有报告。

---

# 4. 技术选型与开发边界

继续使用原有技术栈：

## 后端

- Python 3.11+。
- FastAPI。
- Pydantic 2.x。
- SQLAlchemy 2.x。
- SQLite。
- asyncio。
- Jinja2 或现有安全模板渲染机制。

## 前端

- Vue 3。
- JavaScript ES6+。
- Vite。
- Pinia。
- Vue Router。
- Element Plus。
- Axios。
- ECharts。
- Vue Flow（已有则复用）。

## 测试

- pytest。
- unittest.mock。
- Ruff。
- Vitest 或现有前端测试框架。

本期禁止：

- 将 Vue 3 替换为 React。
- 将 JavaScript 项目整体重写为 TypeScript。
- 将 SQLite 替换为其他数据库。
- 引入不必要的微服务。
- 重写已有 Agent 工作流。
- 重写已有风险评估算法。
- 重写已有审批体系。
- 新增重复的测试执行引擎。
- 使用静态假数据作为正式 Dashboard 数据。
- 提前开发 Phase 15 和 Phase 16 完整功能。

---

# 5. 整体系统架构

```text
                    Existing Business Services
                              |
       +----------+-----------+------------+----------+
       |          |           |            |          |
       v          v           v            v          v
      Git        AST      Dependency      Risk       Test
       |          |           |            |          |
       +----------+-----------+------------+----------+
                              |
                              v
                    Report Data Adapters
                              |
                              v
                    Unified Report Service
                              |
                  +-----------+-----------+
                  |                       |
                  v                       v
            Report Registry        Statistics Service
                  |                       |
                  v                       v
            Report Builder          Aggregation Layer
                  |                       |
          +-------+-------+               |
          |       |       |               |
          v       v       v               v
        JSON     MD      HTML          Dashboard API
          |       |       |               |
          +-------+-------+---------------+
                          |
                          v
                     Vue 3 UI
                          |
       +------------------+--------------------+
       |                  |                    |
       v                  v                    v
  Report Center       Dashboard         Visualization
```

所有数据必须来自真实业务记录。

报告中心只负责组织、展示、生成和导出报告，不得修改原始分析结果。

---

# 6. 工程目录规划

建议新增或整合：

```text
backend/app/reports/
├── __init__.py
├── types.py
├── schemas.py
├── exceptions.py
├── registry.py
├── service.py
├── repository.py
├── versioning.py
├── fingerprint.py
├── storage.py
├── permissions.py
│
├── adapters/
│   ├── base.py
│   ├── git_adapter.py
│   ├── ast_adapter.py
│   ├── dependency_adapter.py
│   ├── risk_adapter.py
│   ├── test_adapter.py
│   ├── approval_adapter.py
│   ├── remediation_adapter.py
│   └── task_adapter.py
│
├── builders/
│   ├── base.py
│   ├── change_report.py
│   ├── dependency_report.py
│   ├── risk_report.py
│   ├── test_plan_report.py
│   ├── test_result_report.py
│   ├── remediation_report.py
│   └── comprehensive_report.py
│
├── renderers/
│   ├── json_renderer.py
│   ├── markdown_renderer.py
│   └── html_renderer.py
│
└── templates/
    ├── base.html
    ├── change_report.html
    ├── risk_report.html
    ├── test_result_report.html
    ├── remediation_report.html
    └── comprehensive_report.html
```

统计模块：

```text
backend/app/statistics/
├── __init__.py
├── schemas.py
├── service.py
├── dashboard.py
├── project_statistics.py
├── risk_statistics.py
├── test_statistics.py
├── agent_statistics.py
├── task_statistics.py
└── remediation_statistics.py
```

如果 Phase 10 和 Phase 12 已经存在对应报告生成模块，应优先复用。

不得为了统一目录而进行没有业务价值的大规模重构。

---

# 7. Unified Report Service

建立统一报告服务。

建议接口：

```python
class UnifiedReportService:

    async def generate_report(
        self,
        report_type,
        source_id,
        context,
    ):
        raise NotImplementedError

    async def get_report(
        self,
        report_id,
    ):
        raise NotImplementedError

    async def list_reports(
        self,
        filters,
    ):
        raise NotImplementedError

    async def export_report(
        self,
        report_id,
        report_format,
    ):
        raise NotImplementedError

    async def get_report_versions(
        self,
        report_id,
    ):
        raise NotImplementedError
```

职责：

1. 验证报告类型。
2. 验证项目权限。
3. 加载业务结果。
4. 验证业务记录完整性。
5. 构建统一报告数据。
6. 调用对应 Report Builder。
7. 生成报告文件。
8. 记录报告版本。
9. 保存报告元数据。
10. 管理报告下载。
11. 提供统一查询。
12. 与 Phase 13 任务系统集成。

报告服务不得直接调用 DeepSeek 重新生成已经完成的风险结论。

应优先复用已有分析结果。

---

# 8. ReportType

建立统一报告类型。

```python
class ReportType(str, Enum):

    CHANGE_ANALYSIS = "CHANGE_ANALYSIS"

    DEPENDENCY_IMPACT = "DEPENDENCY_IMPACT"

    RISK_ASSESSMENT = "RISK_ASSESSMENT"

    TEST_PLAN = "TEST_PLAN"

    TEST_EXECUTION = "TEST_EXECUTION"

    REMEDIATION_VERIFICATION = (
        "REMEDIATION_VERIFICATION"
    )

    COMPREHENSIVE_ANALYSIS = (
        "COMPREHENSIVE_ANALYSIS"
    )
```

报告类型必须通过 ReportRegistry 管理。

每种类型声明：

- report_type。
- display_name。
- description。
- required_resources。
- supported_formats。
- builder。
- schema_version。

禁止用户传入任意 Python 类名动态执行报告生成器。

---

# 9. Unified Report Schema

建立统一报告元数据。

```python
class ReportMetadata(BaseModel):

    report_id: str

    report_type: ReportType

    title: str

    project_id: int

    comparison_id: int | None = None

    base_commit: str | None = None

    target_commit: str | None = None

    source_resource_type: str

    source_resource_id: str

    report_version: int

    schema_version: str

    report_status: str

    completeness_status: str

    generated_at: datetime

    limitations: list[str]
```

每种报告可以拥有独立业务 Schema。

所有报告共用统一元数据。

必须区分：

## 报告生成状态

- PENDING。
- GENERATING。
- COMPLETED。
- FAILED。
- BLOCKED。

## 报告内容完整性

- COMPLETE。
- PARTIAL。
- UNAVAILABLE。

报告文件成功生成不代表报告中的测试全部通过。

报告生成状态不得覆盖业务结果。

---

# 10. Report Data Adapter

建立统一报告数据适配层。

不同业务模块的数据结构可能不同。

适配器负责将现有业务结果转换为报告所需的数据。

例如：

```python
class BaseReportAdapter:

    async def load_data(
        self,
        source_id,
        context,
    ):
        raise NotImplementedError

    def validate_data(
        self,
        data,
    ):
        raise NotImplementedError
```

必须实现或复用：

- GitReportAdapter。
- ASTReportAdapter。
- DependencyReportAdapter。
- RiskReportAdapter。
- TestReportAdapter。
- ApprovalReportAdapter。
- RemediationReportAdapter。
- TaskReportAdapter。

要求：

- 保留原始业务 ID。
- 保留 Commit SHA。
- 保留 Evidence ID。
- 保留数据版本。
- 不重新计算已有风险评分。
- 不伪造缺失数据。
- 不改变原始测试结果。
- 不跨项目混合数据。
- 对不同版本快照进行明确标记。

---

# 11. 代码变更分析报告

建立或整合 Change Analysis Report。

报告内容：

## 11.1 项目信息

- 项目名称。
- 项目 ID。
- Comparison ID。
- Base Commit。
- Target Commit。
- 提交人。
- 提交时间。
- 分析时间。

## 11.2 Git Diff 概览

- 新增文件数。
- 修改文件数。
- 删除文件数。
- 重命名文件数。
- 新增代码行数。
- 删除代码行数。
- 二进制文件数量。
- 截断或跳过文件数量。

## 11.3 代码结构变化

- 新增函数。
- 删除函数。
- 修改函数。
- 新增类。
- 删除类。
- 修改类。
- 参数变化。
- Import 变化。
- 调用关系变化。

## 11.4 关键变更详情

- 文件路径。
- Symbol。
- 修改类型。
- 变更摘要。
- 对应代码行。
- Evidence。
- 分析限制。

## 11.5 结论

- 主要代码变化。
- 潜在影响。
- 未完成分析。
- 后续建议。

报告必须区分真实静态分析结果和 AI 推断。

---

# 12. 依赖影响分析报告

建立 Dependency Impact Report。

复用 Phase 06 数据。

报告内容：

- 依赖图节点数量。
- 依赖关系数量。
- Import 关系。
- Call 关系。
- Inheritance 关系。
- 直接影响模块。
- 间接影响模块。
- 影响传播路径。
- 循环依赖。
- 新增依赖。
- 删除依赖。
- 无法解析的依赖。
- 图分析覆盖范围。
- 图分析限制。

对于动态调用和无法静态确定的依赖，必须标记 unresolved 或 candidate。

不得将推测性依赖当作已确认关系。

删除符号的影响应读取适当的 Base 版本依赖数据。

新增符号的影响应使用 Target 版本数据。

不得把两个版本的依赖图无标记混合。

---

# 13. 风险评估报告整合

复用 Phase 10 Risk Report。

统一报告中心应能够访问：

- 风险评分。
- 风险等级。
- 风险类别。
- 证据充分程度。
- 风险规则。
- 风险解释。
- 影响文件。
- 影响模块。
- 验证建议。
- 历史风险变化。

重点检查风险引擎是否覆盖原软件说明书中的风险分类要求。

如果扩展开发过程中出现类别名称变化，建立明确映射，不得无说明地丢失原需求。

风险等级：

- CRITICAL。
- HIGH。
- MEDIUM。
- LOW。
- UNKNOWN（表示无法确定，不是普通低风险等级）。

注意：

风险评分与可信度必须分别展示。

证据质量不得被错误理解为风险本身。

检查 Phase 10 评分公式中 Evidence Quality 的方向：

- 如果证据越充分反而直接增加风险分数，应修正或明确调整为独立可信度指标。
- 不得因为证据不足而直接认定风险更低。
- 如果存在评分规则变化，必须提升评分版本并保留历史结果。

本期只进行必要的兼容性修复，不全面重写 Risk Engine。

---

# 14. 独立测试计划报告

这是原始软件说明书的重要功能。

Phase 12 智能修复已经建立测试计划和执行能力，Phase 13 已要求补充独立测试入口。

本期必须确保用户不需要先创建修复任务，就可以针对指定 Git Comparison 生成测试计划报告。

## 14.1 Test Plan Report 内容

- 项目信息。
- Comparison ID。
- Base Commit。
- Target Commit。
- 测试计划 ID。
- 测试目标。
- 测试范围。
- 测试策略。
- 关联风险。
- 受影响模块。
- 测试用例。
- 测试前置条件。
- 预期结果。
- 测试优先级。
- 测试执行要求。
- 人工授权要求。
- 分析限制。

## 14.2 测试优先级

使用：

| 优先级 | 含义 |
|---|---|
| P0 | 必须优先验证的关键功能 |
| P1 | 高风险相关测试 |
| P2 | 一般回归测试 |
| P3 | 低优先级补充测试 |

## 14.3 测试来源

必须区分：

- EXISTING：项目已存在的测试。
- GENERATED：AI 已生成的测试代码。
- SUGGESTED：仅提供测试建议。
- MANUAL：需要人工执行的测试。

禁止将生成的测试代码直接视为已执行测试。

禁止将测试建议视为测试通过。

---

# 15. 独立测试结果报告

建立或整合 Test Execution Report。

必须支持不依赖智能修复任务的测试执行报告。

## 15.1 基本信息

- Test Plan ID。
- Test Execution ID。
- Project ID。
- Commit SHA。
- 执行环境。
- Sandbox Runtime。
- 执行开始时间。
- 执行结束时间。
- 实际耗时。
- 授权记录。

## 15.2 测试统计

- 计划测试数量。
- 已收集测试数量。
- 实际执行测试数量。
- 通过数量。
- 失败数量。
- 错误数量。
- 跳过数量。
- 未执行数量。

如果无法获取某项数量，应保存 null，并明确显示未知。

不能为了图表完整性将未知值填为 0。

## 15.3 测试结果详情

每项测试记录：

- test_case_id。
- test_name。
- test_file。
- test_type。
- priority。
- execution_status。
- expected_result。
- actual_result。
- duration_ms。
- failure_message。
- related_risk_ids。
- evidence_refs。

## 15.4 测试状态

- PENDING。
- RUNNING。
- PASSED。
- FAILED。
- ERROR。
- SKIPPED。
- NOT_RUN。
- BLOCKED。
- CANCELLED。
- TIMEOUT。

## 15.5 测试通过率

采用明确口径：

```text
Pass Rate =
Passed / (Passed + Failed + Error) × 100%
```

如果分母为 0，则通过率为 null。

跳过、未执行和阻塞测试单独展示。

另外提供：

```text
Execution Coverage =
已实际执行的计划测试数 / 计划测试总数
```

只有能够建立计划用例与实际执行用例映射时才计算该指标。

不得将 Execution Coverage 称为源代码覆盖率。

源代码覆盖率必须来自真实 pytest-cov 或其他覆盖率工具。

没有真实覆盖率数据时，不展示虚构覆盖率。

## 15.6 失败分析

展示：

- 失败用例。
- 错误类型。
- 实际错误信息。
- 失败位置。
- 关联风险。
- AI 辅助分析。
- 后续验证建议。

AI 对失败原因的解释属于推断，不能替代原始测试日志。

---

# 16. 修复验证报告整合

复用 Phase 12 Remediation Verification Report。

统一展示：

- 原始风险。
- 修复计划。
- Patch ID。
- Patch Hash。
- 修改文件。
- 修复策略。
- 人工审批。
- 隔离环境。
- 测试结果。
- AST 验证。
- 依赖回归分析。
- 风险复评。
- 修复前后风险变化。
- 原风险解决情况。
- 新增风险。
- 最终人工复核。

风险状态必须保留：

- VERIFIED_RESOLVED。
- PARTIALLY_RESOLVED。
- PERSISTING。
- REGRESSED。
- NOT_OBSERVED。
- NEW_FINDING。
- UNKNOWN。

不得把整体评分下降直接解释为所有风险均已解决。

报告必须标明修复补丁尚未合并到原始仓库的情况。

---

# 17. Comprehensive Analysis Report

建立综合分析报告。

这是 AgentGuard 最适合用于完整项目展示的报告类型。

综合报告从现有业务结果中构建，不重复运行所有分析。

建议章节：

## 第一章：执行摘要

- 项目概况。
- 分析任务。
- Commit 信息。
- 总体风险等级。
- 总体风险评分。
- 主要风险。
- 分析完整性。

## 第二章：代码变更概览

- 文件变化。
- 行数变化。
- 函数变化。
- 类变化。
- 关键代码修改。

## 第三章：代码结构分析

- AST 分析。
- 函数签名变化。
- Import 变化。
- 调用关系。

## 第四章：依赖影响范围

- 直接影响。
- 间接影响。
- 依赖传播路径。
- 循环依赖。

## 第五章：多 Agent 分析

- Agent 执行情况。
- Agent 主要发现。
- 使用工具。
- 证据收集。
- 分析限制。

## 第六章：RAG 知识检索

- 相关文档。
- 相关代码。
- 来源文件。
- 文档 Chunk。
- 检索范围和限制。

## 第七章：风险评估

- 风险评分。
- 风险等级。
- 风险分类。
- 风险规则。
- 风险详细发现。
- Evidence。

## 第八章：测试计划

- 测试策略。
- 测试用例。
- 测试优先级。
- 预期结果。

## 第九章：测试执行结果

- 执行环境。
- 执行数量。
- 通过和失败情况。
- 未执行测试。
- 错误分析。

## 第十章：人工审批

- 审批策略。
- 审批状态。
- 人工风险判断。
- 审批历史。

## 第十一章：修复及风险复评

- 修复方案。
- 补丁记录。
- 验证结果。
- 修复前后风险比较。

如果未开展修复，明确显示未执行，不生成虚假修复内容。

## 第十二章：最终结论

- 当前风险状态。
- 已验证事项。
- 未验证事项。
- 需要人工处理的事项。
- 后续建议。

## 第十三章：证据与附录

- Evidence Registry。
- 数据来源。
- 分析任务 ID。
- 模型名称。
- Prompt 版本。
- 评分版本。
- 规则版本。
- 报告生成时间。
- 分析限制。

综合报告不能因为生成成功就声称全部业务步骤已经完成。

---

# 18. Report Version Management

建立统一报告版本管理。

每份报告保存：

- report_id。
- report_group_id。
- report_version。
- source_snapshot。
- schema_version。
- renderer_version。
- template_version。
- content_hash。
- generated_at。
- generated_by。

要求：

1. 原始报告不得被重新生成操作覆盖。
2. 新报告形成新版本。
3. 不同版本之间可以查询。
4. 已审批报告必须保留原始版本。
5. 同一报告的 JSON、Markdown、HTML 应来自同一个数据快照。
6. 不能因为格式不同而产生不同风险结论。
7. 报告导出失败不能修改原业务结果。
8. 报告内容 Hash 必须可以重新验证。

若同一请求重复生成报告，应使用 Phase 13 幂等机制。

不能仅依据 Commit SHA 就认定两个报告内容相同。

---

# 19. Report Storage

报告文件统一保存至受控目录。

建议：

```text
data/reports/
├── {project_id}/
│   ├── change-analysis/
│   ├── dependency-impact/
│   ├── risk-assessment/
│   ├── test-plans/
│   ├── test-results/
│   ├── remediation/
│   └── comprehensive/
```

具体路径根据现有工程配置调整。

要求：

- 文件路径由后端生成。
- 不接受前端提供的任意保存路径。
- 文件名使用安全字符。
- 支持 Unicode 项目名称展示。
- 实际存储使用稳定资源 ID。
- 使用原子写入或临时文件提交。
- 保存文件 Hash。
- 保存文件大小。
- 防止路径穿越。
- 防止符号链接和 Windows Junction 绕过。
- 支持报告缺失检查。
- 不允许下载任意本地文件。
- 报告生成失败后清理不完整产物。
- 不删除仍被审批或审计引用的报告。

不要将完整报告文件重复保存到多个数据库表。

---

# 20. 报告导出

本期必须支持：

## JSON

- 结构化数据。
- UTF-8。
- Schema Version。
- Evidence。
- 数据来源。
- 可用于后续程序处理。

## Markdown

- 标题。
- 表格。
- 风险列表。
- 测试结果。
- 代码片段。
- 证据引用。
- 分析限制。

## HTML

- 可离线查看。
- 清晰的章节结构。
- 风险等级标识。
- 测试结果表格。
- 必要的静态可视化。
- 统一样式。
- 可打印布局。

HTML 报告必须使用安全模板渲染。

模型输出、代码注释、Git Commit Message 和测试日志必须经过转义。

不得直接执行报告中的脚本。

不得使用未经验证的 Markdown HTML 渲染。

报告不得自动加载第三方脚本、远程图片或追踪资源。

本期不强制新增 PDF 生成依赖。

可以提供适合浏览器打印的 HTML 样式，用户自行打印为 PDF。

---

# 21. Unified Statistics Service

建立统一统计服务。

建议接口：

```python
class StatisticsService:

    async def get_global_statistics(
        self,
        filters,
    ):
        raise NotImplementedError

    async def get_project_statistics(
        self,
        project_id,
        filters,
    ):
        raise NotImplementedError

    async def get_risk_statistics(
        self,
        filters,
    ):
        raise NotImplementedError

    async def get_test_statistics(
        self,
        filters,
    ):
        raise NotImplementedError

    async def get_agent_statistics(
        self,
        filters,
    ):
        raise NotImplementedError

    async def get_task_statistics(
        self,
        filters,
    ):
        raise NotImplementedError
```

统计接口必须支持：

- project_id。
- comparison_id（适用时）。
- commit_sha（适用时）。
- start_date。
- end_date。
- timezone。
- aggregation_interval。
- status。

所有统计需要进行项目权限过滤。

禁止跨项目聚合用户无权访问的数据。

优先复用 Phase 03、10、11、12、13 已有统计接口。

---

# 22. 统计口径统一

建立统计指标定义文档。

## 22.1 项目统计

- 已注册项目。
- 可用项目。
- 无法访问项目。
- 已分析项目。
- 最近分析时间。

## 22.2 代码分析统计

- Git Comparison 数量。
- AST Analysis 数量。
- Dependency Analysis 数量。
- 修改文件数量。
- 修改符号数量。

同一 Comparison 的多次重复分析不能无说明地重复计入唯一变更数量。

## 22.3 风险统计

- CRITICAL 数量。
- HIGH 数量。
- MEDIUM 数量。
- LOW 数量。
- UNKNOWN 数量。
- 风险类别分布。
- 当前项目风险趋势。

必须明确展示：

- 最近一次分析快照。
- 历史分析累计数量。

两种统计口径不得混淆。

## 22.4 Agent 统计

- Agent 执行次数。
- Agent 成功次数。
- Agent 失败次数。
- 平均执行耗时。
- 实际模型调用次数。
- 实际 Token 用量。

不能将 Agent 数量视为模型调用次数。

## 22.5 测试统计

- 测试计划数。
- 测试执行数。
- 通过用例数。
- 失败用例数。
- 错误用例数。
- 未执行用例数。
- 测试通过率。

## 22.6 审批统计

- 待审批任务。
- 已批准任务。
- 已拒绝任务。
- 已过期任务。
- 平均审批耗时。

等待审批不属于审批失败。

## 22.7 修复统计

- 修复任务数量。
- 已验证修复数量。
- 部分验证数量。
- 修复失败数量。
- 阻塞数量。
- 已验证解决 Finding 数量。
- 新增风险数量。

风险改善统计只聚合评分版本和分析范围可比较的数据。

## 22.8 任务统计

复用 Phase 13。

- 运行中。
- 排队中。
- 等待审批。
- 已完成。
- 部分完成。
- 失败。
- 取消。
- 超时。

业务结果与调度状态分开统计。

---

# 23. Global Dashboard

整合现有 Dashboard 页面。

建议布局：

```text
+---------------------------------------------------+
| AgentGuard Header                 Task Indicator |
+---------+-----------------------------------------+
|         | Project Filter / Time Filter            |
|         +-----------------------------------------+
| Sidebar | Projects | Analyses | High Risks       |
|         +-----------------------------------------+
|         | Risk Trend        | Risk Distribution   |
|         +-----------------------------------------+
|         | Test Results      | Agent Statistics    |
|         +-----------------------------------------+
|         | Recent Tasks      | Pending Approvals   |
|         +-----------------------------------------+
|         | Recent Reports                          |
+---------+-----------------------------------------+
```

Dashboard 必须展示真实数据。

## 23.1 核心指标卡片

- 项目总数。
- 已完成分析任务。
- 当前 HIGH / CRITICAL 风险。
- 测试通过率。
- 待人工审批。
- 当前运行任务。

## 23.2 图表区域

使用 ECharts。

- 风险等级分布。
- 风险类别分布。
- 风险变化趋势。
- 测试结果分布。
- Agent 执行次数。
- Agent 执行耗时。
- 任务状态分布。
- 修复验证结果分布。

## 23.3 最近业务活动

- 最近 Git Comparison。
- 最近风险报告。
- 最近测试结果。
- 最近审批任务。
- 最近修复任务。
- 最近执行任务。

所有卡片和图表应支持跳转对应业务页面。

没有业务数据时展示真实空状态。

---

# 24. Project Dashboard

建立项目级 Dashboard。

用户进入某个项目后，可以查看：

- 项目名称。
- 仓库状态。
- 当前分支。
- 当前 HEAD。
- 最近分析 Commit。
- Commit 历史。
- Git Diff 统计。
- 代码结构统计。
- 依赖影响。
- 当前风险。
- 知识库状态。
- 测试计划。
- 测试结果。
- 审批状态。
- 修复任务。
- 分析报告。
- 历史趋势。

注意：

当前工作区 HEAD 与历史分析 Target Commit 必须分开展示。

不得将最新 Git HEAD 自动替换为用户正在查看的历史分析版本。

---

# 25. Risk Visualization

使用 ECharts 建立风险可视化组件。

必须实现或复用：

## 25.1 Risk Severity Chart

展示：

- CRITICAL。
- HIGH。
- MEDIUM。
- LOW。
- UNKNOWN。

## 25.2 Risk Category Chart

展示风险类别分布。

## 25.3 Risk Trend Chart

展示同一项目历史风险评分。

要求：

- 时间或 Commit 顺序明确。
- 缺失值显示断点。
- 不同评分版本不能无标记连接。
- 不同分析范围不能直接当作可比较趋势。
- 支持点击进入报告详情。

## 25.4 Risk Score Card

展示：

- 风险评分。
- 风险等级。
- 可信度。
- 证据完整性。
- 评分版本。
- 规则版本。

风险分数未知时显示 N/A。

不显示虚构的 0 分。

## 25.5 File Risk Ranking

展示具有风险发现的文件。

统计依据：

- 风险数量。
- 最高风险等级。
- 关联规则。
- 影响范围。

不得将文件风险排行解释为已证实漏洞数量排行。

---

# 26. Dependency Graph Visualization

整合 Phase 06 依赖图可视化。

优先使用已有 ECharts Graph 或 Vue Flow。

支持：

- 模块节点。
- 类节点。
- 函数节点。
- Import 边。
- Call 边。
- Inheritance 边。

交互功能：

1. 节点搜索。
2. 节点点击。
3. 节点详情。
4. 关系类型过滤。
5. 直接影响范围。
6. 间接影响范围。
7. 依赖路径高亮。
8. 循环依赖高亮。
9. Base / Target 版本切换。
10. 缩放。
11. 拖拽。
12. 恢复初始视图。

图例必须明确边的方向。

如果 A 依赖 B，则必须一致地表达依赖方向，避免将依赖方和被依赖方混淆。

大规模图要求：

- 节点数量限制。
- 边数量限制。
- 按需加载子图。
- 默认展示关键变更相关节点。
- 不一次性将整个大型图加载到浏览器。

如果图被截断，必须展示真实限制。

---

# 27. Evidence Graph Visualization

整合 Phase 10 Evidence Graph。

建议关系：

```text
Risk Finding
    ├── Evidence
    ├── Changed File
    ├── Changed Symbol
    ├── Dependency Path
    ├── Source Agent
    ├── Risk Rule
    └── Test Result
```

用户点击风险发现后，可以：

- 查看关联证据。
- 查看证据来源。
- 跳转 Git Diff。
- 跳转 AST Symbol。
- 查看依赖路径。
- 查看相关知识库片段。
- 查看风险规则。
- 查看关联测试。
- 查看分析 Agent。

证据跳转必须绑定正确项目和历史版本。

无效证据应明确提示，而不是跳转当前 HEAD 冒充原始证据。

---

# 28. Agent Workflow Visualization

复用 Phase 09 Agent 工作流。

展示：

- Planner / Supervisor。
- 已注册专业 Agent。
- Agent 执行状态。
- Agent 开始时间。
- Agent 完成时间。
- Agent 耗时。
- 工具调用。
- Token Usage。
- 失败原因。
- Checkpoint。
- 人工暂停。
- 恢复事件。

不要求固定显示某个 Agent 数量。

应从实际 AgentRegistry 和 Graph Runtime 读取真实节点。

如果 Phase 09 实现了额外专业 Agent，应自动适配。

支持：

- 工作流拓扑。
- 当前运行路径。
- 节点状态。
- Agent 详情。
- 任务时间线。
- 历史运行记录。

不得展示模型隐藏推理过程。

只展示可公开的执行步骤、工具调用摘要和结构化分析结果。

---

# 29. Test Visualization

建立测试结果可视化。

组件：

- TestSummaryCard。
- TestPassRateChart。
- TestPriorityChart。
- TestResultDistribution。
- TestCaseTable。
- TestExecutionTimeline。
- TestFailurePanel。
- TestCoveragePanel。

要求：

- 通过和失败分开显示。
- ERROR 不等同 FAILED。
- SKIPPED 不等同 PASSED。
- NOT_RUN 不等同 FAILED。
- BLOCKED 必须显示具体原因。
- 真实测试覆盖率与测试通过率分开。
- 未执行测试不得显示为通过。
- 支持查看原始测试日志。
- 支持查看关联风险。

如果 Sandbox 不可用，展示阻塞提示和可用的测试计划，不尝试宿主机降级执行。

---

# 30. Remediation Visualization

整合 Phase 12 修复模块。

展示：

- 原始风险。
- 修复策略。
- 补丁版本。
- 审批状态。
- 测试状态。
- 修复前评分。
- 修复后评分。
- 风险变化。
- 已解决问题。
- 持续问题。
- 新增问题。
- 最终验证状态。

使用 ECharts：

- Before / After 柱状图。
- 风险类别对比图。
- 测试结果对比图。
- 修复状态分布图。

只有分析基线、评分规则和范围具有可比性时才展示风险改善率。

不具备可比性时，分别展示原始数据并说明限制。

---

# 31. Report Center

建立统一报告中心。

建议路由：

- /reports。
- /reports/:reportId。
- /reports/:reportId/versions。

报告列表展示：

- 报告名称。
- 报告类型。
- 所属项目。
- Commit SHA。
- 报告版本。
- 生成状态。
- 内容完整性。
- 生成时间。
- 文件格式。
- 操作。

支持：

1. 项目筛选。
2. 报告类型筛选。
3. 状态筛选。
4. 时间范围。
5. Commit 查询。
6. 报告名称搜索。
7. 分页。
8. 排序。
9. 预览。
10. 下载。
11. 版本查询。
12. 跳转原业务资源。

生成报告使用 Phase 13 异步任务体系。

报告生成期间展示任务状态和实际进度。

---

# 32. Report Viewer

建立统一报告预览器。

建议布局：

```text
+-----------------------------------------------+
| Report Title | Version | Export | Task Link   |
+--------------+--------------------------------+
|              |                                |
| Chapter      | Report Content                 |
| Navigation   |                                |
|              | Tables                         |
| Summary      | Charts                         |
| Changes      | Risk Findings                  |
| Risk         | Test Results                   |
| Tests        | Evidence References            |
| Evidence     | Limitations                    |
|              |                                |
+--------------+--------------------------------+
```

必须支持：

- 章节导航。
- 报告摘要。
- 报告版本切换。
- 风险详情展开。
- 测试详情展开。
- 代码片段折叠。
- Evidence 跳转。
- Markdown 下载。
- JSON 下载。
- HTML 下载。
- 打印。

HTML 预览应采用安全的渲染方式。

不得直接将任意报告内容注入主应用 DOM。

---

# 33. 全局前端架构整合

建议新增或整合：

```text
frontend/src/
├── api/
│   ├── reports.js
│   ├── statistics.js
│   └── dashboard.js
│
├── stores/
│   ├── reports.js
│   ├── dashboard.js
│   └── projectContext.js
│
├── composables/
│   ├── useChart.js
│   ├── usePagination.js
│   ├── useProjectContext.js
│   └── useReportExport.js
│
├── views/
│   ├── dashboard/
│   │   ├── Dashboard.vue
│   │   └── ProjectDashboard.vue
│   │
│   └── reports/
│       ├── ReportCenter.vue
│       ├── ReportViewer.vue
│       └── ReportVersions.vue
│
└── components/
    ├── common/
    │   ├── PageHeader.vue
    │   ├── EmptyState.vue
    │   ├── ErrorState.vue
    │   ├── LoadingState.vue
    │   ├── ProjectSelector.vue
    │   ├── CommitSelector.vue
    │   ├── StatusTag.vue
    │   └── EvidenceLink.vue
    │
    ├── charts/
    │   ├── MetricCard.vue
    │   ├── BaseChart.vue
    │   ├── TrendChart.vue
    │   ├── DistributionChart.vue
    │   ├── DependencyGraph.vue
    │   └── ComparisonChart.vue
    │
    └── reports/
        ├── ReportHeader.vue
        ├── ReportNavigation.vue
        ├── ReportSection.vue
        ├── ReportMetadata.vue
        └── ReportExportDialog.vue
```

优先检查和复用已有组件。

不要重复创建同类图表和状态组件。

---

# 34. 全局导航优化

在不破坏已有路由的前提下，统一菜单结构。

建议：

## 工作台

- Dashboard。
- 项目管理。

## 代码分析

- Commit 历史。
- 代码变更。
- 代码结构。
- 依赖影响。

## AI 分析

- 项目知识库。
- Agent 工作流。
- LLM 调试工具。

## 风险治理

- 风险评估。
- 人工审批。
- 智能修复。

## 测试验证

- 测试计划。
- 测试执行。
- 测试结果。

## 报告与任务

- 报告中心。
- 任务中心。
- 历史记录。

## 系统管理

- 模型状态。
- 审批策略。
- 审计日志。
- 系统状态。

菜单权限根据后端能力和当前用户权限决定。

不允许仅通过隐藏菜单完成真正的权限控制。

LLM Playground 属于开发和诊断工具，不应占据普通业务用户的主要操作入口。

---

# 35. Global Project Context

建立全局项目上下文。

使用 Pinia 管理：

- selected_project_id。
- selected_project_name。
- selected_comparison_id。
- selected_base_commit。
- selected_target_commit。

要求：

- 支持项目切换。
- 支持 Commit 切换。
- 支持页面上下文继承。
- 支持通过 URL 恢复历史分析页面。
- 支持页面刷新。
- 防止切换项目后残留旧项目数据。
- 防止异步请求返回后覆盖新项目页面。

历史报告的资源上下文优先于全局当前项目选择。

用户打开历史报告时，不能因为全局项目发生变化而修改原报告关联信息。

---

# 36. 完整用户操作流程

本期必须整合一条清晰的主业务路线。

## 主流程

```text
注册项目
   ↓
选择 Git Commit
   ↓
创建 Comparison
   ↓
查看 Git Diff
   ↓
执行 AST 分析
   ↓
执行依赖影响分析
   ↓
启动多 Agent 工作流
   ↓
查看风险评估
   ↓
生成测试计划
   ↓
申请测试执行授权
   ↓
执行隔离测试
   ↓
查看测试结果
   ↓
生成综合分析报告
```

## 可选治理流程

```text
风险发现
   ↓
人工复核
   ↓
生成修复计划
   ↓
生成并验证补丁
   ↓
人工审批
   ↓
隔离环境应用补丁
   ↓
执行测试
   ↓
重新风险评估
   ↓
修复验证报告
```

要求：

- 每个业务页面提供合理的下一步入口。
- 不允许用户必须手工复制业务 ID 才能进入下一阶段。
- 页面之间使用真实资源关联。
- 已存在可复用结果时，允许用户直接查看。
- 不重复启动已经完成的任务。
- 用户明确要求重新分析时才创建新的分析版本。
- 高权限操作始终经过后端审批。
- 前置能力不可用时明确显示阻塞原因。

---

# 37. 全局 UI 风格规范

保持 AgentGuard 专业开发工具风格。

建议：

- 深色侧边栏。
- 浅色主内容区。
- 蓝色主操作色。
- 中性灰色边框。
- 清晰的状态颜色。
- 统一卡片圆角。
- 统一页面间距。
- 统一表格样式。
- 统一字体大小。
- 统一图表主题。

## 风险颜色

- CRITICAL：深红。
- HIGH：红色。
- MEDIUM：橙色。
- LOW：低强调绿色或蓝色。
- UNKNOWN：灰色。

## 执行状态颜色

- RUNNING：蓝色。
- COMPLETED：绿色。
- FAILED：红色。
- WAITING_APPROVAL：橙色。
- BLOCKED：灰色或橙色。
- CANCELLED：灰色。

状态不能只依赖颜色表达。

必须同时展示文字或图标。

## 界面要求

- 避免大量无意义渐变。
- 避免过度动画。
- 避免每个页面使用不同布局。
- 避免过大的统计卡片。
- 避免按钮和文字对齐问题。
- 避免页面内容溢出。
- 避免图表标签重叠。
- 避免小屏幕下无法操作。

支持中文 UI。

代码、Commit SHA、文件路径、技术名称保持原始内容。

---

# 38. Loading、Empty 与 Error State

所有主要业务页面必须具有统一状态处理。

## Loading State

- 页面首次加载。
- 表格加载。
- 图表加载。
- 异步任务执行。
- 报告生成。

不能将请求等待时间显示为已完成进度。

## Empty State

例如：

- 尚未注册项目。
- 尚未创建 Comparison。
- 尚未执行 AST 分析。
- 知识库为空。
- 尚未生成风险报告。
- 尚未执行测试。
- 尚无审批任务。
- 尚无修复记录。

空状态应提供与当前业务相关的下一步入口。

## Error State

支持：

- 后端不可用。
- 数据库不可用。
- 模型未配置。
- 模型请求失败。
- 知识库不可用。
- Sandbox 不可用。
- 权限不足。
- 报告文件缺失。
- 分析资源不存在。

错误提示应可理解。

不直接向普通用户暴露 Python 堆栈。

---

# 39. ECharts 组件规范

建立 BaseChart 或统一图表管理机制。

要求：

- 统一图表初始化。
- 统一主题。
- 统一颜色。
- 统一 Tooltip。
- 统一 Legend。
- 统一空数据处理。
- 容器大小变化时 resize。
- 组件卸载时 dispose。
- 防止重复初始化。
- 防止内存泄漏。
- 页面切换时正确清理。
- 大数据量限制。
- 支持点击事件。

所有图表数据必须来自 API 或真实业务计算。

不得在正式组件中写入固定演示数据。

测试和开发演示 Fixture 必须与真实业务数据明确隔离。

---

# 40. 数据库设计

优先复用 Phase 10 和 Phase 12 已有报告表。

如果现有业务报告表无法统一查询，建立统一报告目录。

建议：

## report_catalog

字段：

- id。
- report_id。
- report_group_id。
- report_type。
- project_id。
- comparison_id。
- base_commit。
- target_commit。
- source_resource_type。
- source_resource_id。
- report_version。
- schema_version。
- content_hash。
- report_status。
- completeness_status。
- generated_by。
- generated_at。
- created_at。

## report_artifacts

字段：

- id。
- report_id。
- artifact_format。
- artifact_path。
- artifact_hash。
- artifact_size。
- renderer_version。
- template_version。
- created_at。

要求：

- 一个业务报告可以关联多个导出格式。
- 不重复保存同一份原始业务数据。
- 建立唯一约束。
- 建立项目和类型索引。
- 建立版本索引。
- 建立资源关联。
- 保留旧报告。
- 已审批报告不可被覆盖。
- 所有数据库变更通过 Alembic。

历史报告迁移必须采用非破坏性方式。

不能为了统一表结构删除 Phase 10 或 Phase 12 报告。

---

# 41. FastAPI API 设计

复用 /api/v1 前缀。

## 41.1 报告接口

| 方法 | 路径 | 功能 |
|---|---|---|
| GET | /reports | 统一报告列表 |
| POST | /reports/generate | 创建报告生成任务 |
| GET | /reports/{report_id} | 报告详情 |
| GET | /reports/{report_id}/versions | 版本列表 |
| GET | /reports/{report_id}/content | 报告结构化内容 |
| GET | /reports/{report_id}/artifacts | 导出产物列表 |
| GET | /reports/{report_id}/download | 下载指定格式 |
| POST | /reports/{report_id}/export | 创建导出任务 |
| GET | /reports/types | 支持的报告类型 |

保留已有风险报告与修复报告 API 兼容性。

## 41.2 Dashboard 接口

| 方法 | 路径 | 功能 |
|---|---|---|
| GET | /dashboard/overview | 全局概览 |
| GET | /dashboard/activities | 最近业务活动 |
| GET | /projects/{id}/dashboard | 项目概览 |
| GET | /statistics/risks | 风险统计 |
| GET | /statistics/tests | 测试统计 |
| GET | /statistics/agents | Agent 统计 |
| GET | /statistics/approvals | 审批统计 |
| GET | /statistics/remediations | 修复统计 |
| GET | /statistics/tasks | 任务统计 |

已有统计接口优先复用。

不要创建多套含义相同的 API。

所有接口必须：

- Pydantic 校验。
- 身份校验。
- 项目权限校验。
- 资源归属校验。
- 分页。
- 时间范围限制。
- 统一异常处理。

---

# 42. Phase 13 任务系统集成

报告生成、批量导出和耗时统计优先接入 Phase 13。

使用：

- REPORT_GENERATION。
- 已有 TaskHandler。
- TaskContext。
- ProgressTracker。
- EventBus。
- SSE。
- TaskResult Reference。

要求：

- 报告生成不阻塞 FastAPI 主事件循环。
- 重复提交具有幂等保护。
- 用户可以查看生成进度。
- 用户可以取消支持取消的生成操作。
- 服务重启后可以识别未完成的报告。
- 文件生成失败不得标记报告成功。
- 报告产物持久化后才能标记完成。

前端报告中心必须复用统一 Task Store 和 SSE 客户端。

---

# 43. 环境变量

全部运行配置继续使用 Windows 系统环境变量。

禁止创建 .env 和 .env.example。

建议：

| 环境变量 | 建议默认值 |
|---|---|
| AGENTGUARD_REPORT_OUTPUT_DIR | data/reports |
| AGENTGUARD_REPORT_MAX_SIZE_MB | 20 |
| AGENTGUARD_REPORT_MAX_CONCURRENT | 2 |
| AGENTGUARD_REPORT_TIMEOUT_SECONDS | 120 |
| AGENTGUARD_REPORT_MAX_FINDINGS | 500 |
| AGENTGUARD_REPORT_MAX_EVIDENCE | 1000 |
| AGENTGUARD_DASHBOARD_DEFAULT_DAYS | 30 |
| AGENTGUARD_STATISTICS_MAX_DAYS | 365 |
| AGENTGUARD_GRAPH_MAX_VISIBLE_NODES | 300 |
| AGENTGUARD_GRAPH_MAX_VISIBLE_EDGES | 1000 |

具体配置应与前十三期现有 Settings 兼容。

避免同一功能出现多个互相冲突的环境变量。

不得擅自修改用户系统环境变量。

---

# 44. 安全要求

## 报告安全

- 防止路径穿越。
- 防止任意文件下载。
- 防止 HTML 注入。
- 防止 Markdown 注入。
- 防止模板表达式注入。
- 防止敏感信息泄露。
- 防止报告内容被篡改后继续使用原审批。
- 防止未经授权访问历史报告。

## 数据安全

- 禁止跨项目统计。
- 禁止跨 Commit 混合证据。
- 禁止报告读取无关用户数据。
- 禁止在报告中输出 API Key。
- 禁止暴露模型隐藏推理。
- 禁止报告导出绕过原有权限。

## AI 安全

- 不允许模型自行改变风险评分。
- 不允许模型编造测试结果。
- 不允许模型替代人工审批。
- 不允许 RAG 文档覆盖系统权限。
- 不允许通过报告内容触发工具执行。

## 外部模型数据发送

检查 Phase 07、08 和后续 Agent 模块的数据发送策略。

私有项目代码、知识库文档和测试日志发送至外部模型服务之前，必须具有明确授权和数据范围限制。

不得因为生成综合报告而重新向外部模型发送完整项目。

---

# 45. 性能优化

本期进行与报告和界面直接相关的性能优化。

后端：

- 避免 N+1 查询。
- 报告列表分页。
- 统计查询建立必要索引。
- 图表只加载必要字段。
- 避免重复读取大型报告文件。
- 限制单次统计时间范围。
- 合理缓存可重复计算的统计数据。
- 缓存必须包含项目和权限范围。

前端：

- 路由懒加载。
- 图表按需初始化。
- 大型表格分页。
- 长 Diff 按需加载。
- 避免重复 API 请求。
- 请求取消和过期响应保护。
- 共享 SSE 连接。
- 图表组件正确销毁。

不得为了优化速度删除必要的权限校验、证据校验和版本校验。

具体系统级性能压测留到 Phase 15。

---

# 46. 原始软件需求完整性检查

本期必须对照 AgentGuard V1.0 软件说明书检查原有十四个功能模块。

| 模块 | 检查内容 |
|---|---|
| 项目管理 | 项目注册、修改、状态、删除登记 |
| Commit 管理 | Commit 查询与版本选择 |
| 代码差异分析 | Diff 与修改文件 |
| 代码结构分析 | AST、函数、类、调用关系 |
| 依赖影响分析 | 直接和间接影响 |
| 项目知识库 | PDF、TXT、Markdown 导入与检索 |
| 多 Agent | 任务协作及结构化输出 |
| 风险评估 | 风险等级、类别和依据 |
| 测试方案 | 独立测试计划生成 |
| 测试执行 | 授权执行与实际结果 |
| 风险报告 | 风险详情及证据 |
| 测试结果报告 | 通过、失败、错误及未执行 |
| 任务管理 | 执行、取消、进度、恢复 |
| 过程及历史 | 分析历史、业务记录 |

必须记录：

- 已实现。
- 部分实现。
- 未实现。
- BLOCKED。
- 对应代码位置。
- 对应测试依据。

对于缺失的报告、页面入口、数据展示和关联功能，本期直接补齐。

对于较大的核心业务缺陷，记录至 Phase 15 整改清单。

不得通过删除原需求使验收通过。

---

# 47. 后端自动化测试

使用 pytest 和 unittest.mock。

## 47.1 Report Service

- 报告类型注册。
- 报告生成。
- 资源加载。
- 报告查询。
- 报告分页。
- 报告版本。
- 报告完整性。
- 重复生成保护。
- 缺失资源。
- 失败恢复。

## 47.2 Report Adapters

- Git 数据适配。
- AST 数据适配。
- Dependency 数据适配。
- Risk 数据适配。
- Test 数据适配。
- Approval 数据适配。
- Remediation 数据适配。
- Task 数据适配。

## 47.3 Report Renderers

- JSON。
- Markdown。
- HTML。
- 中文字符。
- 大型报告。
- 空报告。
- 部分报告。
- Hash 一致性。
- 不同格式业务数据一致性。

## 47.4 Statistics

- 项目统计。
- 风险统计。
- 测试统计。
- Agent 统计。
- 审批统计。
- 修复统计。
- 任务统计。
- 空数据。
- null 数据。
- 时间范围。
- 统计口径。
- 不同评分版本。

## 47.5 Security

- 跨项目报告访问。
- 未授权下载。
- 路径穿越。
- Windows 路径绕过。
- HTML 注入。
- Markdown 注入。
- 模板注入。
- 敏感数据脱敏。
- 报告 Hash 篡改。
- 历史审批绑定。

## 47.6 Task Integration

- 报告任务创建。
- 报告进度。
- 报告任务完成。
- 报告生成失败。
- 任务取消。
- 重复任务。
- 报告产物关联。

执行：

```powershell
.\.venv\Scripts\python.exe -m pip check

.\.venv\Scripts\python.exe -m pytest -v

.\.venv\Scripts\python.exe -m ruff check .

.\.venv\Scripts\python.exe -m ruff format --check .
```

如果已有 pytest-cov 配置，则执行覆盖率统计。

---

# 48. 前端自动化测试

至少测试：

- Global Dashboard。
- Project Dashboard。
- 项目切换。
- Commit 切换。
- 路由参数恢复。
- Report Center。
- Report Viewer。
- 报告筛选。
- 报告下载。
- 报告版本切换。
- Risk Chart。
- Dependency Graph。
- Evidence Graph。
- Agent Workflow。
- Test Results。
- Remediation Comparison。
- Loading State。
- Empty State。
- Error State。
- 页面权限。
- 图表生命周期。
- 过期请求处理。
- SSE 实时状态。
- HTML 安全渲染。

执行：

```powershell
npm run test

npm run build
```

命令以实际 package.json 为准。

---

# 49. 真实端到端联调

使用独立 Git 测试仓库和测试数据库。

真实外部模型调用必须经过授权，不能自动发送私有业务数据。

## 测试一：Dashboard

准备真实项目和历史分析数据。

验证：

- 项目数量正确。
- 分析数量正确。
- 风险数量正确。
- 测试统计正确。
- 任务状态正确。
- 审批数量正确。

Dashboard 数据必须与数据库和业务 API 一致。

## 测试二：代码变更报告

验证：

- 真实 Git Comparison。
- Git Diff 统计。
- AST 变化。
- Base Commit。
- Target Commit。
- 证据跳转。
- JSON / Markdown / HTML。

## 测试三：依赖影响报告

验证：

- 真实 NetworkX 图。
- 直接影响。
- 间接影响。
- 依赖路径。
- 循环依赖。
- 无法解析关系。
- 可视化过滤。

## 测试四：风险报告

验证：

- Phase 10 风险评估结果。
- 真实风险等级。
- 风险评分。
- 证据来源。
- 风险规则。
- 历史报告版本。

## 测试五：独立测试报告

不创建 Remediation 任务。

直接选择 Git Comparison。

验证：

- 生成测试计划。
- P0～P3 优先级。
- 关联风险。
- 人工授权。
- 隔离环境执行。
- 实际测试结果。
- 测试通过率。
- 测试结果报告。

如果安全隔离环境不可用，执行部分标记 BLOCKED。

测试计划和未执行报告仍应能够正确展示。

## 测试六：修复验证报告

验证：

- 修复计划。
- Patch Hash。
- 审批记录。
- 真实测试结果。
- 风险复评。
- 修复前后对比。
- 最终验证状态。

## 测试七：综合分析报告

验证所有报告章节来自实际业务资源。

缺少的阶段应明确标记未执行或数据不可用。

## 测试八：历史版本

验证：

- 生成第一版报告。
- 生成第二版报告。
- 第一版内容不变。
- 历史审批仍绑定第一版。
- 不同格式来源一致。

## 测试九：完整用户操作流程

在真实浏览器中完成：

1. 注册项目。
2. 选择 Commit。
3. 创建 Comparison。
4. 查看 Diff。
5. 执行 AST。
6. 查看依赖影响。
7. 启动 Agent。
8. 查看风险。
9. 生成测试计划。
10. 查看测试结果。
11. 生成报告。
12. 查看历史任务。

如果无法进行真实浏览器测试，必须标记 NOT RUN 或 BLOCKED。

不得使用前端构建成功代替浏览器联调。

---

# 50. 验收标准

| 编号 | 验收项目 |
|---|---|
| AC-01 | 前十三期工程检查 |
| AC-02 | UnifiedReportService |
| AC-03 | ReportRegistry |
| AC-04 | ReportMetadata |
| AC-05 | ReportType |
| AC-06 | Report Data Adapter |
| AC-07 | Git Report Adapter |
| AC-08 | AST Report Adapter |
| AC-09 | Dependency Report Adapter |
| AC-10 | Risk Report Adapter |
| AC-11 | Test Report Adapter |
| AC-12 | Approval Report Adapter |
| AC-13 | Remediation Report Adapter |
| AC-14 | Code Change Analysis Report |
| AC-15 | Dependency Impact Report |
| AC-16 | Risk Assessment Report Integration |
| AC-17 | Test Plan Report |
| AC-18 | P0～P3 测试优先级 |
| AC-19 | 独立测试结果报告 |
| AC-20 | 测试来源分类 |
| AC-21 | 测试状态准确性 |
| AC-22 | 测试通过率计算 |
| AC-23 | 未执行测试区分 |
| AC-24 | Remediation Verification Report |
| AC-25 | Comprehensive Analysis Report |
| AC-26 | Report Completeness |
| AC-27 | Report Version Management |
| AC-28 | Report Hash |
| AC-29 | Report Storage |
| AC-30 | JSON Export |
| AC-31 | Markdown Export |
| AC-32 | HTML Export |
| AC-33 | 多格式内容一致性 |
| AC-34 | Report Download |
| AC-35 | Report Center |
| AC-36 | Report Viewer |
| AC-37 | Report Search |
| AC-38 | Report Filtering |
| AC-39 | Report History |
| AC-40 | Report Version UI |
| AC-41 | Unified Statistics Service |
| AC-42 | Project Statistics |
| AC-43 | Risk Statistics |
| AC-44 | Test Statistics |
| AC-45 | Agent Statistics |
| AC-46 | Approval Statistics |
| AC-47 | Remediation Statistics |
| AC-48 | Task Statistics Integration |
| AC-49 | Global Dashboard |
| AC-50 | Project Dashboard |
| AC-51 | Risk Severity Chart |
| AC-52 | Risk Category Chart |
| AC-53 | Risk Trend Chart |
| AC-54 | Risk Score Card |
| AC-55 | File Risk Ranking |
| AC-56 | Dependency Graph |
| AC-57 | Dependency Path Highlight |
| AC-58 | Evidence Graph |
| AC-59 | Evidence Navigation |
| AC-60 | Agent Workflow Visualization |
| AC-61 | Test Result Visualization |
| AC-62 | Remediation Comparison Chart |
| AC-63 | Global Project Context |
| AC-64 | Commit Context |
| AC-65 | Cross-page Navigation |
| AC-66 | Unified Layout |
| AC-67 | Unified Status Components |
| AC-68 | Loading State |
| AC-69 | Empty State |
| AC-70 | Error State |
| AC-71 | ECharts Lifecycle Management |
| AC-72 | Report API |
| AC-73 | Dashboard API |
| AC-74 | Statistics API |
| AC-75 | Database Migration |
| AC-76 | Task Integration |
| AC-77 | SSE Integration |
| AC-78 | Report Permission Validation |
| AC-79 | Report Download Security |
| AC-80 | HTML Injection Protection |
| AC-81 | Report Version Integrity |
| AC-82 | Cross-project Statistics Protection |
| AC-83 | 原始十四项功能需求检查 |
| AC-84 | 独立测试计划与报告完整性 |
| AC-85 | Backend Unit Tests |
| AC-86 | Backend Integration Tests |
| AC-87 | Frontend Tests |
| AC-88 | Ruff Check |
| AC-89 | Frontend Build |
| AC-90 | Dashboard Real Integration |
| AC-91 | Report Real Integration |
| AC-92 | Test Report Real Integration |
| AC-93 | Visualization Real Integration |
| AC-94 | Browser End-to-End Test |
| AC-95 | 前十三期功能回归测试 |
| AC-96 | Documentation Update |
| AC-97 | Phase 14 Summary |

验收状态统一：

- PASS。
- FAIL。
- BLOCKED。
- NOT RUN。

每项 PASS 必须提供实际执行证据。

不能将 Mock 测试通过等同于真实业务联调成功。

---

# 51. 文档交付

新增：

```text
docs/
├── architecture/
│   ├── unified-reporting-design.md
│   ├── statistics-design.md
│   ├── visualization-design.md
│   └── frontend-navigation-design.md
│
├── development/
│   ├── Phase-14.md
│   └── Phase-14-implementation-plan.md
│
└── acceptance/
    ├── Phase-14-summary.md
    └── requirement-coverage-matrix.md
```

更新：

- README.md。
- 数据库设计文档。
- API 文档。
- 系统总体架构。
- Risk Engine 文档。
- Test Execution 文档。
- Remediation 文档。
- Task Management 文档。

requirement-coverage-matrix.md 必须对照原始软件说明书，而不是仅对照后续扩展开发任务。

---

# 52. Codex 最终执行指令

现在正式开始 AgentGuard Phase 14 开发。

首先完整检查前十三期实际工程代码。

生成：

docs/development/Phase-14-implementation-plan.md

然后连续执行以下批次，不需要等待用户逐批确认。

## Batch 14-A：报告基础设施

- ReportType。
- ReportMetadata。
- ReportRegistry。
- UnifiedReportService。
- ReportRepository。
- ReportVersion。
- ReportStorage。
- Report Data Adapter。

## Batch 14-B：业务报告整合

- Change Analysis Report。
- Dependency Impact Report。
- Risk Assessment Report。
- Test Plan Report。
- Test Execution Report。
- Remediation Verification Report。
- Comprehensive Analysis Report。

## Batch 14-C：报告导出

- JSON Renderer。
- Markdown Renderer。
- HTML Renderer。
- 安全模板。
- Report Hash。
- Report Artifact。
- Report Download。

## Batch 14-D：统一统计

- Global Statistics。
- Project Statistics。
- Risk Statistics。
- Test Statistics。
- Agent Statistics。
- Approval Statistics。
- Remediation Statistics。
- Task Statistics。
- 统计口径统一。

## Batch 14-E：Dashboard

- Global Dashboard。
- Project Dashboard。
- Metric Cards。
- Recent Activities。
- Risk Trend。
- Risk Distribution。
- Test Summary。
- Task Summary。

## Batch 14-F：可视化

- BaseChart。
- Risk Chart。
- Dependency Graph。
- Evidence Graph。
- Agent Workflow。
- Test Visualization。
- Remediation Comparison。

## Batch 14-G：报告中心

- Report Center。
- Report Viewer。
- Report Search。
- Report Filtering。
- Report Versions。
- Report Download。
- Report Export。

## Batch 14-H：前端整体优化

- Global Layout。
- Navigation。
- Project Context。
- Commit Context。
- Cross-page Navigation。
- Loading State。
- Empty State。
- Error State。
- 状态组件统一。
- 页面样式统一。

## Batch 14-I：任务与 API 集成

- Report Generation Handler。
- Task Events。
- SSE。
- Report API。
- Dashboard API。
- Statistics API。
- Alembic Migration。

## Batch 14-J：原始需求检查

检查原始十四个模块。

重点确认：

- 独立测试计划。
- 独立测试执行。
- 测试结果报告。
- 风险报告。
- 项目知识库。
- 分析历史。
- 证据来源。
- 页面操作入口。

生成 requirement-coverage-matrix.md。

## Batch 14-K：测试与验收

- 后端单元测试。
- 后端集成测试。
- 前端自动化测试。
- 报告安全测试。
- 统计准确性测试。
- 图表测试。
- Ruff。
- Frontend Build。
- 真实浏览器联调。
- 前十三期回归测试。

## Batch 14-L：文档交付

生成：

- unified-reporting-design.md。
- statistics-design.md。
- visualization-design.md。
- frontend-navigation-design.md。
- Phase-14-summary.md。
- requirement-coverage-matrix.md。

完成 AC-01 至 AC-97 验收。

---

# 53. 开发约束

1. 不重复实现前十三期核心业务。
2. 不推翻现有项目架构。
3. 不创建 .env 或 .env.example。
4. 所有运行配置使用系统环境变量。
5. 不删除已有数据库数据。
6. 不覆盖历史报告。
7. 不修改历史审批绑定。
8. 不伪造风险评分。
9. 不伪造测试结果。
10. 不伪造 Dashboard 统计。
11. 不使用固定演示数据冒充真实业务数据。
12. 不允许跨项目统计。
13. 不允许跨 Commit 错误关联。
14. 不允许任意文件下载。
15. 不允许 HTML 注入。
16. 不允许报告泄露 API Key。
17. 不允许报告生成绕过权限。
18. 不允许模型自行批准风险。
19. 不允许未经授权执行测试。
20. 不允许宿主机直接执行不可信代码。
21. 不允许擅自 Git Commit 或 Push。
22. 不允许重写已有核心算法以追求界面效果。
23. 所有数据库修改使用 Alembic。
24. 所有测试结果必须来自真实执行。
25. 所有缺失能力必须明确记录。

如果发现前置能力缺失：

- 记录具体原因。
- 标记 BLOCKED。
- 完成不依赖该能力的开发。
- 必要的界面、报告和数据关联缺陷本期修复。
- 大型核心问题进入 Phase 15 整改清单。

每批开发完成后执行相关测试。

不得只创建页面和接口占位。

---

# 54. 最终交付目标

Phase 14 完成后，AgentGuard 必须能够：

1. 在统一 Dashboard 查看真实项目数据。
2. 在 Project Dashboard 查看项目分析情况。
3. 查看 Git Commit 和代码变更。
4. 查看 AST 结构变化。
5. 可视化依赖影响范围。
6. 查看 Agent 工作流。
7. 查看风险评分和证据。
8. 独立生成测试计划。
9. 查看实际测试执行结果。
10. 查看人工审批记录。
11. 查看智能修复结果。
12. 查看修复前后风险变化。
13. 统一查询所有报告。
14. 生成综合分析报告。
15. 导出 JSON、Markdown 和 HTML。
16. 查看历史报告版本。
17. 查看真实任务进度。
18. 从风险发现跳转至对应证据。
19. 从测试结果跳转至关联风险。
20. 通过完整用户流程操作系统。
21. 保持所有前十三期功能兼容。
22. 具有统一、专业、清晰的前端界面。

最终生成：

docs/acceptance/Phase-14-summary.md

总结必须包含：

- 实际工程检查。
- 新增文件。
- 修改文件。
- 报告类型清单。
- 报告生成架构。
- 报告版本管理。
- 统计指标定义。
- Dashboard 实现。
- 数据可视化实现。
- 全局导航。
- 用户操作流程。
- 数据库迁移。
- API 清单。
- 前端组件。
- 自动化测试结果。
- 真实业务联调。
- 浏览器测试结果。
- AC-01 至 AC-97。
- 原始需求覆盖情况。
- 已知问题。
- Phase 15 整改清单。

Phase 14 完成后停止开发，不得提前开始 Phase 15。

现在正式执行 AgentGuard Phase 14 实际开发任务。

必须修改真实工程代码、运行测试、完成前后端联调，并生成最终阶段验收总结。