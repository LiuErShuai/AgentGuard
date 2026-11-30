# AgentGuard V1.0 — Phase 06 模块依赖与影响范围分析开发任务书

## 1. 基本信息

| 项目 | 内容 |
|---|---|
| 项目名称 | AgentGuard |
| 开发阶段 | Phase 06 |
| 任务名称 | 模块依赖与影响范围分析 |
| 前置阶段 | Phase 01～05 |
| 核心技术 | NetworkX、Python AST、GitPython |
| 后端 | Python + FastAPI |
| 数据库 | SQLite + SQLAlchemy |
| 前端 | Vue 3 + Element Plus + ECharts |
| 开发环境 | Windows |

本期必须复用前五期已经实现的功能。

禁止重复实现 Git Diff、Python AST 解析和代码符号提取。

开发前必须检查：

- AGENTS.md
- README.md
- docs/development/Phase-01.md 至 Phase-05.md
- docs/acceptance/Phase-01-summary.md 至 Phase-05-summary.md
- docs/architecture/database-design.md
- docs/architecture/static-analysis-design.md

重点检查 Phase 05 的实际数据结构、导入信息、调用信息、符号标识和数据库关联。

如果实际字段与本任务书示例不一致，以已有工程为准，建立必要的适配层。

所有外部配置使用 Windows 系统环境变量。

禁止创建或使用 .env、.env.example 文件。

本期只执行 Phase 06。

## 2. 开发目标

实现以下功能：

1. 模块依赖关系提取。
2. Python 文件模块名称解析。
3. 项目内部导入目标解析。
4. 函数调用关系解析。
5. 类继承关系解析。
6. 依赖节点建模。
7. 依赖边建模。
8. NetworkX 有向依赖图构建。
9. 节点属性和边属性管理。
10. 直接依赖查询。
11. 直接调用方查询。
12. 直接影响范围分析。
13. 传递影响范围分析。
14. 依赖路径查询。
15. 循环依赖检测。
16. 依赖图统计。
17. Git 变更与依赖图关联。
18. 变更影响范围分析。
19. 依赖分析结果持久化。
20. 依赖分析 REST API。
21. Vue 依赖关系可视化。
22. 影响范围详情展示。
23. 自动化测试。

## 3. 技术选型

### 核心依赖

- NetworkX：图结构和图算法。
- Python AST：复用 Phase 05 的静态结构数据。
- GitPython：复用历史版本信息。
- SQLAlchemy：数据持久化。
- FastAPI：API 服务。
- Pydantic：数据结构和校验。
- Vue 3：前端展示。
- ECharts：统计图表。
- Vue Flow：可选的交互式图结构展示。
- pytest：测试。

使用 NetworkX 的 DiGraph 或 MultiDiGraph。

建议使用 MultiDiGraph，因为两个代码节点之间可能同时存在 IMPORT、CALL、INHERIT 等不同类型的关系。

禁止将 NetworkX 图对象直接序列化为数据库业务对象。

必须设计独立的图数据转换层。

## 4. 本期功能边界

### 必须实现

- Python 模块依赖。
- 项目内部导入解析。
- 函数级调用关系解析。
- 类继承关系解析。
- 依赖图构建。
- 直接依赖查询。
- 直接调用方查询。
- 传递影响分析。
- 最短依赖路径。
- 循环依赖检测。
- 变更影响范围分析。
- 图数据持久化。
- 前后端展示。

### 本期不实现

- Java、JavaScript、TypeScript 完整依赖分析。
- 动态运行时调用追踪。
- 完整 Python 类型推断。
- 跨进程调用链。
- 分布式服务调用链。
- DeepSeek API。
- RAG。
- LangChain Agent。
- LangGraph 工作流。
- AI 风险等级评估。
- 智能测试用例生成。

本期输出的是静态依赖事实和影响范围，不直接生成 AI 风险结论。

## 5. 工程目录规划

复用现有 Phase 05 analyzer 目录。

建议新增：

backend/app/analyzer/dependency/

包含：

- __init__.py
- types.py
- node_builder.py
- edge_builder.py
- module_resolver.py
- import_resolver.py
- call_resolver.py
- inheritance_resolver.py
- graph_builder.py
- graph_query.py
- impact_analyzer.py
- cycle_detector.py
- path_finder.py
- statistics.py
- graph_serializer.py
- exceptions.py

