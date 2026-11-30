# AgentGuard V1.0 — Phase 02 前端工程初始化开发任务书

## 1. 任务基本信息

| 项目 | 内容 |
|---|---|
| 项目名称 | AgentGuard |
| 开发阶段 | Phase 02 |
| 任务名称 | 前端工程初始化 |
| 前置阶段 | Phase 01 后端工程初始化 |
| 开发环境 | Windows |
| 开发语言 | JavaScript ES6+、HTML5、CSS3 |
| 前端框架 | Vue 3 |
| 开发工具 | PyCharm、VS Code、Codex |

## 2. 开发执行要求

开始开发前，必须阅读以下文件：

- AGENTS.md
- README.md
- docs/development/Phase-01.md
- docs/acceptance/Phase-01-summary.md（如果存在）

检查现有后端代码、配置管理机制、API 接口和工程目录。

以实际后端代码及 OpenAPI 接口定义为准，不得假设第一期所有功能均已通过验收。

如果发现第一期存在阻塞第二期开发的问题，应明确记录并进行必要的最小范围修复；涉及架构调整时必须获得用户确认。

本期只执行 Phase 02，不得提前进入 Phase 03。

直接操作当前项目，完成代码编写、依赖安装、测试和实际运行验证，不要仅提供代码示例。

## 3. 当前项目状态

当前项目已经具备以下基础目录：

```text
AgentGuard/
├── backend/
├── frontend/
├── data/
├── docs/
├── scripts/
├── AGENTS.md
├── .gitignore
└── README.md
```

Phase 01 后端工程已由用户报告开发完成，具体实现情况以实际文件及测试结果为准。

frontend 目录已经存在。

不得重复创建项目根目录。

不得创建 frontend/frontend 嵌套目录。

不得覆盖用户已有的有效代码。

## 4. 本期开发目标

完成 AgentGuard 前端基础工程建设，实现：

- Vue 3 工程初始化。
- Vite 开发环境配置。
- Element Plus 组件库集成。
- Pinia 全局状态管理。
- Vue Router 路由管理。
- Axios HTTP 请求封装。
- 全局页面布局。
- 侧边导航菜单。
- 顶部导航栏。
- Dashboard 首页。
- 后端服务状态检测。
- SQLite 数据库状态检测。
- 全局异常处理。
- 前后端 API 联调。
- Windows 前端启动脚本。
- 前端构建及基础测试。
- 第二期开发总结。

## 5. 本期技术栈

| 技术 | 用途 |
|---|---|
| Vue 3 | 前端核心框架 |
| JavaScript ES6+ | 前端开发语言 |
| Vite | 开发服务器及构建工具 |
| Pinia | 全局状态管理 |
| Vue Router | 页面路由 |
| Element Plus | UI 组件库 |
| Axios | HTTP 请求 |
| ECharts | 后续数据可视化 |
| HTML5 | 页面结构 |
| CSS3 | 页面样式 |
| npm | 依赖管理 |

统一使用 Vue 3 Composition API 和 script setup。

禁止使用 React、TypeScript、Nuxt 等替代技术。

Vue Flow 在后续依赖图开发阶段按需引入。

## 6. 本期开发范围

### 6.1 必须实现

- 前端基础工程。
- 全局页面布局。
- 路由管理。
- 导航菜单。
- API 请求封装。
- 全局状态管理。
- Dashboard 首页。
- 系统健康状态检测。
- 前后端联调。
- 基础测试。
- 启动脚本。

### 6.2 不在本期实现

- 项目管理 CRUD。
- Git Commit 管理。
- Git Diff 展示。
- AST 代码分析。
- 依赖关系图。
- RAG 知识库。
- DeepSeek 模型调用。
- 多 Agent 工作流。
- 风险评估业务。
- 测试计划生成。
- 自动化测试执行业务。
- SSE 实时任务进度。
- 分析报告生成。

