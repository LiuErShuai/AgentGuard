# AgentGuard V1.0 — Phase 10 智能风险评估引擎与可解释性报告系统开发任务书

**项目名称：** AgentGuard  
**开发阶段：** Phase 10  
**阶段名称：** Risk Intelligence & Explainable Reporting  
**前置阶段：** Phase 01～09  
**核心目标：** 建立可解释、可量化、可追溯的代码变更安全风险评估引擎。

---

# 1. 项目背景

AgentGuard 是一个基于 AI Agent 的代码变更安全分析系统。

前九期已经建立了以下能力：

- Git Diff 代码变更分析。
- Python AST 代码结构分析。
- NetworkX 模块依赖分析。
- ChromaDB RAG 知识库。
- DeepSeek 大模型接入。
- LangChain 1.x 模型调用与工具管理。
- LangGraph 1.x 多 Agent 工作流。
- Supervisor Agent。
- Change Analysis Agent。
- Code Structure Agent。
- Dependency Impact Agent。
- Knowledge Agent。
- Test Impact Agent。
- Risk Assessment Agent。
- Review Agent。
- Evidence 管理。
- Checkpoint。
- SSE 实时工作流进度。

Phase 10 不重复实现上述功能。

本期重点是将 Phase 09 产生的结构化分析结果进一步加工，建立真正可解释的风险评估体系。

# 2. 本期核心目标

必须实现：

1. Risk Intelligence Engine。
2. Deterministic Risk Rules。
3. Risk Rule Registry。
4. Risk Scoring Engine。
5. Risk Severity Classification。
6. Risk Confidence Assessment。
7. Evidence Quality Assessment。
8. Risk Finding Normalization。
9. Risk Finding Deduplication。
10. Risk Correlation。
11. Evidence Relationship Graph。
12. Risk Impact Analysis。
13. Security-sensitive Change Detection。
14. Risk Policy Management。
15. Risk Explanation Generation。
16. Recommendation Engine。
17. Risk Report Builder。
18. Markdown Report。
19. HTML Report。
20. Structured JSON Report。
21. Risk Statistics。
22. Risk Distribution。
23. File-level Risk Analysis。
24. Module-level Risk Analysis。
25. Historical Risk Comparison。
26. Risk Finding Fingerprint。
27. Report Version Management。
28. Frontend Risk Dashboard。
29. Risk Detail Visualization。
30. Automated Testing。

本期不开发自动修改代码、自动修复漏洞和自动提交 Git。

---

# 3. 整体架构

```text
                Phase 09 Multi-Agent
                         |
                         v
               AgentGuard Analysis Data
                         |
                         v
                Finding Normalizer
                         |
                         v
                Evidence Validator
                         |
                         v
                 Risk Rule Engine
                         |
                         v
                 Risk Correlation
                         |
                         v
                 Risk Scoring Engine
                         |
                         v
                Severity Classifier
                         |
                         v
               Confidence Assessment
                         |
                         v
                Risk Policy Engine
                         |
                         v
                Risk Explanation
                         |
                         v
                Recommendation Engine
                         |
                         v
                  Report Builder
                         |
             +-----------+-----------+
             |           |           |
             v           v           v
           JSON       Markdown     HTML
             |           |           |
             +-----------+-----------+
                         |
                         v
                   SQLite Storage
                         |
                         v
                    FastAPI
                         |
                         v
                     Vue 3
                         |
             +-----------+-----------+
             |           |           |
             v           v           v
         Dashboard   Risk Detail   Reports
```

要求：

- 风险计算不能完全依赖大模型。
- 关键风险判断必须有确定性规则。
- 大模型负责辅助解释和生成建议。
- Evidence Validator 负责验证证据真实性。
- 最终风险等级由 Risk Scoring Engine 和 Risk Policy Engine 共同决定。
- 不允许模型直接覆盖确定性规则的结果。

---

# 4. Risk Intelligence Engine

新增风险评估核心模块。

建议目录：

```text
backend/app/risk_engine/
├── __init__.py
├── engine.py
├── schemas.py
├── exceptions.py
├── normalizer.py
├── deduplicator.py
├── correlation.py
├── scoring.py
├── severity.py
├── confidence.py
├── policy.py
├── explanation.py
├── recommendation.py
├── fingerprint.py
│
├── rules/
│   ├── __init__.py
│   ├── base.py
│   ├── registry.py
│   ├── loader.py
│   ├── evaluator.py
│   ├── schemas.py
│   └── builtins/
│       ├── change_scope.py
│       ├── dependency_impact.py
│       ├── security_sensitive.py
│       ├── test_coverage.py
│       ├── api_change.py
│       └── data_change.py
│
├── evidence/
│   ├── __init__.py
│   ├── graph.py
│   ├── relationship.py
│   ├── validator.py
│   └── analyzer.py
│
└── reporting/
    ├── __init__.py
    ├── builder.py
    ├── json_renderer.py
    ├── markdown_renderer.py
    ├── html_renderer.py
    ├── templates/
    └── schemas.py
```