数据库模型：

- dependency_analysis.py
- dependency_node.py
- dependency_edge.py
- impact_result.py

业务服务：

- dependency_service.py
- impact_service.py

API：

- dependencies.py
- impacts.py

前端：

frontend/src/api/dependencies.js

frontend/src/stores/dependencies.js

frontend/src/views/dependencies/DependencyAnalysis.vue

frontend/src/components/dependency/

建议组件：

- DependencyGraph.vue
- DependencyNodeDetail.vue
- DependencyEdgeDetail.vue
- ImpactSummary.vue
- ImpactedSymbolList.vue
- DependencyPath.vue
- CircularDependencyList.vue
- DependencyStatistics.vue

测试：

- test_module_resolver.py
- test_import_resolver.py
- test_call_resolver.py
- test_inheritance_resolver.py
- test_graph_builder.py
- test_graph_query.py
- test_impact_analyzer.py
- test_cycle_detector.py
- test_path_finder.py
- test_dependency_api.py

目录结构允许适配已有工程，不得机械创建无用文件。

## 6. 任务 06.01：依赖分析数据模型

定义统一依赖节点 DependencyNode。

至少包含：

- node_key
- node_type
- name
- qualified_name
- file_path
- module_name
- symbol_key
- commit_sha
- metadata

节点类型：

- module
- class
- function
- method

如果 Phase 05 还提取了其他符号类型，可以预留扩展能力。

定义 DependencyEdge。

至少包含：

- source_node_key
- target_node_key
- edge_type
- resolution_status
- confidence_level
- source_file
- line_number
- evidence
- metadata

边类型：

- IMPORT
- CALL
- INHERIT

关系状态：

- resolved
- candidate
- unresolved
- external

禁止把所有关系都合并成普通依赖边。

不同关系必须保留独立类型。

## 7. 任务 06.02：模块名称解析

实现 module_resolver.py。

根据项目结构解析 Python 文件的模块标识。

例如：

```text
backend/
  app/
    services/
      order.py
    models/
      user.py
```

根据项目源码根目录配置，将文件映射为模块标识。

例如：

app.services.order

要求：

- 支持普通 Python 包。
- 支持 __init__.py。
- 支持 namespace package。
- 支持相对路径。
- 支持相对导入层级。
- 支持多个源码根目录。
- 支持项目内部路径。
- 明确无法解析的模块。
- 避免不同文件映射到同一模块标识。

模块解析必须基于仓库内实际结构和配置。

不得假定所有仓库都使用 src 或 app 作为源码根目录。

对于有歧义的情况，记录候选结果，不得强行确定。

## 8. 任务 06.03：导入关系解析

实现 import_resolver.py。

复用 Phase 05 的 ImportReference。

识别：

```python
import os
import numpy as np

from app.services.order import OrderService
from app.models.user import User

from .utils import validate
from ..models import Product
```

将导入信息分为：

1. 项目内部模块。
2. Python 标准库。
3. 第三方依赖。
4. 无法确定的依赖。

本期重点建立项目内部模块关系。

对于外部包：

- 可以记录外部依赖名称。
- 不强制构建外部包内部依赖图。
- 不得将外部包误判为项目内部模块。

处理：

- import。
- from import。
- alias。
- relative import。
- wildcard import。
- 函数内部导入。
- 条件导入。
- try/except 导入。

通配符导入无法确定具体符号时，保留模块级关系并标记限制。

## 9. 任务 06.04：函数调用关系解析

实现 call_resolver.py。

复用 Phase 05 的 CallReference。

识别：

```python
calculate_total(items)

service.create_order(data)

self.validate(data)

module.utils.process(data)

super().save()
```

优先解析：

- 同一模块内的函数调用。
- 同一类内的方法调用。
- self.method()。
- super().method()。
- 通过明确导入的符号进行调用。
- 模块限定名称调用。

对于对象属性调用：

```python
service.create_order(data)
```

如果无法确定 service 的真实类型，不得仅凭 create_order 名称进行全局匹配。

允许生成候选调用关系，但必须标记 candidate。

对于动态调用：

```python
getattr(service, method_name)()
factory().execute()
```

不得伪造目标节点。

要求：