后续业务页面可以提供明确标注为待开发的占位页面，但不得伪造业务功能和业务数据。

## 7. 目标前端目录结构

```text
frontend/
├── public/
├── src/
│   ├── api/
│   │   ├── request.js
│   │   └── health.js
│   ├── assets/
│   │   └── styles/
│   │       ├── variables.css
│   │       └── global.css
│   ├── components/
│   │   ├── common/
│   │   │   ├── PageHeader.vue
│   │   │   └── StatusTag.vue
│   │   └── layout/
│   │       ├── AppSidebar.vue
│   │       └── AppHeader.vue
│   ├── layouts/
│   │   └── MainLayout.vue
│   ├── router/
│   │   └── index.js
│   ├── stores/
│   │   ├── app.js
│   │   └── system.js
│   ├── views/
│   │   ├── dashboard/
│   │   │   └── Dashboard.vue
│   │   └── common/
│   │       ├── ComingSoon.vue
│   │       └── NotFound.vue
│   ├── utils/
│   │   └── error.js
│   ├── App.vue
│   └── main.js
├── tests/
├── index.html
├── package.json
├── package-lock.json
└── vite.config.js
```

允许根据实际实现合理调整目录结构。

只创建当前阶段实际需要的文件，不生成大量空业务模块。

## 8. 任务 02.01：检查开发环境

检查：

```powershell
node --version
npm --version
git --version
```

确认 Node.js 版本满足实际选用 Vite 版本的运行要求。

不得擅自升级或重新安装用户的系统软件。

如果 Node.js 版本不兼容，应明确报告并选择符合项目要求的兼容版本，或等待用户升级。

记录实际环境版本。

## 9. 任务 02.02：初始化 Vue 3 工程

进入现有 frontend 目录。

确认目录为空或仅包含可安全保留的文件后，执行：

```powershell
npm create vite@latest . -- --template vue
```

使用 JavaScript 模板，不使用 TypeScript。

安装基础依赖：

```powershell
npm install
npm install pinia vue-router element-plus axios echarts
```

根据实际测试需求，可以引入 Vitest 和 Vue Test Utils 等轻量测试依赖。

新增辅助依赖必须说明用途。

要求：

- 保留 package-lock.json。
- 检查依赖兼容性。
- 删除无用的 Vite 示例页面和示例资源。
- 不删除用户已有文件。
- 设置项目名称为 agentguard-frontend。
- 设置项目版本为 1.0.0。

## 10. 任务 02.03：Vite 与配置管理

文件：

`frontend/vite.config.js`

默认开发服务器配置：

| 配置项 | 默认值 |
|---|---|
| Host | 127.0.0.1 |
| Port | 5173 |
| strictPort | true |
| API Proxy | /api |
| Proxy Target | http://127.0.0.1:8000 |

配置 Vite 代理，将前端 `/api` 请求转发至后端。

配置管理强制要求：

1. 禁止创建 .env 文件。
2. 禁止创建 .env.example 文件。
3. 禁止创建 .env.development 文件。
4. 禁止创建 .env.production 文件。
5. 不使用 dotenv 配置加载机制。
6. 外部配置通过 Windows 系统环境变量提供。
7. 不得擅自修改用户系统环境变量。
8. 普通配置允许使用代码默认值。
9. 不得将 DeepSeek API Key 等敏感信息传入前端。

建议支持以下环境变量：

| 环境变量 | 默认值 |
|---|---|
| AGENTGUARD_FRONTEND_HOST | 127.0.0.1 |
| AGENTGUARD_FRONTEND_PORT | 5173 |
| AGENTGUARD_BACKEND_URL | http://127.0.0.1:8000 |
| VITE_API_PREFIX | /api/v1 |

Vite 服务端配置使用 process.env 读取。

浏览器端仅允许读取明确公开的非敏感配置。

不得将完整 process.env 注入浏览器。