实际目录必须根据现有项目结构调整。

## 4.1 RiskEngine

统一风险分析入口：

```python
class RiskEngine:

    async def evaluate(
        self,
        workflow_run_id: str,
        project_id: int,
        comparison_id: int,
    ):
        """
        Execute the complete risk assessment pipeline.
        """
        raise NotImplementedError
```

执行步骤：

1. 加载 Phase 09 工作流结果。
2. 检查项目和 Commit 一致性。
3. 读取 Risk Findings。
4. 标准化 Finding。
5. 验证 Evidence。
6. 执行确定性风险规则。
7. 进行风险关联分析。
8. 计算风险评分。
9. 计算风险可信度。
10. 确定最终风险等级。
11. 生成解释。
12. 生成修复建议。
13. 生成报告。
14. 持久化结果。

所有步骤必须具有独立接口和单元测试。

---

# 5. Risk Finding 标准化

Phase 09 的多个 Agent 可能生成重复或格式不同的风险发现。

必须实现 FindingNormalizer。

统一输出：

```python
class NormalizedRiskFinding(BaseModel):

    finding_id: str

    workflow_run_id: str

    project_id: int

    comparison_id: int

    commit_sha: str

    title: str

    category: str

    description: str

    severity: str

    affected_files: list[str]

    affected_symbols: list[str]

    evidence_refs: list[str]

    recommendations: list[str]

    source_agents: list[str]

    limitations: list[str]
```

要求：

- 统一风险类别。
- 统一风险等级。
- 统一文件路径格式。
- 统一证据引用。
- 统一 Agent 来源。
- 过滤非法字段。
- 验证项目归属。
- 验证 Commit。
- 不允许丢失原始 Finding ID。
- 不允许无依据地改变风险描述。

# 6. Deterministic Risk Rules

这是本期最重要的模块之一。

必须建立确定性风险规则引擎。

规则不依赖大模型自行判断，而是根据真实分析数据执行。

## 6.1 RiskRule 基础接口

```python
class BaseRiskRule:

    rule_id: str

    name: str

    category: str

    description: str

    enabled: bool = True

    def evaluate(self, context):
        raise NotImplementedError
```

每条规则必须返回：

- 是否命中。
- 风险类别。
- 风险描述。
- 风险影响范围。
- 关联证据。
- 规则版本。
- 命中原因。

## 6.2 内置规则

### CHANGE-001：大范围代码修改

根据真实 Git Diff 统计：

- 修改文件数量。
- 新增行数。
- 删除行数。
- 修改模块数量。

识别大范围变更。

不能简单地将文件数量多等同于高风险，必须结合项目配置的阈值和其他影响因素。

### DEP-001：高影响依赖变更

识别：

- 被多个模块依赖的修改模块。
- 高影响传播路径。
- 核心模块依赖变化。
- 循环依赖变化。

复用 Phase 06 和 Phase 09 的依赖分析结果。

### SEC-001：安全敏感代码变更

识别与以下功能有关的代码变更：

- 身份认证。
- 权限控制。
- 密码处理。
- Token 验证。
- SQL 查询。
- 文件上传。
- 路径处理。
- 加密处理。
- 反序列化。
- 敏感配置处理。

优先复用 AST 和现有代码分析工具。

本规则只能识别安全敏感区域的变更及已有证据支持的问题，不得仅凭函数名或关键词就断言存在漏洞。

### TEST-001：测试覆盖不足

识别：

- 修改函数缺少已确认的关联测试。
- 修改模块缺少测试。
- 关键依赖变化没有明确回归测试。
- 重要接口变化缺少验证。

必须区分：

- 已确认没有测试。
- 未找到关联测试。
- 尚未完成测试映射。

不能将检索不到测试直接认定为没有测试覆盖。

### API-001：接口变更

识别：

- 函数参数变化。
- 返回值变化。
- 公共类接口变化。
- API 路由变化。
- 数据结构变化。

必须结合 AST 和真实源码信息。

### DATA-001：数据结构变更

识别：

- ORM 模型字段变化。
- Pydantic Schema 变化。
- 数据字段类型变化。
- 数据库结构变化。
- 数据处理逻辑变化。

如果项目已有数据库迁移信息，优先复用。

## 6.3 Rule Registry

提供：

```python
register_rule()
unregister_rule()
get_rule()
list_rules()
enable_rule()
disable_rule()
evaluate_rules()
```

要求：

- 规则 ID 唯一。
- 规则版本可追踪。
- 规则可以启用或禁用。
- 规则执行结果可追溯。
- 规则执行异常不能静默忽略。
- 不允许动态执行任意 Python 代码。
- 不允许通过模型生成可执行规则。
- 规则加载必须经过 Schema 校验。