- 每条调用边保留原始表达式。
- 保留文件路径。
- 保留行号。
- 保留调用方符号。
- 保留解析状态。
- 允许一对多候选关系。
- 不允许将候选关系当作确定关系。

## 10. 任务 06.05：类继承关系解析

实现 inheritance_resolver.py。

复用 Phase 05 的类结构和 bases 信息。

例如：

```python
class BaseService:
    pass

class OrderService(BaseService):
    pass
```

构建：

OrderService --INHERIT--> BaseService

处理：

- 同模块继承。
- 已导入类继承。
- 相对导入类继承。
- 多重继承。
- 外部类继承。
- 无法解析的继承。

不要求本期实现完整 MRO 计算。

不要求动态推断基类。

无法确定基类时记录候选或 unresolved 状态。

## 11. 任务 06.06：NetworkX 图构建

实现 graph_builder.py。

使用 NetworkX MultiDiGraph。

构建流程：

1. 加载 Phase 05 的符号数据。
2. 创建模块节点。
3. 创建类节点。
4. 创建函数节点。
5. 创建方法节点。
6. 建立 IMPORT 边。
7. 建立 CALL 边。
8. 建立 INHERIT 边。
9. 保留节点属性。
10. 保留边属性。
11. 生成图统计信息。

建议图结构：

```text
app.api.orders
       |
       | IMPORT
       v
app.services.orders
       |
       | CALL
       v
OrderService.create_order
       |
       | CALL
       v
calculate_total
```

必须区分模块级依赖和符号级依赖。

节点唯一标识应复用 Phase 05 的 symbol_key 设计。

模块节点使用独立、稳定的 module_key。

不能只使用函数名称作为图节点 ID。

## 12. 任务 06.07：依赖图查询

实现 graph_query.py。

提供以下能力：

- 查询节点。
- 查询节点直接依赖。
- 查询节点直接调用方。
- 查询节点出边。
- 查询节点入边。
- 按关系类型过滤。
- 按文件路径过滤。
- 按符号类型过滤。
- 查询节点邻居。
- 查询节点连接数量。
- 查询指定节点的子图。

所有查询必须支持关系类型过滤。

默认不将 unresolved 关系作为确定依赖展示。

候选关系应单独展示。

## 13. 任务 06.08：直接影响范围分析

实现 impact_analyzer.py。

输入：

- 目标节点。
- 当前依赖图。
- 关系类型过滤条件。

输出直接依赖该节点的调用方或依赖方。

例如：

```text
A 调用 B
C 调用 A

修改 B：

直接影响：
A
```

必须明确图边方向。

建议统一约定：

source -> target 表示 source 依赖或调用 target。

那么目标节点的直接调用方通过 predecessors(target) 获取。

不要混淆 dependencies 和 dependents。

返回：

- target_node。
- direct_impacted_nodes。
- relation_types。
- evidence。
- analysis_warnings。

## 14. 任务 06.09：传递影响范围分析

支持多级依赖传播。

例如：

```text
Controller
    ↓
OrderService
    ↓
OrderRepository
    ↓
DatabaseClient
```

如果 DatabaseClient 发生变化：

可能影响：

- OrderRepository。
- OrderService。
- Controller。

通过反向依赖方向遍历 predecessors。

支持：

- 直接影响范围。
- 二级影响范围。
- 完整可达影响范围。
- 最大传播深度。
- 指定关系类型。
- 排除外部依赖。
- 排除未解析关系。
- 按节点类型过滤。

返回每个受影响节点的：

- node_key。
- node_type。
- qualified_name。
- file_path。
- impact_depth。
- shortest_path。
- relation_types。
- evidence。

如果存在多条路径，可以返回有限数量的代表性路径。

必须限制遍历节点数量和返回结果大小。

## 15. 任务 06.10：依赖路径查询

实现 path_finder.py。

支持：

- 查询两个节点之间是否存在路径。
- 最短依赖路径。
- 指定关系类型的路径。
- 限制最大路径长度。
- 多条路径展示。
- 不存在路径的明确返回。

使用 NetworkX 对应算法。

注意：

MultiDiGraph 的边类型过滤必须正确处理。

不得在大型图中无限枚举所有简单路径。

对多路径查询设置数量和长度限制。

## 16. 任务 06.11：循环依赖检测

实现 cycle_detector.py。

重点识别模块之间的循环导入。