不得在前端读取 DEEPSEEK_API_KEY。

后端实际端口和 API 前缀发生变化时，应能够通过系统环境变量调整前端配置。

本期代理主要用于本地开发环境。正式构建产物的部署方式在后续系统集成阶段确定。

## 11. 任务 02.04：初始化前端应用

文件：

- frontend/src/main.js
- frontend/src/App.vue

完成：

- Vue 应用创建。
- Pinia 注册。
- Vue Router 注册。
- Element Plus 注册。
- Element Plus 样式加载。
- 全局 CSS 加载。
- 全局 Vue 异常处理。
- 根路由视图渲染。

确保应用入口清晰，不在 main.js 中堆积业务逻辑。

## 12. 任务 02.05：全局界面设计

AgentGuard 定位为专业的软件开发与 AI 代码分析工具。

整体界面应具有以下特点：

- 专业。
- 简洁。
- 现代化。
- 工程工具风格。
- 信息层级清晰。
- 适合长时间阅读代码和分析报告。

默认采用浅色主题。

建议配色：

| 用途 | 色值 |
|---|---|
| 主色 | #2563EB |
| 侧边栏背景 | #111827 |
| 页面背景 | #F5F7FA |
| 卡片背景 | #FFFFFF |
| 主要文字 | #1F2937 |
| 次要文字 | #6B7280 |
| 成功状态 | #16A34A |
| 警告状态 | #D97706 |
| 错误状态 | #DC2626 |
| 边框 | #E5E7EB |

通过 CSS Variables 集中管理颜色、间距、字体和布局尺寸。

不要在各个组件中重复定义全局设计参数。

不需要引入额外 CSS 框架。

## 13. 任务 02.06：全局布局

文件：

`frontend/src/layouts/MainLayout.vue`

采用经典后台管理系统布局：

```text
┌──────────────────────────────────────────────┐
│ AgentGuard       顶部导航栏          系统状态 │
├──────────────┬───────────────────────────────┤
│              │                               │
│ 侧边导航栏    │         页面内容区域           │
│              │                               │
│ Dashboard    │                               │
│ 项目管理      │                               │
│ 代码分析      │                               │
│ 依赖分析      │                               │
│ 项目知识库    │                               │
│ 分析任务      │                               │
│ 风险评估      │                               │
│ 测试管理      │                               │
│ 分析报告      │                               │
│ 历史记录      │                               │
│              │                               │
│ V1.0.0       │                               │
└──────────────┴───────────────────────────────┘
```

布局要求：

- 使用 Element Plus Container 相关组件。
- 侧边栏支持展开与折叠。
- 顶部导航栏显示当前页面名称。
- 内容区域支持独立滚动。
- 当前路由菜单高亮。
- 页面切换不刷新整个应用。
- 支持常见桌面屏幕尺寸。
- 小尺寸窗口不出现严重布局溢出。

不要求本期实现完整移动端适配。

## 14. 任务 02.07：侧边导航栏

文件：

`frontend/src/components/layout/AppSidebar.vue`

导航菜单规划：

| 一级菜单 | 路由 |
|---|---|
| 工作台 | /dashboard |
| 项目管理 | /projects |
| 代码变更分析 | /changes |
| 依赖影响分析 | /dependencies |
| 项目知识库 | /knowledge |
| 分析任务 | /tasks |
| 风险评估 | /risks |
| 测试管理 | /testing |
| 分析报告 | /reports |
| 历史记录 | /history |

要求：

- 使用 Element Plus Menu。
- 使用统一风格的图标。
- 支持路由跳转。
- 支持菜单折叠。
- 显示 AgentGuard 名称。
- 显示应用版本。
- 未开发模块应明确显示待开发状态。

本期只实现工作台的真实业务内容。

其他菜单可以复用 ComingSoon.vue，不需要为每个菜单创建独立空页面。

## 15. 任务 02.08：顶部导航栏

文件：