规则配置可以使用项目内 JSON 配置文件，但系统环境变量仍然是唯一的运行环境配置来源，不创建 .env 文件。

---

# 7. Risk Scoring Engine

实现统一风险评分机制。

## 7.1 评分维度

| 维度 | 建议权重 | 说明 |
|---|---:|---|
| Change Impact | 25% | 代码修改影响 |
| Dependency Impact | 25% | 模块依赖影响 |
| Security Sensitivity | 25% | 安全敏感程度 |
| Test Gap | 15% | 测试验证不足 |
| Evidence Quality | 10% | 证据质量 |

以上为初始建议权重，必须支持配置化和版本管理。

## 7.2 评分公式

```text
Risk Score =
    Change Impact × 0.25
  + Dependency Impact × 0.25
  + Security Sensitivity × 0.25
  + Test Gap × 0.15
  + Evidence Quality × 0.10
```

每个维度使用 0～100 分。

最终分数限制在 0～100。

注意：

- 缺失数据不能直接按 0 分处理。
- 必须明确区分零风险和未知风险。
- 如果关键维度缺失，降低评估完整性。
- 保留各维度原始分数。
- 保留评分规则版本。
- 保留计算过程。

## 7.3 风险等级

初始等级：

| 分数 | 风险等级 |
|---|---|
| 0～19 | LOW |
| 20～39 | MEDIUM |
| 40～69 | HIGH |
| 70～100 | CRITICAL |

另外支持 UNKNOWN。

UNKNOWN 用于：

- 关键证据缺失。
- 数据源不完整。
- 评分条件无法满足。
- 核心分析失败。

必须允许 Risk Policy Engine 根据确定性安全规则进行风险等级上调。

大模型不能直接修改最终分数。

## 7.4 Score Result

```python
class RiskScoreResult(BaseModel):

    score: float

    severity: str

    dimension_scores: dict[str, float]

    scoring_version: str

    calculation_details: list[dict]

    missing_dimensions: list[str]

    limitations: list[str]
```

---

# 8. Risk Confidence Assessment

风险等级和可信度必须分开。

例如：

一个风险可以是 CRITICAL，但由于缺少完整证据，其置信度只有 MEDIUM。

实现：

```python
class RiskConfidenceResult(BaseModel):

    confidence_score: float

    confidence_level: str

    evidence_count: int

    verified_evidence_count: int

    source_diversity: int

    completeness: float

    limitations: list[str]
```

可信度评价维度：

- Evidence 是否真实。
- Evidence 是否属于当前 Commit。
- Evidence 来源是否多样。
- 是否有 AST 支持。
- 是否有 Dependency 支持。
- 是否有 Git Diff 支持。
- 是否存在矛盾信息。
- 是否缺少关键分析结果。

建议等级：

- LOW。
- MEDIUM。
- HIGH。

禁止将模型自我报告的 confidence 直接作为可信度。

可信度必须根据实际证据验证情况计算。

---

# 9. Risk Finding Deduplication

多个 Agent 可能发现相同问题。

实现：

- Finding Fingerprint。
- Duplicate Detection。
- Finding Merge。
- Source Agent Tracking。
- Evidence Merge。

指纹建议综合：

- project_id。
- category。
- file_path。
- symbol_name。
- rule_id 或风险语义标识。

要求：

- 同一工作流中相同风险去重。
- 不同 Commit 之间可以关联历史风险。
- 保留所有来源 Agent。
- 合并有效 Evidence。
- 不得将两个不同问题错误合并。
- 保留原始 Finding ID。
- 记录去重原因。

不要只使用标题文本进行去重。

---

# 10. Evidence Relationship Graph

建立风险与证据之间的关系图。

复用 NetworkX。

建议关系：

```text
Project
  |
  v
Commit
  |
  v
Changed File
  |
  v
Changed Symbol
  |
  v
Affected Module
  |
  v
Dependency Path
  |
  v
Evidence
  |
  v
Risk Finding
  |
  v
Recommendation
```

支持：

- 风险与文件关联。
- 风险与函数关联。
- 风险与模块关联。
- 风险与证据关联。
- 风险与依赖路径关联。
- 风险与测试关联。
- 风险与 Agent 来源关联。

实现：

```python
class EvidenceGraphService:

    def build_graph(self, analysis_data):
        pass

    def get_finding_evidence(self, finding_id):
        pass

    def get_affected_modules(self, finding_id):
        pass

    def get_dependency_paths(self, finding_id):
        pass

    def get_related_findings(self, finding_id):
        pass
```

要求：

- 所有节点具有唯一 ID。
- 所有关系具有明确类型。
- 所有关系可以追溯。
- 不允许创建没有来源的证据节点。
- 不允许跨项目建立关系。
- 不允许跨 Commit 错误关联。
- 图数据可以从持久化证据关系重建。

---

