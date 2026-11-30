# AgentGuard V1.0 — Phase 05 AST 代码结构分析开发任务书

## 1. 任务基本信息

| 项目 | 内容 |
|---|---|
| 项目名称 | AgentGuard |
| 开发阶段 | Phase 05 |
| 任务名称 | AST 代码结构分析 |
| 前置阶段 | Phase 01～04 |
| 开发类型 | 静态代码分析与前后端全栈开发 |
| 开发环境 | Windows |
| 核心技术 | Python AST、GitPython、FastAPI、SQLAlchemy、Vue 3 |
| 后续关联 | NetworkX、LangChain Tools、Code Analyzer Agent、Dependency Agent |

## 2. 开发前置要求

开发前必须阅读：

- AGENTS.md
- README.md
- docs/development/Phase-01.md 至 Phase-04.md
- docs/acceptance/Phase-01-summary.md 至 Phase-04-summary.md
- docs/architecture/database-design.md
- docs/architecture/git-analysis-design.md

如果部分文档不存在，应记录实际情况，并检查对应代码。

重点检查：

- Project 数据模型。
- Commit 数据模型。
- ChangeComparison 数据模型。
- ChangeFile 数据模型。
- Git 仓库访问工具。
- Git Diff 工具。
- Diff Hunk 解析器。
- Git 比较业务服务。
- 数据库迁移机制。
- 代码变更详情页面。
- 已有前后端测试。

复用现有工程结构和基础设施。

不得重复实现已经存在的 Git 分析能力。

所有外部配置通过 Windows 系统环境变量提供。

禁止创建或使用任何 .env 配置文件。

本期只执行 Phase 05，不得提前进入 Phase 06。

直接操作当前项目，完成实际开发、测试和验收，不要仅输出代码示例。

## 3. 本期开发目标

1. 建立统一静态代码分析模块。
2. 实现 Git 历史版本源代码读取。
3. 实现 Python AST 解析。
4. 实现模块级结构提取。
5. 实现函数结构提取。
6. 实现类结构提取。
7. 实现方法结构提取。
8. 实现异步函数识别。
9. 实现函数签名提取。
10. 实现导入关系提取。
11. 实现函数调用信息提取。
12. 实现装饰器及继承关系提取。
13. 实现代码符号唯一标识。
14. 实现新旧版本 AST 比较。
15. 实现函数级变更识别。
16. 实现类级变更识别。
17. 实现方法级变更识别。
18. 实现模块级变更识别。
19. 实现 Git Diff 与 AST 变更关联。
20. 实现结构化分析结果持久化。
21. 实现代码结构分析 API。
22. 实现前端代码结构展示。
23. 实现符号级变更详情展示。
24. 为后续依赖分析提供结构化数据。
25. 为后续 Agent Tools 提供独立分析能力。

## 4. 本期开发范围

### 4.1 必须实现

- Python AST 静态分析。
- 历史版本源代码读取。
- 代码符号提取。
- 函数签名分析。
- 导入信息提取。
- 调用表达式提取。
- 类继承信息提取。
- 新旧版本结构比较。
- 文件与符号变更关联。
- 数据库持久化。
- REST API。
- 前端结构分析页面。
- 自动化测试。

### 4.2 不在本期实现

- NetworkX 依赖图构建。
- 跨文件完整调用链解析。
- 传递依赖影响范围计算。
- RAG 知识库。
- ChromaDB。
- DeepSeek API。
- LangChain。
- LangGraph。
- 多 Agent 工作流。
- AI 风险等级判断。
- 智能测试生成。
- 自动化测试执行业务。

本期只提取和比较客观代码结构信息。

不得将 AST 静态分析结果直接描述为已经确认的运行时风险。

## 5. 本期技术栈

| 技术 | 用途 |
|---|---|
| Python ast | Python 抽象语法树解析 |
| ast.NodeVisitor | AST 节点遍历 |
| ast.dump | AST 结构比较 |
| ast.get_source_segment | 源代码片段提取 |
| tokenize | Python 源代码编码识别 |
| hashlib | 结构指纹计算 |
| dataclasses | 内部结构化数据 |
| Pydantic | 输入输出校验 |
| GitPython | 历史版本源代码读取 |
| FastAPI | REST API |
| SQLAlchemy | ORM |
| SQLite | 分析结果存储 |
| Alembic | 数据库迁移 |
| Vue 3 | 前端展示 |
| Element Plus | UI 组件 |
| Pinia | 状态管理 |
| pytest | 后端测试 |
| Ruff | 代码质量检查 |

优先使用 Python 标准库。

本期默认不引入 Tree-sitter。

保留多语言分析器扩展接口，但只要求 Python 分析器完整实现。

不得将 Java、JavaScript、TypeScript 等尚未实现的语言标记为已支持。

## 6. 目标工程结构

```text
AgentGuard/
├── backend/
│   ├── app/
│   │   ├── analyzer/
│   │   │   ├── __init__.py
│   │   │   ├── base.py
│   │   │   ├── registry.py
│   │   │   ├── types.py
│   │   │   ├── source_loader.py
│   │   │   ├── python/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── parser.py
│   │   │   │   ├── visitor.py
│   │   │   │   ├── symbols.py
│   │   │   │   ├── imports.py
│   │   │   │   ├── calls.py
│   │   │   │   └── signatures.py
│   │   │   ├── fingerprint.py
│   │   │   ├── comparator.py
│   │   │   ├── change_mapper.py
│   │   │   └── exceptions.py
│   │   ├── api/
│   │   │   └── structures.py
│   │   ├── models/
│   │   │   ├── structure_analysis.py
│   │   │   ├── code_symbol.py
│   │   │   └── symbol_change.py
│   │   ├── schemas/
│   │   │   └── structure.py
│   │   ├── repositories/
│   │   │   └── structure_repository.py
│   │   └── services/
│   │       └── structure_service.py
│   ├── alembic/
│   │   └── versions/
│   └── tests/
│       ├── test_source_loader.py
│       ├── test_python_parser.py
│       ├── test_symbol_extractor.py
│       ├── test_import_extractor.py
│       ├── test_call_extractor.py
│       ├── test_symbol_comparator.py
│       ├── test_change_mapper.py
│       └── test_structure_api.py
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   │   └── structures.js
│   │   ├── stores/
│   │   │   └── structures.js
│   │   ├── components/
│   │   │   └── structure/
│   │   │       ├── SymbolTree.vue
│   │   │       ├── SymbolDetail.vue
│   │   │       ├── SymbolChangeList.vue
│   │   │       ├── SignatureComparison.vue
│   │   │       └── StructureStatistics.vue
│   │   └── views/
│   │       └── structures/
│   │           └── StructureAnalysis.vue
│   └── tests/
└── docs/
    ├── architecture/
    │   ├── database-design.md
    │   └── static-analysis-design.md
    └── acceptance/
        └── Phase-05-summary.md
```