`frontend/src/components/layout/AppHeader.vue`

实现：

- 侧边栏折叠按钮。
- 当前页面名称。
- 面包屑导航。
- 后端服务连接状态。
- 系统状态刷新按钮。

暂不实现：

- 用户登录。
- 用户注册。
- 权限管理。
- 消息通知中心。
- 多用户切换。

AgentGuard V1.0 为 Windows 本地运行软件，本期不引入不必要的账户体系。

## 16. 任务 02.09：Vue Router

文件：

`frontend/src/router/index.js`

要求：

1. 使用 createRouter。
2. 使用 createWebHistory。
3. 使用 MainLayout 作为全局布局。
4. 根路由重定向至 /dashboard。
5. 页面组件使用合理的懒加载方式。
6. 路由 meta 包含页面名称。
7. 支持页面标题更新。
8. 支持 404 页面。
9. 未开发页面使用统一占位组件。
10. 不引入当前不需要的登录路由守卫。

直接访问不存在的路由时，展示友好的 404 页面。

## 17. 任务 02.10：Axios 请求封装

文件：

`frontend/src/api/request.js`

建立统一 Axios 实例。

要求：

- 统一 API 请求入口。
- 使用相对 API 地址。
- 默认 API 前缀为 /api/v1。
- 默认请求超时为 10 秒。
- 统一请求拦截器。
- 统一响应拦截器。
- 统一处理 HTTP 错误。
- 统一处理网络连接失败。
- 统一处理请求超时。
- 保留后端业务错误码及错误信息。
- 支持后续请求取消机制。

需要处理的 HTTP 状态：

| 状态码 | 含义 |
|---|---|
| 400 | 请求错误 |
| 404 | 资源不存在 |
| 422 | 请求参数校验失败 |
| 500 | 后端内部错误 |
| 503 | 服务暂时不可用 |

不得假设所有后端响应均采用同一种成功包装结构。

应根据 Phase 01 实际 API 响应进行适配。

不得在浏览器控制台输出敏感信息。

健康检查失败时，优先在页面中显示状态，不应反复弹出全局错误提示。

## 18. 任务 02.11：健康检查 API 封装

文件：

`frontend/src/api/health.js`

封装以下方法：

- getBackendHealth()
- getDatabaseHealth()

预期后端接口：

### 服务健康检查

GET /api/v1/health

预期响应：

```json
{
  "status": "healthy",
  "service": "AgentGuard Backend"
}
```

### 数据库健康检查

GET /api/v1/health/database

预期响应：

```json
{
  "status": "healthy",
  "database": "SQLite",
  "connected": true
}
```

数据库不可用时，预期返回 HTTP 503。

以上为 Phase 01 任务书定义的接口契约，开发前必须检查实际实现。

不得通过服务健康检查结果直接推断数据库健康状态。

两个状态应独立检测和展示。

## 19. 任务 02.12：Pinia 状态管理

### 19.1 应用状态

文件：

`frontend/src/stores/app.js`

至少管理：

- appName
- appVersion
- sidebarCollapsed

提供：

- toggleSidebar()
- setSidebarCollapsed()

### 19.2 系统状态

文件：

`frontend/src/stores/system.js`

至少管理：

- backendStatus
- databaseStatus
- checking
- lastCheckedAt
- backendError
- databaseError

后端和数据库状态支持：

| 状态 | 含义 |
|---|---|
| unknown | 尚未检测 |
| checking | 正在检测 |
| healthy | 正常 |
| unavailable | 不可用 |
| offline | 无法连接 |

提供：

- checkBackend()
- checkDatabase()
- refreshSystemStatus()

要求：

- 避免重复发起并发健康检查。
- 支持手动刷新。
- 保存最近一次检测时间。
- 正确处理后端正常但数据库异常的情况。
- 网络异常时不得保留误导性的健康状态。

不需要本期实现高频自动轮询。