例如：

```text
module_a -> module_b
module_b -> module_c
module_c -> module_a
```

支持：

- 模块级循环依赖。
- 符号级循环调用候选。
- 直接自循环。
- 多节点循环。
- 循环依赖成员展示。
- 循环关系边展示。

模块循环依赖检测必须只使用 IMPORT 边。

函数递归调用不应误判为模块循环导入。

对于大型图使用适合的强连通分量算法。

不得无限枚举所有环路。

## 17. 任务 06.12：Git 变更与依赖图关联

复用 Phase 04、Phase 05 的数据。

输入：

- Git comparison_id。
- AST structure_analysis_id。
- Dependency graph。

根据变更符号和文件路径定位图节点。

支持：

- 新增模块。
- 删除模块。
- 修改模块。
- 新增函数。
- 删除函数。
- 修改函数。
- 新增方法。
- 删除方法。
- 修改方法。
- 修改类继承关系。
- 修改导入关系。
- 修改调用关系。

必须区分：

1. 被直接修改的节点。
2. 直接依赖该节点的节点。
3. 传递影响节点。
4. 候选影响节点。
5. 无法确定影响的节点。

不得将所有可达节点直接认定为真实运行时受影响节点。

使用“静态依赖影响范围”表述分析结果。

## 18. 任务 06.13：影响范围统计

统计：

- total_nodes。
- total_edges。
- module_nodes。
- class_nodes。
- function_nodes。
- method_nodes。
- import_edges。
- call_edges。
- inheritance_edges。
- resolved_edges。
- candidate_edges。
- unresolved_edges。
- external_edges。
- circular_dependency_groups。
- direct_impacted_nodes。
- transitive_impacted_nodes。
- changed_nodes。

所有统计必须从真实图数据计算。

不能使用 Mock 数据冒充真实统计。

## 19. 任务 06.14：数据库设计

新增：

dependency_analyses
dependency_nodes
dependency_edges
impact_results

### dependency_analyses

字段建议：

- id。
- structure_analysis_id。
- comparison_id。
- project_id。
- commit_sha。
- status。
- graph_statistics。
- analysis_options。
- warnings。
- analyzer_version。
- created_at。
- completed_at。

### dependency_nodes

字段建议：

- id。
- dependency_analysis_id。
- node_key。
- node_type。
- name。
- qualified_name。
- file_path。
- module_name。
- symbol_key。
- metadata_json。

### dependency_edges

字段建议：

- id。
- dependency_analysis_id。
- source_node_id。
- target_node_id。
- edge_type。
- resolution_status。
- evidence_json。
- metadata_json。

### impact_results

字段建议：

- id。
- dependency_analysis_id。
- target_node_key。
- impact_type。
- impacted_node_key。
- impact_depth。
- path_json。
- evidence_json。

建立必要索引和唯一约束。

同一次依赖分析中的 node_key 应保持唯一。

不同 Commit 和不同分析版本的数据不得相互覆盖。

允许一个节点存在多个不同类型的边。

复用 SQLAlchemy 和 Alembic。

保留现有数据库数据。

不得删除数据库重建。

NetworkX 图对象可以从数据库节点和边重建，不要求将 Python 对象直接存入 SQLite。

## 20. 任务 06.15：依赖分析服务

实现 dependency_service.py。

流程：

```text
读取 Git 比较记录
    ↓
获取 Phase 05 AST 分析结果
    ↓
创建模块节点
    ↓
创建代码符号节点
    ↓
解析项目内部导入
    ↓
解析函数调用目标
    ↓
解析类继承关系
    ↓
构建 NetworkX MultiDiGraph
    ↓
执行图结构检查
    ↓
检测循环依赖
    ↓
持久化节点和边
    ↓
生成依赖分析统计
```

要求：

- 依赖 Phase 05 已完成的分析结果。
- 不重新解析所有 Python AST。
- 支持指定 Commit。
- 支持历史分析结果查询。
- 支持重复分析。
- 失败时正确回滚事务。
- 支持部分解析成功。
- 支持资源限制。
- 保留分析器版本。

## 21. 任务 06.16：影响分析服务

实现 impact_service.py。

提供：

- analyze_direct_impact()
- analyze_transitive_impact()
- find_dependency_path()
- detect_circular_dependencies()
- analyze_change_impact()