允许根据现有工程合理调整文件名称。

不得为了满足目录树创建无实际用途的空模块。

## 7. 任务 05.01：静态分析器基础架构

建立独立 analyzer 模块。

设计原则：

- 不依赖 FastAPI 请求对象。
- 不依赖前端状态。
- 不直接操作数据库。
- 不依赖 LangChain。
- 不依赖大模型。
- 支持独立调用。
- 支持独立测试。
- 返回结构化分析结果。

建议定义统一分析器接口：

```python
class BaseAnalyzer:
    def supports(self, file_path):
        raise NotImplementedError

    def analyze(self, source_code, file_path):
        raise NotImplementedError
```

实际实现可采用 ABC、Protocol 或其他适合现有项目的方式。

建立 AnalyzerRegistry，根据文件语言或扩展名选择分析器。

本期支持：

- .py
- .pyi

其他文件类型应明确返回 unsupported 状态。

不得将不支持的文件标记为分析成功。

## 8. 任务 05.02：Git 历史版本源代码读取

文件：

backend/app/analyzer/source_loader.py

复用 Phase 04 Git 工具。

根据以下信息读取源代码：

- project_id 对应仓库。
- Commit SHA。
- 仓库相对文件路径。
- Blob SHA。

必须从指定 Commit 对应的 Git 对象读取文件内容。

禁止：

- checkout 到历史版本。
- 切换 Git 分支。
- 修改工作区。
- 修改暂存区。
- 将当前工作区文件冒充历史版本。
- 直接执行被分析代码。

支持：

- Base Commit 文件读取。
- Target Commit 文件读取。
- 新增文件。
- 删除文件。
- 重命名文件。
- 初始提交。
- 中文文件路径。
- 包含空格的路径。
- CRLF 和 LF。
- UTF-8 BOM。
- Python 编码声明。

使用 tokenize.detect_encoding 或等效可靠方式处理 Python 源代码编码。

读取前检查 Git 对象类型和文件大小。

不得将子模块、符号链接或二进制对象直接当作 Python 源代码解析。

无法解码时返回明确错误，不得静默替换字符后声称分析完全准确。

## 9. 任务 05.03：Python AST 解析器

文件：

backend/app/analyzer/python/parser.py

使用 Python 标准库 ast.parse。

建议提供：

```python
parse_python_source(source_code, file_path)
```

返回：

- AST 根节点或内部解析对象。
- 文件路径。
- 解析状态。
- 解析错误。
- Python 解析器版本。
- 分析警告。

至少处理：

- 正常 Python 文件。
- 空文件。
- 仅包含注释的文件。
- SyntaxError。
- 编码异常。
- 不受当前 Python 版本支持的语法。
- AST 深度过大。
- 文件大小超限。

禁止使用：

- eval。
- exec。
- importlib 加载目标模块。
- 直接 import 被分析项目。
- 运行目标项目的 Python 文件。

AST 分析必须保持静态、只读。

## 10. 任务 05.04：代码符号提取

文件：

backend/app/analyzer/python/visitor.py

使用 ast.NodeVisitor 或等效的显式 AST 遍历方式。

提取以下符号：

| 符号类型 | 说明 |
|---|---|
| module | Python 模块 |
| function | 普通函数 |
| async_function | 异步函数 |
| class | 类 |
| method | 类方法或实例方法定义 |
| async_method | 异步方法 |
| nested_function | 嵌套函数 |
| variable | 模块级变量 |
| class_attribute | 类属性 |

支持：

- 顶层函数。
- 嵌套函数。
- 普通类。
- 嵌套类。
- 类中的普通方法。
- 异步方法。
- 构造函数。
- 静态方法。
- 类方法。
- property 方法。
- 模块级变量。
- 类型注解变量。
- 多目标赋值。

staticmethod、classmethod、property 等类别应基于实际可识别的装饰器语法。

如果装饰器存在别名或动态行为，应保留原始信息并标记无法确定的情况。

本期不要求完整推断所有运行时对象类型。

## 11. 任务 05.05：代码符号数据结构

定义 CodeSymbol 结构。

至少包含：

| 字段 | 说明 |
|---|---|
| symbol_key | 版本间匹配使用的逻辑标识 |
| name | 符号名称 |
| qualified_name | 限定名称 |
| symbol_type | 符号类型 |
| file_path | 仓库相对路径 |
| module_name | 模块名称 |
| parent_symbol_key | 父级符号标识 |
| start_line | 起始行号 |
| end_line | 结束行号 |
| start_column | 起始列号 |
| end_column | 结束列号 |
| signature | 签名信息 |
| decorators | 装饰器信息 |
| docstring | 文档字符串 |
| bases | 类继承信息 |
| is_async | 是否为异步定义 |
| structure_hash | AST 结构指纹 |
| signature_hash | 签名指纹 |
| body_hash | 函数体或类体指纹 |

示例：

```json
{
  "name": "create_order",
  "qualified_name": "OrderService.create_order",
  "symbol_type": "method",
  "file_path": "services/order.py",
  "start_line": 15,
  "end_line": 42,
  "is_async": false
}
```