# 11. Risk Policy Engine

建立确定性风险策略引擎。

负责：

- 风险等级校准。
- 强制风险规则。
- 证据不足降级或标记 UNKNOWN。
- 关键安全变更标记。
- 风险评估完整性。
- 规则冲突检测。
- 风险输出合法性。

要求：

1. CRITICAL 风险必须满足明确策略条件。
2. 高风险安全规则必须有真实证据。
3. 不能因测试数据缺失而直接断言漏洞存在。
4. 不能因没有发现风险就输出绝对安全。
5. 规则冲突必须记录。
6. 所有策略必须有版本。
7. 所有最终调整必须有原因。

---

# 12. Risk Explanation

建立风险解释服务。

每条风险必须说明：

- 发现了什么。
- 为什么认为存在风险。
- 修改了哪个文件。
- 影响了哪个函数或模块。
- 可能影响哪些下游模块。
- 关联了哪些 Evidence。
- 使用了哪些确定性规则。
- 为什么判定为当前等级。
- 哪些内容尚未验证。
- 建议如何进一步验证。

可以复用 Phase 08 LLMService 和 Phase 09 Review Agent。

但必须遵守：

- 模型只能基于现有证据解释。
- 不得编造代码行为。
- 不得编造漏洞。
- 不得编造文件路径。
- 不得编造函数。
- 不得编造修复结果。
- 所有解释经过 Pydantic 校验。
- 所有 Evidence 引用经过验证。

---

# 13. Recommendation Engine

建立修复和验证建议生成服务。

建议分为：

1. Immediate Action。
2. Recommended Action。
3. Additional Verification。
4. Regression Testing。
5. Security Review。

每项建议：

```python
class RiskRecommendation(BaseModel):

    recommendation_id: str

    finding_id: str

    priority: str

    action_type: str

    title: str

    description: str

    affected_files: list[str]

    related_evidence: list[str]

    verification_steps: list[str]

    limitations: list[str]
```

要求：

- 建议必须与风险关联。
- 建议必须有证据依据。
- 优先给出可执行的验证步骤。
- 不得声称已经修复。
- 不得自动修改源码。
- 不得自动执行 Shell。
- 不得自动提交 Git。

---

# 14. Risk Report Builder

这是本期另一个核心模块。

统一生成报告：

```python
class RiskAnalysisReport(BaseModel):

    report_id: str

    report_version: str

    workflow_run_id: str

    project_id: int

    comparison_id: int

    commit_sha: str

    overall_status: str

    overall_risk_score: float | None

    overall_severity: str

    confidence_level: str

    executive_summary: str

    change_summary: dict

    risk_statistics: dict

    risk_findings: list[dict]

    affected_files: list[dict]

    affected_modules: list[dict]

    evidence_registry: list[dict]

    recommendations: list[dict]

    test_impact: dict

    limitations: list[str]

    generated_at: datetime
```

## 14.1 报告章节

报告至少包含：

### 第一章：执行摘要

- 项目名称。
- 分析任务 ID。
- Commit SHA。
- 总体风险等级。
- 总体风险评分。
- 可信度。
- 风险发现总数。
- 主要风险摘要。

### 第二章：代码变更概览

- 修改文件数。
- 新增代码行数。
- 删除代码行数。
- 修改模块数。
- 关键函数变化。
- 主要变更内容。

### 第三章：风险统计

- LOW 数量。
- MEDIUM 数量。
- HIGH 数量。
- CRITICAL 数量。
- UNKNOWN 数量。
- 风险类别分布。

### 第四章：风险详细分析

每个风险展示：

- Finding ID。
- 风险标题。
- 风险类别。
- 风险等级。
- 风险分数。
- 可信度。
- 受影响文件。
- 受影响函数。
- 风险解释。
- 证据引用。
- 关联依赖。
- 修复建议。

### 第五章：影响范围分析

- 直接影响模块。
- 间接影响模块。
- 依赖传播路径。
- 关键业务模块。
- 潜在回归范围。

### 第六章：测试影响分析

- 相关测试文件。
- 已确认关联测试。
- 候选测试。
- 缺失测试证据。
- 建议执行的测试。

### 第七章：修复与验证建议

按照优先级排列。

### 第八章：证据与分析限制

- Evidence 来源。
- Evidence ID。
- 对应 Commit。
- 分析工具来源。
- 未验证信息。
- 分析失败项。
- 评估限制。

## 14.2 报告格式

必须支持：

- JSON。
- Markdown。
- HTML。

HTML 必须采用安全模板渲染。

禁止直接将模型输出插入未经转义的 HTML。

本期不强制实现 PDF。

## 14.3 报告版本管理

支持：

- report_version。
- generated_at。
- workflow_run_id。
- scoring_version。
- rule_set_version。
- prompt_version。
- commit_sha。

相同分析结果重新生成报告时，必须能够追踪版本变化。

---