输入必须使用真实存在的 dependency_analysis_id 和 node_key。

分析结果必须与对应 Git comparison 和 AST analysis 关联。

对不存在的节点返回明确错误。

对部分解析成功的图，结果必须附带 warnings。

## 22. 任务 06.17：FastAPI 接口

建议接口：

| 方法 | 路径 | 用途 |
|---|---|---|
| POST | /structure-analyses/{id}/dependency-analyses | 创建依赖分析 |
| GET | /dependency-analyses/{id} | 查询依赖分析 |
| GET | /dependency-analyses/{id}/graph | 获取图数据 |
| GET | /dependency-analyses/{id}/nodes | 查询节点 |
| GET | /dependency-analyses/{id}/edges | 查询边 |
| GET | /dependency-analyses/{id}/statistics | 查询统计 |
| GET | /dependency-analyses/{id}/cycles | 查询循环依赖 |
| GET | /dependency-analyses/{id}/nodes/{node_key}/dependencies | 查询直接依赖 |
| GET | /dependency-analyses/{id}/nodes/{node_key}/dependents | 查询直接调用方 |
| POST | /dependency-analyses/{id}/impact/direct | 直接影响分析 |
| POST | /dependency-analyses/{id}/impact/transitive | 传递影响分析 |
| POST | /dependency-analyses/{id}/paths | 依赖路径查询 |
| GET | /dependency-analyses/{id}/impacts | 查询影响分析历史 |
| DELETE | /dependency-analyses/{id} | 删除依赖分析 |

所有接口遵守现有 API 命名、认证、分页和异常处理规范。

图数据必须支持分页或子图查询。

不能一次性向前端返回无限规模的完整依赖图。

## 23. 任务 06.18：前端 API 与 Pinia

实现：

frontend/src/api/dependencies.js

提供：

- createDependencyAnalysis()
- getDependencyAnalysis()
- getDependencyGraph()
- getDependencyNodes()
- getDependencyEdges()
- getDependencyStatistics()
- getCircularDependencies()
- getDirectDependencies()
- getDependents()
- analyzeDirectImpact()
- analyzeTransitiveImpact()
- findDependencyPath()
- getImpactHistory()

Pinia 管理：

- currentAnalysis。
- graphNodes。
- graphEdges。
- selectedNode。
- selectedEdge。
- statistics。
- circularDependencies。
- impactResults。
- selectedImpact。
- filters。
- loading。
- error。

切换分析记录时清理旧图数据。

避免旧请求覆盖当前图数据。

## 24. 任务 06.19：依赖关系可视化

实现 DependencyGraph.vue。

优先使用 Vue Flow。

如果项目未安装 Vue Flow，可以先评估安装成本，或使用 ECharts graph。

必须复用后端真实图数据。

节点类型：

- Module。
- Class。
- Function。
- Method。

边类型：

- IMPORT。
- CALL。
- INHERIT。

不同类型必须有清晰的视觉区分。

支持：

- 拖动节点。
- 缩放。
- 平移。
- 节点选中。
- 边选中。
- 按关系类型过滤。
- 按节点类型过滤。
- 显示节点详情。
- 显示边证据。
- 展开直接依赖。
- 查看受影响节点。

图规模过大时：

- 默认只展示模块级图。
- 点击模块后展开符号级子图。
- 限制节点数量。
- 支持按文件过滤。
- 避免一次性渲染整个仓库。

候选关系和未解析关系必须与确定关系视觉区分。

## 25. 任务 06.20：影响范围展示

实现 ImpactSummary.vue。

展示：

- 被修改节点。
- 直接影响节点。
- 传递影响节点。
- 影响模块数量。
- 影响函数数量。
- 影响类数量。
- 候选影响数量。
- 未解析关系数量。

实现 ImpactedSymbolList.vue。

每条记录展示：

- 符号名称。
- 文件路径。
- 节点类型。
- 影响深度。
- 依赖路径。
- 关系类型。
- 证据。
- 解析状态。

明确标记：

- Direct Impact。
- Transitive Impact。
- Candidate Impact。
- Unresolved Impact。

不得直接展示 AI 风险等级。

## 26. 任务 06.21：循环依赖展示

实现 CircularDependencyList.vue。

展示：