以上为结构示例，不代表实际分析结果。

模块名称应根据仓库结构和明确的源码根目录规则生成。

无法确定真实 Python 导入路径时，保留文件级模块标识并记录不确定性。

## 12. 任务 05.06：符号唯一标识设计

必须区分：

1. 版本间逻辑符号标识。
2. 某个 Commit 中的具体符号实例。

逻辑符号标识建议由以下信息组成：

- 仓库相对路径。
- 限定名称。
- 符号类别。
- 必要的同名定义区分信息。

具体符号实例还应包含：

- project_id。
- Commit SHA。
- 逻辑符号标识。

不得只使用函数名称作为唯一标识。

例如：

```text
services/order.py::OrderService.create_order
services/user.py::UserService.create_order
```

同一文件中存在重复定义、条件定义或重载声明时，必须避免标识冲突。

不得将行号作为唯一的跨版本匹配依据，因为代码移动可能改变行号而不改变代码结构。

## 13. 任务 05.07：函数签名提取

文件：

backend/app/analyzer/python/signatures.py

提取：

- 函数名称。
- 参数名称。
- 参数顺序。
- 参数类别。
- 默认值表达式。
- 参数类型注解。
- 返回值类型注解。
- 是否为异步函数。
- 装饰器。
- 类型参数（当前 Python 版本支持时）。

支持以下参数类别：

- positional_only。
- positional_or_keyword。
- var_positional。
- keyword_only。
- var_keyword。

正确识别：

```python
def process(
    value: int,
    /,
    count: int = 1,
    *args,
    enabled: bool = True,
    **kwargs
) -> str:
    ...
```

默认值和类型注解只提取其静态表达式。

禁止求值。

签名比较至少识别：

- 新增参数。
- 删除参数。
- 参数重命名候选。
- 参数顺序变化。
- 参数类别变化。
- 默认值变化。
- 类型注解变化。
- 返回值注解变化。
- 同步与异步定义变化。

参数重命名无法可靠确定时，应分别记录新增和删除，不得强行认定为重命名。

## 14. 任务 05.08：类结构分析

提取：

- 类名称。
- 限定名称。
- 基类表达式。
- 类装饰器。
- 类属性。
- 类方法。
- 实例方法。
- 静态方法。
- 异步方法。
- 构造函数。
- 嵌套类。
- 类定义起止行号。

支持：

```python
class OrderService(BaseService):
    timeout = 30

    def create_order(self, data):
        ...

    @staticmethod
    def validate(data):
        ...
```

继承关系只记录静态基类表达式。

例如 BaseService、module.BaseService。

本期不要求解析完整继承链。

类结构变化至少包括：

- 新增方法。
- 删除方法。
- 修改方法。
- 基类表达式变化。
- 类属性变化。
- 装饰器变化。
- 类体变化。

类级汇总与方法级明细必须区分，避免将同一次修改误算为多个独立风险。

## 15. 任务 05.09：导入关系提取

文件：

backend/app/analyzer/python/imports.py

提取：

```python
import os
import numpy as np
from services.order import OrderService
from .utils import validate
from ..models import User
from package import *
```

ImportReference 至少包含：

- source_file。
- source_symbol_key。
- import_type。
- module。
- imported_name。
- alias。
- relative_level。
- line_number。
- is_wildcard。
- scope。
- resolution_status。

正确处理：

- 普通 import。
- from import。
- import alias。
- 相对导入。
- 多名称导入。
- 通配符导入。
- 函数内部导入。
- 条件导入。
- try/except 中的导入。

本期只提取导入事实。

跨模块目标解析主要在 Phase 06 实现。

不得将尚未解析的导入关系伪装为已经确认的项目内部依赖。

## 16. 任务 05.10：函数调用信息提取

文件：

backend/app/analyzer/python/calls.py

通过 ast.Call 提取调用表达式。

支持识别：

```python
calculate_total(items)
service.create_order(data)
self.validate(data)
module.utils.process(data)
super().save()
factory().execute()
```

CallReference 至少包含：

- source_file。
- caller_symbol_key。
- callee_expression。
- callee_name。
- call_type。
- line_number。
- column_number。
- positional_argument_count。
- keyword_argument_names。
- has_star_args。
- has_star_kwargs。
- resolution_status。

调用类别建议：

- direct。
- attribute。
- dynamic。
- unknown。

对于 self.method()、对象方法调用、动态属性调用等情况，不得仅凭名称断言真实调用目标。

默认使用 unresolved 或 candidate 等明确状态。

本期只提取调用点，不建立完整调用图。

不得执行代码验证调用目标。

## 17. 任务 05.11：AST 结构指纹

文件：

backend/app/analyzer/fingerprint.py

使用 ast.dump、hashlib 等实现结构指纹。

至少生成：

- structure_hash。
- signature_hash。
- body_hash。
- decorators_hash。

要求：

- 相同 AST 结构生成稳定指纹。
- 忽略不影响 AST 结构的行号和列号变化。
- 普通空格和格式变化不应导致语义结构变更。
- 保留运算符、常量、表达式等实际结构变化。
- 明确文档字符串和类型注释是否纳入指纹。
- 记录指纹算法版本和 Python AST 版本。

建议使用 SHA-256。

注意：AST 结构相同不代表运行时行为必然相同。

不得将结构指纹描述为完整语义等价证明。

## 18. 任务 05.12：新旧版本 AST 比较

文件：

backend/app/analyzer/comparator.py

输入：

- Base 文件结构分析结果。
- Target 文件结构分析结果。
- Git 文件变更元数据。

输出结构化 SymbolChange。

变更类型：

| 类型 | 含义 |
|---|---|
| added | 新增符号 |
| deleted | 删除符号 |
| modified | 符号结构发生变化 |
| unchanged | 未发生结构变化 |
| moved | 符号位置变化 |
| renamed | 有充分匹配依据的重命名 |
| unknown | 无法可靠判断 |

优先根据稳定逻辑标识进行匹配。