# 15. Historical Risk Comparison

增加历史风险关联能力。

比较同一个项目不同 Commit 的风险情况。

支持：

- 本次新增风险。
- 之前已经存在的风险。
- 风险等级上升。
- 风险等级下降。
- 已不再出现的风险。
- 风险持续时间。
- 重复出现的问题。

使用 Finding Fingerprint 关联不同工作流中的风险。

注意：

风险在新 Commit 中没有出现，不一定代表已经修复。

必须区分：

- NOT_OBSERVED：本次未观察到。
- VERIFIED_RESOLVED：有足够证据确认已解决。
- PERSISTING：持续存在。
- REGRESSED：之前未观察到，现在重新出现。
- UNKNOWN：无法确定。

不得仅根据 Finding 消失就认定漏洞已经修复。

---

# 16. 数据库设计

复用现有 SQLAlchemy Base、Alembic 和 Phase 09 数据模型。

新增或扩展：

## 16.1 risk_assessments

- id。
- assessment_id。
- workflow_run_id。
- project_id。
- comparison_id。
- commit_sha。
- overall_score。
- overall_severity。
- confidence_level。
- assessment_status。
- scoring_version。
- rule_set_version。
- created_at。

## 16.2 risk_findings

如果已有 Phase 09 表，优先扩展，不要重复创建。

需要保存：

- finding_id。
- assessment_id。
- fingerprint。
- category。
- severity。
- score。
- confidence_score。
- title。
- description。
- affected_files。
- affected_symbols。
- evidence_refs。
- source_agents。
- status。
- created_at。

## 16.3 risk_rule_executions

- id。
- assessment_id。
- rule_id。
- rule_version。
- matched。
- result_data。
- execution_status。
- execution_time_ms。
- created_at。

## 16.4 risk_recommendations

- id。
- assessment_id。
- finding_id。
- priority。
- action_type。
- title。
- description。
- verification_steps。
- created_at。

## 16.5 evidence_relationships

- id。
- project_id。
- commit_sha。
- source_id。
- target_id。
- relationship_type。
- metadata。
- created_at。

## 16.6 risk_reports

- id。
- report_id。
- assessment_id。
- report_version。
- report_format。
- report_path。
- report_status。
- generated_at。

## 16.7 risk_history

- id。
- project_id。
- fingerprint。
- previous_assessment_id。
- current_assessment_id。
- previous_severity。
- current_severity。
- change_type。
- created_at。

要求：

- 数据库变更必须通过 Alembic。
- 建立必要索引。
- 防止重复报告。
- 防止重复 Finding。
- 保留历史分析结果。
- 支持分页查询。
- 支持报告版本查询。
- 保留项目和 Commit 关联。
- 不得删除 Phase 09 已有业务数据。

---

# 17. FastAPI API

建议新增：

| 方法 | 路径 | 功能 |
|---|---|---|
| POST | /risk-assessments | 启动风险评估 |
| GET | /risk-assessments | 风险评估列表 |
| GET | /risk-assessments/{id} | 评估详情 |
| GET | /risk-assessments/{id}/findings | 风险列表 |
| GET | /risk-assessments/{id}/statistics | 风险统计 |
| GET | /risk-assessments/{id}/score | 评分详情 |
| GET | /risk-assessments/{id}/evidence | 证据关系 |
| GET | /risk-assessments/{id}/recommendations | 修复建议 |
| GET | /risk-assessments/{id}/history | 历史比较 |
| POST | /risk-assessments/{id}/reports | 生成报告 |
| GET | /risk-reports | 报告列表 |
| GET | /risk-reports/{report_id} | 报告详情 |
| GET | /risk-reports/{report_id}/download | 下载报告 |
| GET | /risk-rules | 规则列表 |
| GET | /risk-rules/{rule_id} | 规则详情 |

具体路径以项目已有 API 规范为准。

要求：

- 统一响应结构。
- Pydantic 请求和响应校验。
- 项目权限验证。
- 资源归属验证。
- 分页。
- 异常处理。
- 下载路径安全。
- 禁止任意文件读取。

---

# 18. 前端开发

复用现有 Vue 3、Element Plus、Pinia、Axios 和 ECharts。

新增页面建议：

```text
frontend/src/
├── api/
│   └── riskAssessment.js
│
├── stores/
│   └── riskAssessment.js
│
├── views/
│   └── risk/
│       ├── RiskDashboard.vue
│       ├── RiskAssessmentList.vue
│       ├── RiskAssessmentDetail.vue
│       ├── RiskFindingDetail.vue
│       ├── RiskReportList.vue
│       ├── RiskReportViewer.vue
│       ├── RiskRuleManagement.vue
│       └── RiskHistoryComparison.vue
│
└── components/
    └── risk/
        ├── RiskScoreCard.vue
        ├── RiskSeverityChart.vue
        ├── RiskCategoryChart.vue
        ├── RiskFindingTable.vue
        ├── RiskEvidenceGraph.vue
        ├── RiskImpactGraph.vue
        ├── RiskRecommendation.vue
        ├── RiskExplanation.vue
        ├── RiskHistoryChart.vue
        └── ReportPreview.vue
```