## 20. 任务 02.13：Dashboard 首页

文件：

`frontend/src/views/dashboard/Dashboard.vue`

页面名称：

AgentGuard 工作台。

### 20.1 页面标题区域

展示：

- AgentGuard
- 智能代码变更风险分析与测试辅助系统
- 当前应用版本
- 当前开发阶段

### 20.2 系统状态区域

展示以下真实信息：

- 后端服务状态。
- SQLite 数据库连接状态。
- 最近检测时间。
- 系统状态刷新按钮。

状态卡片必须使用真实 API 检测结果。

### 20.3 核心功能入口

展示以下功能入口：

- 项目管理。
- Git 代码变更分析。
- 依赖影响分析。
- 项目知识库。
- 多 Agent 风险分析。
- 智能测试管理。

尚未实现的功能明确标注待开发。

点击后进入对应占位页面。

### 20.4 系统架构说明

可以展示简洁的系统能力流程：

Git Commit → Git Diff → AST → Dependency Graph → RAG → Multi-Agent → Risk Assessment → Test Plan → Report

该区域属于产品架构说明，不代表所有功能已经实现。

### 20.5 页面状态处理

必须支持：

- 首次加载。
- 正在检测。
- 检测成功。
- 后端离线。
- 数据库异常。
- 请求超时。
- 手动重新检测。

不得使用虚假的项目数量、风险数量、测试通过率等业务统计数据。

当前没有业务数据时，显示尚未开放或暂无数据。

## 21. 任务 02.14：公共组件

### PageHeader.vue

统一页面标题、描述和操作区域。

### StatusTag.vue

统一展示系统状态。

状态样式：

- healthy：绿色。
- checking：蓝色或加载状态。
- unavailable：橙色或红色。
- offline：红色。
- unknown：灰色。

颜色之外必须提供文字说明。

### ComingSoon.vue

统一展示尚未开发的功能。

包含：

- 功能名称。
- 功能简介。
- 待开发状态。
- 返回工作台按钮。

### NotFound.vue

统一展示 404 页面。

提供返回工作台操作。

公共组件保持简单，不进行过度封装。

## 22. 任务 02.15：前端异常处理

文件：

`frontend/src/utils/error.js`

建立基础错误信息转换机制。

处理：

- Axios 网络异常。
- HTTP 请求超时。
- 后端业务异常。
- 数据库不可用。
- 未知异常。

要求：

- 向用户提供可理解的中文提示。
- 保留必要的调试信息。
- 不暴露敏感数据。
- 不重复弹出相同错误。
- 不吞掉实际异常。
- 不将异常请求标记为成功。

## 23. 任务 02.16：前后端联调

启动 Phase 01 后端。

默认地址：

http://127.0.0.1:8000

启动 Vue 前端：

```powershell
cd frontend
npm run dev
```

默认地址：

http://127.0.0.1:5173

通过 Vite Proxy 访问后端 API。

实际验证以下场景：

| 场景 | 预期结果 |
|---|---|
| 后端正常、数据库正常 | 两个状态均显示正常 |
| 后端正常、数据库异常 | 后端正常，数据库不可用 |
| 后端未启动 | 显示后端离线 |
| API 请求超时 | 显示明确错误提示 |
| 后端恢复运行 | 手动刷新后恢复正常 |
| 切换导航菜单 | 路由及页面正常 |
| 刷新浏览器 | 当前页面能够正常加载 |
| 访问不存在的路由 | 展示 404 页面 |

数据库异常场景应使用独立测试环境或受控测试替身验证。

禁止破坏正式数据库来制造测试失败。

如果无法完成真实浏览器验证，应明确标记未执行，不得用构建成功代替页面验证。

## 24. 任务 02.17：前端测试

根据实际需要使用 Vitest、Vue Test Utils 或其他轻量兼容测试工具。

至少覆盖：