- 循环依赖组。
- 参与模块。
- 循环关系路径。
- 涉及文件。
- 对应导入语句。
- 代码行号。

区分：

- 已确认的模块循环导入。
- 候选循环关系。

不应把普通函数递归调用混入模块循环导入列表。

## 27. 任务 06.22：Git 变更页面集成

在现有 Git 比较详情页中增加：

- 开始依赖分析。
- 查看已有依赖分析。
- 依赖分析状态。
- 直接影响数量。
- 传递影响数量。
- 循环依赖数量。
- 查看依赖图入口。

允许从 Phase 05 AST 分析页面进入 Phase 06 依赖分析页面。

依赖分析必须绑定原始 comparison_id 和 structure_analysis_id。

禁止使用当前工作区状态替代历史 Commit 数据。

## 28. 任务 06.23：Dashboard 更新

展示真实统计：

- 依赖分析次数。
- 最近依赖分析时间。
- 代码依赖节点数量。
- 代码依赖边数量。
- 循环依赖数量。
- 最近影响分析记录。

没有真实统计接口的指标暂不展示。

不得使用静态数字冒充真实分析数据。

## 29. 任务 06.24：性能与安全

建议配置：

| 环境变量 | 建议默认值 |
|---|---|
| AGENTGUARD_GRAPH_MAX_NODES | 10000 |
| AGENTGUARD_GRAPH_MAX_EDGES | 50000 |
| AGENTGUARD_GRAPH_MAX_DEPTH | 20 |
| AGENTGUARD_GRAPH_MAX_PATHS | 20 |
| AGENTGUARD_GRAPH_MAX_RESPONSE_NODES | 1000 |
| AGENTGUARD_GRAPH_MAX_CONCURRENT | 2 |

以上配置沿用现有环境变量加载机制。

要求：

- 限制节点数量。
- 限制边数量。
- 限制影响传播深度。
- 限制路径查询数量。
- 限制 API 返回规模。
- 避免循环图无限遍历。
- 避免大规模路径枚举。
- 避免不受控图数据序列化。
- 只分析指定 Commit 对应的静态数据。
- 不执行被分析项目代码。
- 不 import 被分析项目模块。

NetworkX 算法执行应避免阻塞异步事件循环。

对大型图使用适当的后台执行或线程池机制。

## 30. 任务 06.25：后端自动化测试

模块解析：

- 普通模块。
- 包模块。
- 相对导入。
- namespace package。
- 多源码根目录。
- 无法解析模块。
- 模块名称冲突。

导入解析：

- 项目内部导入。
- 标准库导入。
- 第三方导入。
- 相对导入。
- alias。
- wildcard。
- 条件导入。
- 循环导入。

调用解析：

- 同模块调用。
- 已导入函数调用。
- self 方法调用。
- super 方法调用。
- 模块限定调用。
- 动态调用。
- 不确定对象调用。
- 同名函数歧义。

继承分析：

- 同模块继承。
- 跨模块继承。
- 多重继承。
- 外部基类。
- 无法解析基类。

NetworkX：

- 节点构建。
- 多类型边。
- 重复边。
- 自循环。
- 多节点循环。
- 多路径。
- 不存在路径。
- 图规模限制。

影响分析：

- 直接影响。
- 二级影响。
- 多级影响。
- 循环图。
- 候选边。
- 未解析边。
- 关系类型过滤。
- 最大传播深度。

数据库：

- 节点保存。
- 边保存。
- 图重建。
- 历史分析查询。
- 分析重复执行。
- 数据隔离。
- 删除级联。

安全：

- 不执行被分析代码。
- 不导入被分析模块。
- 不修改原始 Git 仓库。
- 不接受跨分析记录的 node_key。
- 不暴露内部异常。

执行：

```powershell
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
```

## 31. 任务 06.26：前端测试

至少测试：

- 依赖分析创建。
- 图数据加载。
- 节点展示。
- 边展示。
- 节点类型筛选。
- 关系类型筛选。
- 节点详情。
- 边详情。
- 直接影响展示。
- 传递影响展示。
- 路径查询。
- 循环依赖展示。
- 候选关系展示。
- 未解析关系展示。
- 历史分析查询。
- 大型图加载限制。
- 请求失败处理。

执行：

```powershell
npm run test
npm run build
```

## 32. 任务 06.27：真实端到端联调