## 18.1 RiskDashboard.vue

展示：

- 总体风险评分。
- 风险等级。
- HIGH 和 CRITICAL 数量。
- 风险类别分布。
- 风险变化趋势。
- 最近分析任务。
- 高风险文件排行。

使用 ECharts 实现。

## 18.2 RiskAssessmentDetail.vue

展示：

- 项目信息。
- Commit SHA。
- 总体评分。
- 评分维度。
- 可信度。
- 风险列表。
- 受影响模块。
- 证据关系。
- 测试影响。
- 修复建议。

## 18.3 RiskFindingDetail.vue

展示：

- 风险标题。
- 风险类型。
- 风险等级。
- 风险评分。
- 可信度。
- 受影响文件。
- 受影响函数。
- 风险解释。
- Evidence。
- 依赖影响路径。
- 关联 Agent。
- 修复和验证建议。

## 18.4 RiskEvidenceGraph.vue

展示：

Risk Finding → Evidence → File → Symbol → Module → Dependency。

要求：

- 支持节点展开。
- 支持查看节点详情。
- 支持显示关系类型。
- 支持项目过滤。
- 支持 Commit 过滤。
- 不展示无效证据。

优先复用已有 Vue Flow；如果项目没有安装，使用轻量级可视化实现，不要引入不必要依赖。

## 18.5 RiskReportViewer.vue

支持：

- 报告预览。
- 报告版本。
- JSON 查看。
- Markdown 查看。
- HTML 查看。
- 下载报告。

HTML 必须安全展示。

---

# 19. 自动化测试

使用 pytest、unittest.mock 和 Ruff。

## 19.1 Risk Engine

- Engine 初始化。
- 正常风险评估。
- 空 Finding。
- 无效 Finding。
- 缺失数据。
- 部分 Agent 失败。
- 数据源不一致。

## 19.2 Risk Rules

- 规则注册。
- 规则注销。
- 规则启用和禁用。
- 规则版本。
- CHANGE-001。
- DEP-001。
- SEC-001。
- TEST-001。
- API-001。
- DATA-001。
- 规则执行异常。
- 规则冲突。

## 19.3 Risk Scoring

- 评分公式。
- 权重配置。
- 分数边界。
- 缺失维度。
- UNKNOWN。
- 风险等级分类。
- 规则强制上调。
- 评分版本。

## 19.4 Confidence

- Evidence 真实性。
- Evidence 完整性。
- 来源多样性。
- 矛盾信息。
- 不同可信度等级。
- 缺少证据。

## 19.5 Deduplication

- 相同风险去重。
- 不同风险保留。
- 多 Agent 来源合并。
- Evidence 合并。
- 不同 Commit 关联。
- 指纹稳定性。

## 19.6 Evidence Graph

- 节点创建。
- 关系创建。
- 风险证据查询。
- 依赖路径。
- 跨项目隔离。
- 跨 Commit 隔离。
- 图重建。

## 19.7 Report

- JSON 报告。
- Markdown 报告。
- HTML 报告。
- 报告 Schema。
- 报告版本。
- 报告数据完整性。
- HTML 注入防护。
- 下载路径安全。

## 19.8 Historical Comparison

- 新增风险。
- 持续风险。
- 风险等级变化。
- 未观察到风险。
- 已验证解决。
- 无法判断。
- 跨 Commit 比较。

---

# 20. 真实端到端联调

使用真实 AgentGuard 项目和真实 Phase 09 工作流数据。

至少完成以下测试：

### 测试一：风险数据读取

读取一个已经完成的 Phase 09 工作流。

验证：

- workflow_run_id。
- project_id。
- comparison_id。
- commit_sha。
- Agent Findings。
- Evidence Registry。

### 测试二：确定性风险规则

构造真实代码变更场景。

验证：

- 修改文件识别。
- 依赖影响识别。
- 安全敏感区域识别。
- 测试影响识别。
- API 变更识别。

每条规则必须有可追溯输入和输出。

### 测试三：风险评分

验证：

- 各维度分数。
- 权重计算。
- 总体风险分数。
- 风险等级。
- 缺失维度处理。
- UNKNOWN 处理。

### 测试四：证据关联

验证：

- 风险与证据关联。
- 风险与文件关联。
- 风险与函数关联。
- 风险与模块关联。
- 依赖传播路径。

### 测试五：报告生成

生成真实：

- JSON。
- Markdown。
- HTML。

验证内容与数据库风险结果一致。

### 测试六：历史风险比较

选择同一个项目的两个真实 Commit。

验证：