- 应用状态管理。
- 侧边栏折叠状态。
- 系统健康状态转换。
- API 请求成功处理。
- API 请求失败处理。
- 后端正常但数据库异常。
- Dashboard 加载状态。
- Dashboard 异常状态。
- 路由基础行为。

单元测试可以 Mock HTTP 请求。

Mock 测试不能替代实际前后端联调。

配置 npm test 命令，确保可以非交互式运行测试。

执行：

```powershell
npm run test
npm run build
```

确保生产构建成功。

记录实际测试数量、通过数量和失败数量。

如果新增了前端代码检查工具，也应执行对应检查命令。

## 25. 任务 02.18：Windows 启动脚本

创建：

`scripts/start_frontend.bat`

要求：

- 自动定位 AgentGuard 根目录。
- 自动进入 frontend 目录。
- 检查 Node.js 和 npm。
- 检查 node_modules 是否存在。
- 缺少依赖时提供明确提示。
- 执行 npm run dev。
- 支持包含空格的 Windows 路径。
- 继承系统环境变量。
- 不修改系统环境变量。
- 不擅自结束其他进程。

创建：

`scripts/start_agentguard.bat`

实现前后端一键启动。

要求：

- 复用 start_backend.bat。
- 复用 start_frontend.bat。
- 分别启动后端和前端。
- 保留各自运行窗口。
- 明确显示启动错误。
- 不将启动命令执行成功等同于服务健康。
- 不重复启动已确认运行的 AgentGuard 服务。
- 不擅自终止占用端口的其他程序。

## 26. 任务 02.19：Git 与工程文档

检查根目录 .gitignore。

确保忽略：

```gitignore
node_modules/
dist/
.vite/
coverage/
*.log
```

保留已有后端忽略规则。

保留针对敏感配置文件的防御性忽略规则。

package.json 和 package-lock.json 必须纳入版本管理范围。

更新 README.md，增加：

- 前端技术栈。
- Node.js 版本要求。
- 前端依赖安装方式。
- 前端启动方式。
- 系统环境变量说明。
- 前后端联调方式。
- 前端测试命令。
- 前端构建命令。
- 一键启动方式。
- 当前开发进度。

未经用户授权不得执行 Git Commit 或 Push。

## 27. 本期验收标准

| 编号 | 验收项目 | 验收要求 |
|---|---|---|
| AC-01 | Node.js 环境 | 版本兼容 |
| AC-02 | Vue 工程 | 初始化成功 |
| AC-03 | npm 依赖 | 安装成功 |
| AC-04 | Vite | 正常启动 |
| AC-05 | 配置管理 | 使用系统环境变量 |
| AC-06 | dotenv 限制 | 未创建或使用 dotenv 文件 |
| AC-07 | Element Plus | 正常加载 |
| AC-08 | Pinia | 状态管理正常 |
| AC-09 | Vue Router | 路由切换正常 |
| AC-10 | 全局布局 | 页面布局正常 |
| AC-11 | 侧边导航栏 | 折叠及菜单切换正常 |
| AC-12 | 顶部导航栏 | 页面名称及状态显示正常 |
| AC-13 | Axios | 请求封装正常 |
| AC-14 | Vite Proxy | API 转发正常 |
| AC-15 | Dashboard | 页面正常展示 |
| AC-16 | 后端健康检查 | 获取真实状态 |
| AC-17 | 数据库健康检查 | 独立获取真实状态 |
| AC-18 | 异常处理 | 正确处理连接失败 |
| AC-19 | 占位页面 | 明确标记未开发 |
| AC-20 | 404 页面 | 正常展示 |
| AC-21 | 前端测试 | 已定义测试全部通过 |
| AC-22 | 前端构建 | npm run build 成功 |
| AC-23 | 后端回归测试 | 已有测试正常通过 |
| AC-24 | 前端启动脚本 | 实际验证成功 |
| AC-25 | 一键启动脚本 | 实际验证成功 |
| AC-26 | README | 内容完整 |
| AC-27 | 敏感信息保护 | 未泄露敏感配置 |
| AC-28 | 开发总结 | 已生成 |
| AC-29 | 开发范围 | 未提前实现后续业务 |