创建临时测试 Git 仓库。

构建以下示例：

```python
# utils.py
def calculate_total(price):
    return price * 1.1
```

```python
# repository.py
from utils import calculate_total

def save_order(price):
    return calculate_total(price)
```

```python
# service.py
from repository import save_order

def create_order(price):
    return save_order(price)
```

```python
# controller.py
from service import create_order

def handle_request(price):
    return create_order(price)
```

构建循环导入测试：

```python
# module_a.py
from module_b import process_b

def process_a():
    return process_b()
```

```python
# module_b.py
from module_a import process_a

def process_b():
    return process_a()
```

执行：

1. 注册测试仓库。
2. 创建 Git Commit。
3. 创建代码版本比较。
4. 执行 Phase 05 AST 分析。
5. 创建 Phase 06 依赖分析。
6. 查看模块依赖图。
7. 查看函数调用关系。
8. 查询 create_order 的直接调用方。
9. 查询 calculate_total 的传递影响范围。
10. 查询 controller 到 calculate_total 的依赖路径。
11. 检测 module_a 与 module_b 的循环导入。
12. 验证候选调用关系没有被标记为确定关系。
13. 验证分析结果持久化。
14. 重启后端。
15. 再次查询历史依赖分析结果。

同时验证：

- Git HEAD 不变。
- 工作区不变。
- 暂存区不变。
- 被分析代码未执行。
- 图数据与 AST 数据一致。

真实联调无法完成时必须标记 BLOCKED 或 NOT RUN。

不得用 Mock 测试代替真实联调。

## 33. 任务 06.28：开发文档

新增：

docs/architecture/dependency-analysis-design.md

包括：

- 依赖分析总体架构。
- 模块解析策略。
- 导入解析策略。
- 调用关系解析策略。
- 继承关系解析策略。
- NetworkX 图结构设计。
- 节点模型。
- 边模型。
- 边方向约定。
- 直接影响算法。
- 传递影响算法。
- 最短路径查询。
- 循环依赖检测。
- Git 变更与依赖图关联。
- 数据库结构。
- API 设计。
- 性能限制。
- 安全策略。
- 静态分析不确定性。

更新：

- README.md
- docs/architecture/database-design.md

## 34. 验收标准

| 编号 | 验收项目 |
|---|---|
| AC-01 | 检查 Phase 01～05 实际成果 |
| AC-02 | 复用 Phase 05 AST 数据 |
| AC-03 | 模块名称解析正确 |
| AC-04 | 普通导入解析正确 |
| AC-05 | 相对导入解析正确 |
| AC-06 | 内部与外部依赖区分正确 |
| AC-07 | 函数调用关系提取正确 |
| AC-08 | 同模块调用解析正确 |
| AC-09 | 跨模块调用解析正确 |
| AC-10 | 动态调用标记不确定 |
| AC-11 | 类继承关系解析正确 |
| AC-12 | 多重继承处理正确 |
| AC-13 | NetworkX MultiDiGraph 构建成功 |
| AC-14 | 节点唯一标识正确 |
| AC-15 | 边类型区分正确 |
| AC-16 | 节点属性完整 |
| AC-17 | 边证据完整 |
| AC-18 | 直接依赖查询正确 |
| AC-19 | 直接调用方查询正确 |
| AC-20 | 直接影响分析正确 |
| AC-21 | 传递影响分析正确 |
| AC-22 | 影响深度正确 |
| AC-23 | 依赖路径查询正确 |
| AC-24 | 最短路径查询正确 |
| AC-25 | 模块循环依赖检测正确 |
| AC-26 | 函数递归未误判为模块循环导入 |
| AC-27 | Git 变更节点映射正确 |
| AC-28 | 影响范围区分直接与传递 |
| AC-29 | 候选关系与确定关系区分 |
| AC-30 | 未解析关系正确记录 |
| AC-31 | 依赖统计真实准确 |
| AC-32 | 数据库迁移成功 |
| AC-33 | 图数据持久化成功 |
| AC-34 | 图数据可以重建 |
| AC-35 | 依赖分析 API 正常 |
| AC-36 | 影响分析 API 正常 |
| AC-37 | 前端依赖图正常展示 |
| AC-38 | 节点详情正常展示 |
| AC-39 | 边详情正常展示 |
| AC-40 | 影响范围正常展示 |
| AC-41 | 循环依赖正常展示 |
| AC-42 | Git 页面集成成功 |
| AC-43 | Dashboard 统计真实 |
| AC-44 | 图规模限制生效 |
| AC-45 | 路径查询限制生效 |
| AC-46 | 不执行目标代码 |
| AC-47 | 不修改 Git 仓库 |
| AC-48 | 后端测试通过 |
| AC-49 | Ruff 检查通过 |
| AC-50 | 前端测试通过 |
| AC-51 | 前端构建通过 |
| AC-52 | 真实端到端联调通过 |
| AC-53 | 文档更新完成 |
| AC-54 | Phase 06 总结生成 |