- 新增风险。
- 持续风险。
- 风险变化。
- 未观察到风险。
- 无法确定是否解决的风险。

### 测试七：前端联调

验证：

- 风险 Dashboard。
- 风险详情。
- Evidence Graph。
- 报告预览。
- 报告下载。
- 历史比较。

不得使用静态假数据冒充真实端到端结果。

---

# 21. 性能与安全要求

## 21.1 性能

- 风险规则执行时间可统计。
- 支持批量 Finding。
- 支持分页。
- Evidence Graph 限制节点规模。
- 报告生成不阻塞主线程。
- 大型报告使用异步任务。
- 历史查询建立索引。
- 避免重复计算相同 Commit 的数据。
- 对评分结果进行版本化缓存，缓存必须绑定项目、Commit、规则版本和评分版本。

## 21.2 安全

- 禁止任意 Python 规则执行。
- 禁止任意 Shell 执行。
- 禁止路径穿越。
- 禁止跨项目查询。
- 禁止跨 Commit 混合证据。
- 防止 HTML 注入。
- 防止 Prompt Injection。
- 不记录 API Key。
- 不输出敏感代码全文。
- 不允许模型直接修改风险评分。
- 不允许报告模板执行任意代码。
- 不允许下载任意本地文件。

---

# 22. 开发环境变量

所有配置通过 Windows 系统环境变量管理。

禁止创建 .env 和 .env.example。

建议：

| 环境变量 | 用途 |
|---|---|
| AGENTGUARD_RISK_SCORING_VERSION | 评分版本 |
| AGENTGUARD_RISK_RULE_SET_VERSION | 规则集版本 |
| AGENTGUARD_RISK_MAX_FINDINGS | 单次最大风险数量 |
| AGENTGUARD_RISK_REPORT_DIR | 报告输出目录 |
| AGENTGUARD_RISK_ENABLE_AI_EXPLANATION | 是否启用 AI 解释 |
| AGENTGUARD_RISK_HISTORY_LIMIT | 历史比较数量 |
| AGENTGUARD_RISK_GRAPH_MAX_NODES | 证据图最大节点数 |
| AGENTGUARD_RISK_REPORT_TIMEOUT | 报告生成超时 |

具体默认值根据现有工程配置机制确定。

---

# 23. 验收标准

| 编号 | 验收项目 |
|---|---|
| AC-01 | RiskEngine 初始化 |
| AC-02 | Phase 09 数据集成 |
| AC-03 | FindingNormalizer |
| AC-04 | Finding Schema |
| AC-05 | Finding Fingerprint |
| AC-06 | Finding Deduplication |
| AC-07 | BaseRiskRule |
| AC-08 | Rule Registry |
| AC-09 | Rule Loader |
| AC-10 | Rule Evaluator |
| AC-11 | CHANGE-001 |
| AC-12 | DEP-001 |
| AC-13 | SEC-001 |
| AC-14 | TEST-001 |
| AC-15 | API-001 |
| AC-16 | DATA-001 |
| AC-17 | Risk Scoring Engine |
| AC-18 | Scoring Version |
| AC-19 | Risk Severity Classification |
| AC-20 | UNKNOWN 处理 |
| AC-21 | Confidence Assessment |
| AC-22 | Evidence Quality Assessment |
| AC-23 | Risk Policy Engine |
| AC-24 | Risk Correlation |
| AC-25 | Evidence Graph |
| AC-26 | Evidence Relationship |
| AC-27 | Dependency Impact |
| AC-28 | Risk Explanation |
| AC-29 | Recommendation Engine |
| AC-30 | Finding Evidence Validation |
| AC-31 | Risk Assessment Persistence |
| AC-32 | Risk Rule Execution Persistence |
| AC-33 | Recommendation Persistence |
| AC-34 | Report Builder |
| AC-35 | JSON Report |
| AC-36 | Markdown Report |
| AC-37 | HTML Report |
| AC-38 | Report Version Management |
| AC-39 | Historical Risk Comparison |
| AC-40 | Risk Fingerprint History |
| AC-41 | Risk Dashboard |
| AC-42 | Risk Statistics |
| AC-43 | Risk Category Chart |
| AC-44 | Risk Finding Detail |
| AC-45 | Evidence Graph Visualization |
| AC-46 | Risk Recommendation UI |
| AC-47 | Report Viewer |
| AC-48 | Report Download |
| AC-49 | Risk Rule API |
| AC-50 | Risk Assessment API |
| AC-51 | Risk Report API |
| AC-52 | Database Migration |
| AC-53 | Backend Unit Tests |
| AC-54 | Backend Integration Tests |
| AC-55 | Frontend Tests |
| AC-56 | Ruff Check |
| AC-57 | Frontend Build |
| AC-58 | Risk Rule Real Integration |
| AC-59 | Risk Scoring Real Integration |
| AC-60 | Evidence Graph Real Integration |
| AC-61 | Report Real Integration |
| AC-62 | Historical Comparison Real Integration |
| AC-63 | HTML Security Test |
| AC-64 | Cross-project Isolation |
| AC-65 | Cross-Commit Isolation |
| AC-66 | API Permission Test |
| AC-67 | Report Download Security |
| AC-68 | Performance Test |
| AC-69 | Documentation Update |
| AC-70 | Phase 10 Summary |