验收状态统一使用：

- PASS：已实际验证通过。
- FAIL：验证失败。
- BLOCKED：环境或权限阻塞。
- NOT RUN：尚未执行。

不得伪造验收结果。

## 28. 本期禁止事项

- 禁止使用 TypeScript。
- 禁止使用 React。
- 禁止创建 dotenv 类环境配置文件。
- 禁止修改用户系统环境变量。
- 禁止在前端保存 API Key。
- 禁止前端直接调用 DeepSeek API。
- 禁止擅自修改后端 API 契约。
- 禁止使用虚假业务数据冒充真实数据。
- 禁止提前开发正式业务模块。
- 禁止删除用户已有文件。
- 禁止擅自提交或推送 Git。
- 禁止为了通过测试而绕过实际功能。
- 禁止使用不必要的复杂架构。

## 29. 本期最终交付

完成开发后生成：

`docs/acceptance/Phase-02-summary.md`

开发总结必须包含：

### 29.1 前置阶段检查

- Phase 01 实际检查结果。
- 已发现的遗留问题。
- 本期是否修改后端。
- 修改原因及影响范围。

### 29.2 实际完成内容

说明本期已经实现的前端功能。

### 29.3 文件变更清单

列出新增、修改文件及其职责。

### 29.4 最终工程结构

展示实际前端目录树。

### 29.5 环境与依赖

记录：

- Node.js 版本。
- npm 版本。
- Vue 版本。
- Vite 版本。
- Pinia 版本。
- Vue Router 版本。
- Element Plus 版本。
- Axios 版本。
- ECharts 版本。
- 其他新增依赖及用途。

### 29.6 关键技术实现

说明：

- 全局布局。
- 路由机制。
- Pinia 状态管理。
- Axios 请求封装。
- Vite Proxy。
- 系统环境变量读取。
- 前后端联调。
- 异常处理。

### 29.7 实际测试结果

记录：

- 前端测试数量。
- 测试通过数量。
- 测试失败数量。
- 前端构建结果。
- 后端回归测试结果。
- 实际 API 联调结果。
- 浏览器页面验证结果。
- Windows 启动脚本验证结果。

### 29.8 验收结果

逐项记录 AC-01 至 AC-29 的状态及验证依据。

### 29.9 已知问题

记录未完成事项、技术限制和环境阻塞原因。

### 29.10 下一阶段

Phase 03 — 数据库设计与项目管理。

本期结束后停止开发，等待用户确认。

## 30. Codex 最终执行指令

请完整阅读 AGENTS.md 和本开发任务书。

首先检查 Phase 01 实际开发成果，然后开始执行 Phase 02。

按照以下顺序开展开发：

1. 检查现有项目。
2. 检查后端运行状态。
3. 检查 Node.js 环境。
4. 初始化 Vue 3 工程。
5. 安装必要依赖。
6. 配置 Vite。
7. 实现全局布局。
8. 实现路由管理。
9. 实现 Pinia 状态管理。
10. 实现 Axios 请求封装。
11. 实现 Dashboard。
12. 完成前后端联调。
13. 执行自动化测试。
14. 执行前端构建。
15. 创建 Windows 启动脚本。
16. 更新 README。
17. 逐项检查验收标准。
18. 生成第二期开发总结。

请实际执行开发任务，不要只输出代码示例。

所有外部配置必须遵守系统环境变量管理规范。

本期最终交付一个具有专业界面、基础导航、真实系统状态检测能力、能够与 FastAPI 后端正常通信的 Vue 3 前端工程。

完成 Phase 02 后停止开发，不得提前进入 Phase 03。

现在开始执行 Phase 02。