对于 Git 已确认的文件重命名，使用 old_path 与 new_path 建立对应关系。

对函数重命名或跨文件移动：

- 可以使用结构指纹和上下文进行候选匹配。
- 必须保留匹配依据。
- 存在歧义时不得强制匹配。
- 无法确认时分别记录新增和删除。
- 不得将启发式匹配当作确定事实。

新增文件只分析目标版本。

删除文件只分析基准版本。

任一版本解析失败时，不能简单将该版本所有符号判定为删除或新增。

应返回 partial 或 unknown 状态。

## 19. 任务 05.13：符号变更详细信息

定义 SymbolChange 数据结构。

至少包含：

- change_type。
- symbol_type。
- old_symbol。
- new_symbol。
- signature_changed。
- body_changed。
- decorators_changed。
- inheritance_changed。
- docstring_changed。
- location_changed。
- added_parameters。
- removed_parameters。
- modified_parameters。
- added_imports。
- removed_imports。
- added_calls。
- removed_calls。
- matching_method。
- matching_confidence。
- evidence。
- warnings。

示例：

```json
{
  "symbol_type": "function",
  "qualified_name": "calculate_total",
  "change_type": "modified",
  "signature_changed": true,
  "body_changed": true,
  "added_parameters": ["discount"],
  "removed_parameters": [],
  "matching_method": "qualified_name",
  "warnings": []
}
```

matching_confidence 应采用可解释的确定匹配、候选匹配或未知等级。

不得生成未经校准的虚假概率。

本期不生成 Critical、High、Medium、Low 风险等级。

风险评估由后续 Phase 10 实现。

## 20. 任务 05.14：Git Diff 与 AST 变更关联

文件：

backend/app/analyzer/change_mapper.py

复用 Phase 04 Diff Hunk 数据。

建立：

```text
Git 文件变更
    ↓
新增行 / 删除行
    ↓
对应版本 AST 行号范围
    ↓
受变更影响的代码符号
```

要求：

- 删除行映射到 Base AST。
- 新增行映射到 Target AST。
- 不混用新旧版本行号。
- 支持多 Hunk。
- 支持嵌套函数。
- 支持类及方法。
- 支持装饰器变化。
- 支持模块级导入变化。
- 支持模块级变量变化。
- 支持注释变化。

对于嵌套结构，优先定位最具体的所属符号，同时保留父级上下文。

Git Diff 截断时，应根据完整历史源代码执行 AST 比较，并标记行级证据可能不完整。

纯注释和格式变化可能不会改变 AST。

此类情况应标记为无 AST 结构变化或文本级变化，不得误判为分析失败。

## 21. 任务 05.15：分析状态设计

文件级分析状态：

| 状态 | 含义 |
|---|---|
| completed | 已完成支持范围内的分析 |
| partial | 部分分析成功 |
| unsupported | 文件语言或类型不支持 |
| skipped | 因资源限制或策略跳过 |
| failed | 解析或读取失败 |

整体分析状态：

- running。
- completed。
- partial。
- failed。

要求：

- 不支持的文件必须计入覆盖范围统计。
- 单个文件解析失败不应导致其他正常文件无法分析。
- 不完整结果必须明确标记。
- 无法判断的结构变化不能伪造。
- 分析成功仅表示静态分析流程完成，不表示代码不存在风险。

## 22. 任务 05.16：数据库模型

新增：

- structure_analyses。
- code_symbols。
- symbol_changes。

更新 docs/architecture/database-design.md。

### structure_analyses

用于记录一次 AST 结构分析。

建议字段：

- id。
- comparison_id。
- status。
- analyzer_version。
- parser_version。
- analysis_options。
- statistics。
- file_results。
- warnings。
- created_at。
- completed_at。

### code_symbols

用于保存指定版本的代码符号。

建议字段：

- id。
- project_id。
- commit_sha。
- file_path。
- symbol_key。
- qualified_name。
- symbol_type。
- parent_symbol_key。
- start_line。
- end_line。
- signature。
- decorators。
- bases。
- docstring。
- structure_hash。
- signature_hash。
- body_hash。
- metadata_json。
- analyzer_version。
- created_at。

根据实际分析器版本建立合理唯一约束。

避免不同版本分析算法产生的结果互相覆盖。

### symbol_changes

用于保存新旧版本的符号比较结果。

建议字段：

- id。
- structure_analysis_id。
- change_file_id。
- old_symbol_id。
- new_symbol_id。
- change_type。
- change_details。
- matching_method。
- evidence。
- warnings。
- created_at。

新增或删除符号时，允许对应旧符号或新符号外键为空。

导入信息和调用点信息必须持久化，可采用结构化 JSON 或合理的关联数据表。

本期不创建 NetworkX 依赖边数据表。

下一期根据实际依赖分析需要进行设计。

## 23. 任务 05.17：数据库迁移

复用 Alembic。

新增本期迁移脚本。

要求：

- 保留 Phase 03 和 Phase 04 已有数据。
- 建立合理外键。
- 建立必要索引。
- 保证分析记录与符号变更关联正确。
- 明确共享代码符号的删除策略。
- 删除比较记录时正确处理关联结构分析。
- 不误删其他分析仍在引用的符号。
- 不删除正式数据库。
- 不通过重建数据库绕过迁移。

执行：

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic current
```

记录实际迁移结果。

## 24. 任务 05.18：代码结构分析服务

文件：

backend/app/services/structure_service.py

实现完整流程：

```text
读取 Git 比较记录
    ↓
读取变更文件列表
    ↓
判断文件语言及类型
    ↓
读取 Base / Target Git Blob
    ↓
解析 Python AST
    ↓
提取代码符号
    ↓
提取导入和调用信息
    ↓
计算结构指纹
    ↓
比较新旧版本结构
    ↓
关联 Git Diff 行级证据
    ↓
生成分析统计
    ↓