验收状态统一为：

- PASS。
- FAIL。
- BLOCKED。
- NOT RUN。

每个 PASS 必须有真实测试依据。

---

# 24. 文档交付

新增：

docs/architecture/risk-engine-architecture.md

docs/architecture/risk-scoring-design.md

docs/architecture/evidence-graph-design.md

docs/development/Phase-10.md

docs/acceptance/Phase-10-summary.md

更新：

- README.md。
- 数据库设计文档。
- 多 Agent 架构文档。
- API 文档。
- 风险评估设计文档。

---

# 25. Codex 最终执行指令

现在正式开始 AgentGuard Phase 10 开发。

首先检查前九期实际工程代码，不得仅凭之前的开发总结判断功能已经实现。

重点检查：

1. Phase 09 Risk Assessment Agent。
2. Phase 09 Review Agent。
3. RiskPolicyEngine。
4. Evidence Validator。
5. Evidence Registry。
6. Agent Findings 数据结构。
7. Agent Workflow 数据结构。
8. Git Diff 服务。
9. AST 服务。
10. Dependency 服务。
11. Test Impact 服务。
12. SQLAlchemy 模型。
13. Alembic 迁移。
14. LLMService。
15. Vue 3 现有页面结构。

检查完成后制定实施方案，并继续实际编码。

按照以下批次执行：

### Batch 10-A：风险引擎基础架构

- RiskEngine。
- FindingNormalizer。
- Risk Schemas。
- Finding Fingerprint。
- Finding Deduplicator。

### Batch 10-B：确定性风险规则

- BaseRiskRule。
- RuleRegistry。
- RuleLoader。
- RuleEvaluator。
- 六类内置风险规则。

### Batch 10-C：风险评分与可信度

- RiskScoringEngine。
- SeverityClassifier。
- ConfidenceAssessment。
- EvidenceQualityAssessment。
- RiskPolicyEngine。

### Batch 10-D：证据关系与风险影响分析

- EvidenceGraph。
- EvidenceRelationship。
- RiskCorrelation。
- ImpactAnalysis。
- Evidence Validation。

### Batch 10-E：风险解释与建议

- RiskExplanation。
- RecommendationEngine。
- AI 辅助解释。
- 解释结果验证。

### Batch 10-F：报告生成

- ReportBuilder。
- JSON Renderer。
- Markdown Renderer。
- HTML Renderer。
- Report Version。
- Report Persistence。

### Batch 10-G：历史风险比较

- Fingerprint History。
- Risk Change Detection。
- Risk Trend。
- Historical Comparison。

### Batch 10-H：后端 API 和前端页面

- Risk APIs。
- Risk Dashboard。
- Risk Assessment Detail。
- Risk Finding Detail。
- Evidence Graph。
- Report Viewer。
- History Comparison。

### Batch 10-I：测试、联调与验收

- 单元测试。
- 集成测试。
- 真实数据测试。
- 安全测试。
- 前端测试。
- Ruff。
- Frontend Build。
- 文档更新。

## 开发约束

1. 不重复实现前九期功能。
2. 不擅自修改前九期核心架构。
3. 不删除已有数据库数据。
4. 不创建 .env 文件。
5. 所有配置使用系统环境变量。
6. 不允许模型直接决定最终风险评分。
7. 不允许没有证据的风险结论。
8. 不允许跨项目和跨 Commit 读取数据。
9. 不允许自动修改源代码。
10. 不允许自动 Git Commit 或 Push。
11. 不允许任意代码执行。
12. 不允许伪造测试结果。
13. 不允许使用静态假数据冒充真实功能。
14. 所有数据库修改使用现有迁移机制。
15. 所有接口必须遵循现有工程规范。

如果前置功能缺失，必须记录 BLOCKED，并尽可能完成不依赖该功能的开发。

每批完成后执行相关测试，修复问题再进入下一批。

不要仅创建文件和接口占位，必须完成实际业务逻辑。

## 最终验收

生成：

docs/acceptance/Phase-10-summary.md

必须包含 AC-01 至 AC-70 的验收结果、测试证据、未完成项目和已知问题。

最终要求：

用户可以选择一个项目和 Git Comparison，基于 Phase 09 多 Agent 分析结果，生成一份具有真实证据、确定性风险评分、风险解释、影响范围、验证建议和历史对比能力的完整代码变更安全分析报告。

Phase 10 完成后停止，不要提前开发 Phase 11。

现在开始实际执行开发任务。