验收状态统一：

- PASS
- FAIL
- BLOCKED
- NOT RUN

每项记录实际验证依据。

## 35. 禁止事项

- 禁止创建 .env 文件。
- 禁止修改 Windows 系统环境变量。
- 禁止重新开发 Phase 05 AST。
- 禁止重新开发 Phase 04 Git Diff。
- 禁止执行被分析项目代码。
- 禁止 import 被分析项目模块。
- 禁止修改原始 Git 工作区。
- 禁止将动态调用伪装成确定关系。
- 禁止将候选关系作为真实依赖。
- 禁止将外部依赖误判为项目内部依赖。
- 禁止无限枚举所有路径。
- 禁止无限枚举所有环路。
- 禁止伪造影响范围。
- 禁止伪造测试结果。
- 禁止删除现有数据库。
- 禁止提前引入 LangChain。
- 禁止提前引入 LangGraph。
- 禁止提前接入 DeepSeek。
- 禁止提前进行 AI 风险判断。
- 禁止擅自 Git Commit 或 Push。

## 36. 最终交付

生成：

docs/acceptance/Phase-06-summary.md

必须包含：

1. 前五期检查结果。
2. 实际完成的依赖分析功能。
3. 新增及修改文件清单。
4. NetworkX 图结构设计。
5. 模块解析机制。
6. 导入解析机制。
7. 函数调用解析机制。
8. 类继承解析机制。
9. 直接影响分析机制。
10. 传递影响分析机制。
11. 循环依赖检测机制。
12. 依赖路径查询机制。
13. 数据库迁移情况。
14. API 接口清单。
15. 前端功能。
16. 性能和安全限制。
17. 后端测试结果。
18. 前端测试结果。
19. Ruff 检查结果。
20. 前端构建结果。
21. 真实端到端联调结果。
22. AC-01 至 AC-54 验收结果。
23. 已知问题和技术限制。
24. 下一阶段建议。

所有测试结果必须来自实际执行。

本期完成后停止开发，等待用户确认。

## 37. Codex 最终执行指令

请仔细阅读本开发文档和前五期全部开发成果。

优先检查 Phase 05 的 AST 输出结构，确保本期直接复用已有符号、导入、调用和类继承信息。

按照以下顺序开发：

1. 检查已有工程。
2. 设计依赖节点和边模型。
3. 实现模块名称解析。
4. 实现导入关系解析。
5. 实现函数调用关系解析。
6. 实现类继承关系解析。
7. 实现 NetworkX MultiDiGraph。
8. 实现依赖图查询。
9. 实现直接影响分析。
10. 实现传递影响分析。
11. 实现路径查询。
12. 实现循环依赖检测。
13. 实现 Git 变更与依赖图关联。
14. 实现数据库模型和迁移。
15. 实现依赖分析服务。
16. 实现影响分析服务。
17. 实现 FastAPI API。
18. 实现前端 API 和 Pinia。
19. 实现依赖关系可视化。
20. 实现影响范围展示。
21. 实现循环依赖展示。
22. 集成 Git 变更详情页面。
23. 更新 Dashboard。
24. 完成后端测试。
25. 完成前端测试。
26. 执行 Ruff 检查。
27. 执行前端构建。
28. 完成真实端到端联调。
29. 更新开发文档。
30. 完成全部验收。
31. 生成 Phase-06-summary.md。

最终交付一个能够基于 Git 历史版本和 AST 分析结果，构建 Python 项目依赖图、分析函数调用关系、识别循环依赖，并计算代码变更直接及传递影响范围的完整模块。

完成 Phase 06 后停止开发，不得提前进入 Phase 07。