保存结构分析结果
```

要求：

- 复用 Phase 04 确定的 Commit SHA。
- 不使用当前 HEAD 替换历史分析版本。
- 支持重复执行分析。
- 保留每次分析所使用的算法版本。
- 防止重复提交。
- 正确处理数据库事务。
- 支持部分分析成功。
- 支持历史分析结果查询。
- 对大型分析操作实施资源限制。

本期暂不实现完整统一任务调度系统。

不得直接在异步事件循环中执行耗时 AST 分析。

## 25. 任务 05.19：分析资源限制

复用现有系统配置机制。

建议新增：

| 环境变量 | 建议默认值 |
|---|---|
| AGENTGUARD_AST_MAX_FILE_BYTES | 1048576 |
| AGENTGUARD_AST_MAX_FILES | 500 |
| AGENTGUARD_AST_MAX_NODES | 100000 |
| AGENTGUARD_AST_MAX_DEPTH | 200 |
| AGENTGUARD_AST_TIMEOUT_SECONDS | 30 |
| AGENTGUARD_AST_MAX_CONCURRENT | 2 |

以上为初始建议值，允许根据实际测试调整。

要求：

- 在读取源代码前检查文件大小。
- 限制 AST 节点数量。
- 限制 AST 遍历深度。
- 限制同时分析数量。
- 限制分析输出大小。
- 防止大型代码文件耗尽内存。
- 超限文件明确标记 skipped。
- 记录实际分析覆盖范围。

对于需要强制终止的解析超时，应采用可终止的独立进程或其他有效机制。

不得仅使用无法停止实际计算的线程等待超时，并声称已经终止解析。

AST 解析隔离进程不等于能够安全执行任意项目代码的沙箱。

本期仍禁止执行被分析项目代码。

## 26. 任务 05.20：代码结构分析 API

文件：

backend/app/api/structures.py

复用已有 API 前缀。

建议接口：

| 方法 | 路径 | 用途 |
|---|---|---|
| POST | /comparisons/{id}/structure-analyses | 创建结构分析 |
| GET | /comparisons/{id}/structure-analyses | 查询分析历史 |
| GET | /structure-analyses/{id} | 分析详情 |
| GET | /structure-analyses/{id}/files | 文件分析结果 |
| GET | /structure-analyses/{id}/symbols | 符号列表 |
| GET | /structure-analyses/{id}/changes | 符号变更列表 |
| GET | /structure-analyses/{id}/changes/{change_id} | 符号变更详情 |
| GET | /structure-analyses/{id}/imports | 导入信息 |
| GET | /structure-analyses/{id}/calls | 调用点信息 |
| DELETE | /structure-analyses/{id} | 删除分析记录 |

所有接口必须与现有工程规范一致。

符号及调用信息列表支持合理分页。

不得一次性返回整个仓库的所有 AST 节点。

校验分析记录、文件记录、符号记录之间的所属关系。

## 27. 任务 05.21：结构分析统计

统计结果至少包含：

- total_changed_files。
- supported_files。
- analyzed_files。
- partial_files。
- unsupported_files。
- skipped_files。
- failed_files。
- added_functions。
- deleted_functions。
- modified_functions。
- added_classes。
- deleted_classes。
- modified_classes。
- added_methods。
- deleted_methods。
- modified_methods。
- signature_changed_symbols。
- added_imports。
- removed_imports。
- added_calls。
- removed_calls。

明确函数与方法的分类统计口径。

明确类级汇总与方法级明细之间的关系。

统计结果必须来自实际分析数据。

不得使用模拟数据冒充真实结果。

## 28. 任务 05.22：业务异常处理

复用统一异常处理机制。

建议错误码：

| 错误码 | 含义 |
|---|---|
| COMPARISON_NOT_FOUND | Git 比较记录不存在 |
| STRUCTURE_ANALYSIS_NOT_FOUND | 结构分析记录不存在 |
| SYMBOL_NOT_FOUND | 代码符号不存在 |
| SYMBOL_CHANGE_NOT_FOUND | 符号变更记录不存在 |
| SOURCE_BLOB_NOT_FOUND | 历史源代码对象不存在 |
| SOURCE_DECODE_FAILED | 源代码解码失败 |
| UNSUPPORTED_LANGUAGE | 不支持的语言 |
| AST_PARSE_FAILED | AST 解析失败 |
| AST_LIMIT_EXCEEDED | 超过分析限制 |
| AST_ANALYSIS_TIMEOUT | 分析超时 |
| ANALYSIS_BUSY | 分析资源繁忙 |

单个文件的解析错误优先记录在文件分析结果中。

不得因某个不支持的文件导致整个比较结果无法查看。

不得暴露内部异常堆栈或敏感系统信息。

## 29. 任务 05.23：前端 API 封装

新增：

frontend/src/api/structures.js

至少提供：

- createStructureAnalysis()
- getStructureAnalyses()
- getStructureAnalysis()
- getAnalyzedFiles()
- getSymbols()
- getSymbolChanges()
- getSymbolChangeDetail()
- getImports()
- getCalls()
- deleteStructureAnalysis()

复用已有 Axios 实例。

为结构分析操作设置合理的请求超时。

禁止自动重复提交分析请求。

## 30. 任务 05.24：Pinia 状态管理

文件：

frontend/src/stores/structures.js

管理：

- currentComparison。
- currentAnalysis。
- analyzedFiles。
- selectedFile。
- symbols。
- symbolChanges。
- selectedSymbolChange。
- imports。
- calls。
- statistics。
- warnings。
- loading。
- error。

要求：

- 切换比较记录时清理旧状态。
- 切换文件时按需读取符号信息。
- 防止旧请求覆盖新请求。
- 防止重复提交。
- 正确处理部分分析成功。
- 正确处理不支持语言。
- 不将完整源代码和 AST 长期保存至 localStorage。

## 31. 任务 05.25：代码结构分析页面

文件：

frontend/src/views/structures/StructureAnalysis.vue

建议路由：

/structures/:analysisId

页面包含：

### 顶部信息

- 项目名称。
- Base Commit。
- Target Commit。
- 分析状态。
- 分析时间。
- 分析器版本。
- 返回 Git 比较详情按钮。

### 统计区域

- 已分析文件。
- 变更函数。
- 变更类。
- 变更方法。
- 签名变化。
- 分析失败或跳过文件。

### 主体区域

左侧：

- 文件列表。
- 文件分析状态。
- 变更符号数量。
- 文件筛选。

中间：

- 代码符号树。
- 类。
- 函数。
- 方法。
- 模块级变量。

右侧：

- 当前符号详细信息。
- 旧版本签名。
- 新版本签名。
- 变更类型。
- 代码位置。
- 导入变化。
- 调用点变化。
- Git Diff 证据。
- 分析限制。

不要求本期实现完整 AST 节点可视化编辑器。

优先实现面向开发人员的代码符号结构树。

## 32. 任务 05.26：SymbolTree 组件

文件：

frontend/src/components/structure/SymbolTree.vue

使用 Element Plus Tree 或等效组件。

支持：

- 模块层级。
- 类层级。
- 函数层级。
- 方法层级。
- 嵌套函数。
- 嵌套类。
- 展开和折叠。
- 符号搜索。
- 符号类型筛选。
- 变更类型筛选。

新增符号使用绿色标识。

删除符号使用红色标识。

修改符号使用橙色标识。

未变化符号使用普通样式。

颜色之外必须提供文字或图标说明。

## 33. 任务 05.27：符号变更详情组件

文件：

frontend/src/components/structure/SymbolDetail.vue

展示：

- 符号名称。
- 限定名称。
- 符号类型。
- 文件路径。
- 新旧行号范围。
- 变更类型。
- 函数签名。
- 参数变化。
- 返回值注解变化。
- 函数体变化。
- 装饰器变化。
- 继承关系变化。
- 导入信息。
- 调用表达式。
- 匹配依据。
- 分析警告。

提供查看对应 Git Diff 的操作。

不得将静态提取的调用表达式展示为已经确认的完整调用链。

## 34. 任务 05.28：签名比较组件

文件：

frontend/src/components/structure/SignatureComparison.vue

展示新旧版本函数签名。

例如：

```python
# Base
def create_order(data):
    ...

# Target
def create_order(data, user_id: int):
    ...
```

结构化展示：

- 新增参数。
- 删除参数。
- 参数顺序变化。
- 参数类型变化。
- 默认值变化。
- 返回值变化。
- 同步与异步变化。

不得在本期自动给出 AI 风险等级。

可以显示客观标签，例如“新增必填参数”。

## 35. 任务 05.29：Git 变更详情页面集成

更新 Phase 04 ChangeDetail.vue。

新增：

- 开始代码结构分析按钮。
- 查看已有结构分析按钮。
- 结构分析状态。
- 变更符号统计。
- 文件级结构分析入口。

用户可以从 Git 比较详情进入 AST 分析页面。

如果比较结果不存在可支持的 Python 文件，应提供明确提示。

历史分析结果必须绑定原始 comparison_id 和确定的 Commit SHA。

不得在打开历史分析页面时自动使用当前工作区重新计算。

## 36. 任务 05.30：Dashboard 更新

根据实际已有接口，增加轻量的真实结构分析统计。

可以展示：

- 已完成结构分析次数。
- 最近结构分析时间。
- 最近分析记录。
- 已识别变更符号数量。

如果某项统计尚未实现，则不展示或明确标注。

不得伪造风险数量、Agent 执行次数或测试通过率。

## 37. 任务 05.31：后端自动化测试

### 源代码读取测试

覆盖：

- Base Commit 文件读取。
- Target Commit 文件读取。
- 工作区存在未提交修改。
- 新增文件。
- 删除文件。
- 重命名文件。
- 初始提交。
- 中文路径。
- 空格路径。
- UTF-8 BOM。
- Python 编码声明。
- 无效 Blob。
- 二进制文件。
- 文件大小超限。

### AST 解析测试

覆盖：

- 正常 Python 文件。
- 空文件。
- 注释文件。
- SyntaxError。
- 不支持的语法版本。
- AST 节点超限。
- AST 深度超限。
- 解析超时。

### 符号提取测试

覆盖：

- 普通函数。
- 异步函数。
- 普通类。
- 实例方法。
- 静态方法。
- 类方法。
- property。
- 嵌套函数。
- 嵌套类。
- 模块级变量。
- 类属性。
- 重复定义。
- 条件定义。
- 装饰器。

### 签名分析测试

覆盖：

- 普通参数。
- 位置专用参数。
- 关键字专用参数。
- 默认值。
- *args。
- **kwargs。
- 类型注解。
- 返回值注解。
- 参数新增。
- 参数删除。
- 参数顺序变化。
- 默认值变化。

### 导入分析测试

覆盖：

- 普通导入。
- from 导入。
- 别名导入。
- 相对导入。
- 通配符导入。
- 函数内部导入。
- 条件导入。

### 调用信息测试

覆盖：

- 普通函数调用。
- 对象方法调用。
- self 方法调用。
- 模块属性调用。
- super 调用。
- 动态调用。
- 嵌套调用。
- 关键字参数。
- 动态参数展开。

### 结构比较测试

覆盖：

- 新增函数。
- 删除函数。
- 修改函数。
- 新增类。
- 删除类。
- 修改类。
- 新增方法。
- 删除方法。
- 修改方法。
- 函数签名变化。
- 函数体变化。
- 装饰器变化。
- 继承关系变化。
- 导入变化。
- 调用点变化。
- 文件重命名。
- 符号重命名候选。
- 纯格式变化。
- 纯注释变化。
- 单侧 AST 解析失败。
- 相同版本比较。

### 安全测试

验证：

- 被分析模块不会被 import。
- 被分析代码不会被执行。
- 历史版本读取不修改 Git 工作区。
- 不可信源代码不会触发动态求值。
- 超限分析能够正确停止或跳过。
- 分析错误不会泄露敏感信息。

### 数据库和 API 测试

覆盖：

- 数据库迁移。
- 分析记录创建。
- 代码符号保存。
- 符号变更保存。
- 历史结果查询。
- 分页。
- 所属关系校验。
- 删除分析记录。
- 部分分析成功。
- 不支持语言。
- 分析失败。

执行：

```powershell
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
```

确保前四期已有测试继续通过。

## 38. 任务 05.32：前端自动化测试

至少覆盖：

- 创建结构分析。
- 分析状态展示。
- 文件列表加载。
- 文件状态筛选。
- 代码符号树展示。
- 符号树展开折叠。
- 符号变更筛选。
- 函数签名比较。
- 新增和删除参数展示。
- 类结构变化展示。
- 导入信息展示。
- 调用点信息展示。
- 不支持语言提示。
- 部分分析成功提示。
- 分析失败处理。
- Git Diff 跳转。
- 历史分析查询。
- 不可信源代码安全渲染。

执行：

```powershell
npm run test
npm run build
```

保留已有前端测试。

## 39. 任务 05.33：真实前后端联调

创建独立临时 Git 测试仓库。

构造以下版本变化：

Base Commit：

```python
from utils import validate

class OrderService:
    def create_order(self, data):
        validate(data)
        return data
```

Target Commit：

```python
from utils import validate, calculate_total

class OrderService:
    def create_order(self, data, user_id: int):
        validate(data)
        total = calculate_total(data)
        return {
            "user_id": user_id,
            "total": total
        }

    def cancel_order(self, order_id):
        return order_id
```

通过真实前端执行：

1. 注册临时 Git 项目。
2. 查看 Commit 历史。
3. 创建 Git 版本比较。
4. 查看 Git Diff。
5. 开始 AST 结构分析。
6. 查看文件分析结果。
7. 查看 OrderService 类。
8. 查看 create_order 方法变化。
9. 验证新增 user_id 参数。
10. 验证函数体变化。
11. 验证新增 cancel_order 方法。
12. 验证新增 calculate_total 导入。
13. 验证新增 calculate_total 调用点。
14. 查看对应 Git Diff 证据。
15. 重启后端。
16. 验证历史结构分析结果仍然存在。

同时验证：

- 原始 Git HEAD 未变化。
- 工作区未变化。
- 暂存区未变化。
- 被分析代码没有执行。
- 分析结果与人工构造的预期结构一致。

如果无法使用真实浏览器，应明确记录 BLOCKED 或 NOT RUN。

不得将 Mock 测试等同于真实联调成功。

## 40. 任务 05.34：后续 Agent Tools 接口预留

本期分析器应具备独立复用能力。

建议提供：

```python
analyze_source(...)
extract_symbols(...)
extract_imports(...)
extract_calls(...)
compare_symbols(...)
map_diff_to_symbols(...)
analyze_file_versions(...)
```

实际接口名称允许调整。

要求：

- 输入参数明确。
- 输出结构化。
- 具有明确异常类型。
- 不依赖 HTTP。
- 不依赖数据库会话。
- 不依赖 LangChain。
- 支持独立单元测试。
- 支持后续 Pydantic Tool Schema 封装。

Phase 06 将复用：

- 模块信息。
- 导入信息。
- 调用点信息。
- 类继承信息。
- 符号唯一标识。

Phase 08 将把合适的分析能力封装为 LangChain Tools。

Phase 09 将由 Code Analyzer Agent 调用相关工具。

本期不得提前实现 Agent 工作流。

## 41. 任务 05.35：开发文档更新

新增：

docs/architecture/static-analysis-design.md

内容包括：

- 静态分析总体架构。
- 历史版本源代码读取。
- Python AST 解析机制。
- 分析器扩展接口。
- 代码符号模型。
- 符号唯一标识。
- 函数签名提取。
- 类结构提取。
- 导入信息提取。
- 调用点提取。
- AST 结构指纹。
- 符号比较机制。
- Git Diff 证据关联。
- 数据库持久化。
- 性能限制。
- 安全策略。
- 当前语言支持范围。
- 后续依赖分析接入方式。
- 后续 Agent Tools 接入方式。

更新：

- README.md
- docs/architecture/database-design.md

不得在文档中记录用户私有项目源代码或敏感路径。

## 42. 本期验收标准

| 编号 | 验收项目 | 验收要求 |
|---|---|---|
| AC-01 | 前置检查 | 已检查前四期成果 |
| AC-02 | 分析器架构 | 独立且可扩展 |
| AC-03 | 历史源代码 | 正确读取指定 Commit |
| AC-04 | Python 编码 | 正确识别支持的编码 |
| AC-05 | AST 解析 | 正常解析 Python |
| AC-06 | 解析异常 | 正确处理语法错误 |
| AC-07 | 函数提取 | 正确识别普通函数 |
| AC-08 | 异步函数 | 正确识别 |
| AC-09 | 类提取 | 正确识别类 |
| AC-10 | 方法提取 | 正确识别方法 |
| AC-11 | 嵌套结构 | 正确识别作用域 |
| AC-12 | 符号标识 | 无错误名称冲突 |
| AC-13 | 签名提取 | 参数信息准确 |
| AC-14 | 类型注解 | 正确提取 |
| AC-15 | 装饰器 | 正确提取 |
| AC-16 | 继承信息 | 正确提取 |
| AC-17 | 导入信息 | 正确提取 |
| AC-18 | 调用点 | 正确提取 |
| AC-19 | 动态调用 | 明确未解析状态 |
| AC-20 | AST 指纹 | 结构比较稳定 |
| AC-21 | 新增符号 | 正确识别 |
| AC-22 | 删除符号 | 正确识别 |
| AC-23 | 修改符号 | 正确识别 |
| AC-24 | 签名变化 | 正确识别 |
| AC-25 | 函数体变化 | 正确识别 |
| AC-26 | 类结构变化 | 正确识别 |
| AC-27 | 导入变化 | 正确识别 |
| AC-28 | 调用点变化 | 正确识别 |
| AC-29 | 重命名处理 | 匹配依据明确 |
| AC-30 | 格式变化 | 不误判结构变化 |
| AC-31 | Diff 关联 | 新旧行号映射正确 |
| AC-32 | 不支持语言 | 明确标记 |
| AC-33 | 部分失败 | 不伪造完整结果 |
| AC-34 | 数据库迁移 | 保留已有数据 |
| AC-35 | 数据持久化 | 分析结果可查询 |
| AC-36 | 分析 API | 正常运行 |
| AC-37 | 符号树 | 正确展示 |
| AC-38 | 签名比较 | 正确展示 |
| AC-39 | 符号详情 | 正确展示 |
| AC-40 | Git 页面集成 | 入口正常 |
| AC-41 | 性能限制 | 超限行为明确 |
| AC-42 | 超时处理 | 有效清理资源 |
| AC-43 | 静态分析安全 | 未执行目标代码 |
| AC-44 | Git 安全 | 未修改原始仓库 |
| AC-45 | 后端测试 | 已定义测试通过 |
| AC-46 | Ruff | 检查及格式验证通过 |
| AC-47 | 前端测试 | 已定义测试通过 |
| AC-48 | 前端构建 | 构建成功 |
| AC-49 | 实际联调 | 完整业务流程验证 |
| AC-50 | 工具复用 | 分析器独立可调用 |
| AC-51 | 配置规范 | 未创建 dotenv 文件 |
| AC-52 | 开发文档 | 已更新 |
| AC-53 | 开发总结 | 已生成 |
| AC-54 | 阶段范围 | 未提前实现依赖图或 Agent |

验收状态统一使用：

- PASS。
- FAIL。
- BLOCKED。
- NOT RUN。

每项必须记录实际验证依据。

## 43. 本期禁止事项

- 禁止创建 .env 或 .env.example。
- 禁止修改用户系统环境变量。
- 禁止修改被分析项目。
- 禁止切换原始 Git 仓库版本。
- 禁止执行被分析代码。
- 禁止 import 被分析模块。
- 禁止 eval 或 exec 被分析内容。
- 禁止伪造 AST 分析结果。
- 禁止伪造调用目标。
- 禁止将未知依赖标记为确定依赖。
- 禁止伪造语言支持能力。
- 禁止伪造测试结果。
- 禁止删除正式数据库。
- 禁止提前引入 NetworkX 依赖图。
- 禁止提前引入 LangChain。
- 禁止提前引入 LangGraph。
- 禁止提前调用 DeepSeek。
- 禁止提前实现 AI 风险等级判断。
- 禁止擅自 Git Commit 或 Push。

## 44. 本期最终交付

生成：

docs/acceptance/Phase-05-summary.md

总结必须包含：

### 44.1 前置阶段检查

- 前四期实际检查结果。
- 已发现的遗留问题。
- 本期对已有模块的修改。
- 修改原因及影响范围。

### 44.2 实际完成内容

记录已经实现的全部 AST 分析功能。

### 44.3 文件变更清单

列出新增和修改文件及其职责。

### 44.4 核心技术实现

说明：

- 历史源代码读取。
- AST 解析。
- 符号提取。
- 函数签名。
- 类结构。
- 导入分析。
- 调用点分析。
- 结构指纹。
- 符号比较。
- Diff 证据关联。
- 性能限制。
- 安全机制。

### 44.5 数据库设计

记录实际数据表、索引、约束和迁移版本。

### 44.6 API 接口

记录实际实现的接口及请求响应结构。

### 44.7 前端功能

记录结构分析页面、符号树、签名比较及 Git 页面集成情况。

### 44.8 实际测试结果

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
- 静态分析安全验证结果。

### 44.9 验收结果

逐项记录 AC-01 至 AC-54 的状态及验证依据。

### 44.10 已知问题

记录：

- Python 版本限制。
- 多语言支持限制。
- 动态调用解析限制。
- 符号匹配限制。
- 大型文件分析限制。
- 环境阻塞。
- 未完成测试。

### 44.11 下一阶段

Phase 06 — 模块依赖与影响范围分析。

本期完成后停止开发，等待用户确认。

## 45. Codex 最终执行指令

请完整阅读 AGENTS.md 和本开发任务书。

首先检查前四期实际开发成果，然后按照以下顺序开展开发：

1. 检查现有工程。
2. 建立 analyzer 模块。
3. 实现历史源代码读取。
4. 实现 Python AST 解析。
5. 实现代码符号提取。
6. 实现符号唯一标识。
7. 实现函数签名提取。
8. 实现类结构分析。
9. 实现导入信息提取。
10. 实现调用点提取。
11. 实现 AST 结构指纹。
12. 实现新旧版本符号比较。
13. 实现 Git Diff 与符号变更关联。
14. 实现分析状态和资源限制。
15. 实现数据库模型。
16. 完成 Alembic 数据库迁移。
17. 实现数据访问层。
18. 实现结构分析业务服务。
19. 实现结构分析 API。
20. 完成后端自动化测试。
21. 实现前端 API 封装。
22. 实现 Pinia 状态管理。
23. 实现代码结构分析页面。
24. 实现代码符号树。
25. 实现签名比较组件。
26. 实现符号变更详情。
27. 更新 Git 变更详情页面。
28. 更新 Dashboard。
29. 完成真实前后端联调。
30. 执行全部自动化测试。
31. 执行 Ruff 和前端构建。
32. 更新开发文档。
33. 逐项完成验收。
34. 生成 Phase-05-summary.md。

请实际执行开发任务，不要仅输出代码示例。

最终交付一个能够读取指定 Git 历史版本的 Python 源代码、提取 AST 结构、识别函数级和类级代码变更、提取导入及调用信息，并通过 Vue 3 页面展示结构化分析结果的完整静态代码分析模块。

所有分析能力必须保持独立、可测试、可复用，为 Phase 06 NetworkX 依赖分析和后续 LangChain、LangGraph 多 Agent 工作流提供基础。

完成 Phase 05 后停止开发，不得提前进入 Phase 06。

现在开始执行 Phase 05。
