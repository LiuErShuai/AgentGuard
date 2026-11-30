# AgentGuard Phase 02 开发总结

验收日期为 2026-11-29。目标是在 Windows 本地交付 Vue 工作台、基础导航与真实系统健康检测。

## 前置阶段检查

读取全局规范、README、Phase 01 任务书与验收总结，检查 FastAPI 应用、配置和实际 OpenAPI。使用虚拟环境运行后端 pytest，30 项通过。运行中的 OpenAPI 确认服务健康接口返回 200，数据库健康接口定义 200 和 503，真实 SQLite 检查返回 `connected: true`。

沿用 Phase 01 的启动配置。验收进程显式设置 `DEBUG=false`，覆盖宿主终端继承的无效布尔值。本期后端代码、接口契约与数据库结构均未修改。

## 实际完成内容与关键实现

- 复用已有 Vue 3/Vite 工程。Element Plus 提供容器、菜单、面包屑、按钮和状态标签，使用统一 CSS tokens 管理浅色工作区和深色侧栏。工作台把两组独立的 HTTP 探针放在同一连接视图中，状态同时有颜色和文字。页面内容独立滚动，窄窗口可展开或折叠导航。
- Vue Router 使用 History 模式，根路径重定向到工作台。子页面懒加载，菜单高亮与页面标题随路由更新。九个后续模块共用明确标注的占位页，未知路由显示 404。
- Pinia 分别管理应用信息和探针状态。首次进入时请求两个接口，手动刷新时合并重叠请求并记录时间。任一接口异常时清除该接口的旧健康状态。
- Axios 使用相对路径、10 秒超时与请求/响应拦截器，支持 AbortSignal。响应直接读取 Phase 01 的 JSON 数据，保留结构化业务错误码与信息。超时、Vite 502 和数据库 503 分别显示。健康错误在页面内呈现，Vue 全局异常通过页面提示展示。
- Vite 服务端从 `process.env` 读取监听地址、端口、代理目标和 API 前缀。禁用 dotenv 与默认环境变量注入，只把经校验的 API 前缀传给浏览器。开发代理支持默认及自定义前缀。
- Windows 脚本复用 Phase 01 后端启动入口。启动前探测现有 AgentGuard，启动后验证两个 HTTP 服务响应。数据库状态由工作台另行检测。各新服务使用独立窗口。

## 文件变更

| 文件或目录 | 变更与职责 |
| --- | --- |
| `.gitignore`、`README.md`、`frontend/README.md` | 补充缓存与覆盖率忽略规则、环境配置、启动及联调说明 |
| `frontend/package.json`、`package-lock.json` | 工程命名、依赖约束、锁文件与测试命令 |
| `frontend/index.html`、`public/agentguard.svg` | 中文应用入口、应用标识及图标 |
| `frontend/local-config.js`、`vite.config.js` | 本地监听、Windows 环境变量验证、代理与构建公开配置 |
| `frontend/src/main.js`、`App.vue` | 应用注册、异常捕获与根路由 |
| `frontend/src/api/{request,health}.js`、`utils/error.js` | Axios、健康接口与错误转换 |
| `frontend/src/stores/{app,system}.js` | Pinia 应用状态及检测状态 |
| `frontend/src/router/{index,navigation}.js` | 路由、导航元数据及标题 |
| `frontend/src/layouts/MainLayout.vue`、`components/layout/{AppSidebar,AppHeader}.vue` | Element Plus 布局和全局导航 |
| `frontend/src/components/common/{PageHeader,StatusTag}.vue` | 通用页面标题与可读状态标签 |
| `frontend/src/views/dashboard/Dashboard.vue`、`views/common/{ComingSoon,NotFound}.vue` | 工作台、统一占位与 404 |
| `frontend/src/assets/styles/{variables,global}.css` | 主题、布局及窄窗口样式 |
| `frontend/tests/{request,system,views}.test.js`、`browser.mjs` | 自动化测试与 Edge 联调场景 |
| `scripts/{start_frontend,start_agentguard}.bat`、`check_local_service.mjs` | Windows 启动和服务探测 |
| `docs/development/Phase-02.md`、`docs/acceptance/Phase-02-summary.md` | 本期任务书和验收记录 |

移除了原 Vite 示例 `HelloWorld.vue`、`style.css`、`hero.png`、`vite.svg`、`vue.svg`、`icons.svg` 和 `favicon.svg`，均可从历史提交 `c78efe4` 恢复。

## 最终前端结构

```text
frontend/
├── public/agentguard.svg
├── src/
│   ├── api/{health,request}.js
│   ├── assets/styles/{global,variables}.css
│   ├── components/
│   │   ├── common/{PageHeader,StatusTag}.vue
│   │   └── layout/{AppHeader,AppSidebar}.vue
│   ├── layouts/MainLayout.vue
│   ├── router/{index,navigation}.js
│   ├── stores/{app,system}.js
│   ├── utils/error.js
│   ├── views/
│   │   ├── common/{ComingSoon,NotFound}.vue
│   │   └── dashboard/Dashboard.vue
│   ├── App.vue
│   └── main.js
├── tests/{request,system,views}.test.js
├── tests/browser.mjs
├── .gitignore
├── README.md
├── index.html
├── local-config.js
├── package.json
├── package-lock.json
└── vite.config.js
```

## 环境与版本

Windows，Node.js v24.8.0，npm 11.14.0，Git 2.47.1.windows.1。

| 依赖 | 版本 | 用途 |
| --- | --- | --- |
| Vue | 3.5.46 | 应用与组件 |
| Vite | 8.4.0 | 开发服务、代理及构建 |
| @vitejs/plugin-vue | 6.0.11 | Vue SFC 编译 |
| Pinia | 4.1.0 | 全局状态 |
| Vue Router | 4.6.5 | SPA 路由 |
| Element Plus | 2.14.9 | 基础界面 |
| @element-plus/icons-vue | 2.3.2 | 统一功能图标 |
| Axios | 1.21.1 | HTTP 客户端 |
| ECharts | 6.1.0 | 后续可视化依赖 |
| Vitest | 5.1.2 | 非交互测试 |
| jsdom | 29.1.1 | 组件测试 DOM |
| playwright-core | 1.65.1 | 调用已安装的 Microsoft Edge 做实际浏览器验证 |

首次安装发现 Vue Router 最新大版本部分传递依赖要求更高的 Node.js 小版本，已改用兼容的 Vue Router 4。组件测试直接用 Vue 挂载，移除了引入不兼容传递依赖的 Vue Test Utils。最终 `npm install --dry-run --engine-strict` 通过，`npm audit` 报告 0 项已知漏洞。

## 执行命令与测试结果

| 检查 | 实际结果 |
| --- | --- |
| `node --version`、`npm --version`、`git --version` | 已记录版本，并校验锁定依赖的引擎约束 |
| `npm install`、`npm ls --depth=0`、`npm audit` | 安装与依赖树检查通过 |
| 后端 `.\.venv\Scripts\python.exe -m pytest -q` | 30 通过、0 失败、0 跳过 |
| `npm run test` | 3 个文件，22 通过、0 失败、0 跳过 |
| `npm run build` | 生产构建成功，输出到 `frontend/dist` |
| `npm run test:browser` | Edge 在默认配置和自定义前缀下验证正常连接、受控数据库 503、真实 Axios 超时、刷新恢复、侧栏、路由、深链接刷新、404 和窄窗口布局 |
| `node tests/browser.mjs --offline --recover` | 实际停止后端后 Vite 返回两个 502，页面显示离线；重启后端后在同页手动刷新，两项恢复正常 |
| `start_frontend.bat` | 从项目目录之外启动默认 5173，浏览器成功联调 |
| `start_agentguard.bat` | 从项目目录之外启动空闲的 18102 和 15173，使用 `/local/v1` 代理确认真实数据库响应；再次调用监听进程 PID 保持一致 |
| `git diff --check`、`git check-ignore` | 检查通过，运行产物和缓存被忽略 |
| 环境变量注入检查 | 搜索定制构建产物，未发现额外的 `VITE_PRIVATE_SENTINEL` 测试值 |

数据库故障由浏览器受控 503 响应覆盖，真实 503 行为同时由后端回归测试覆盖。一键启动冷启动验证使用独立数据库和日志。临时验证服务在验收后关闭。

## 验收结果

| 编号 | 状态 | 验证依据 |
| --- | --- | --- |
| AC-01 | PASS | Node 24.8.0，依赖引擎检查通过 |
| AC-02 | PASS | Vue 3 工作台已运行并生成生产构建 |
| AC-03 | PASS | npm 安装成功，锁文件和依赖树可用 |
| AC-04 | PASS | 本地 Vite 服务启动并响应 |
| AC-05 | PASS | 自定义端口、代理目标和 API 前缀实际联调通过 |
| AC-06 | PASS | 项目中无 dotenv 配置文件，Vite 禁用环境文件读取 |
| AC-07 | PASS | Edge 中观察到 Element Plus 容器、菜单、按钮和标签 |
| AC-08 | PASS | 应用状态、独立探针、请求去重与状态恢复测试通过 |
| AC-09 | PASS | 路由跳转、标题与直接刷新通过 |
| AC-10 | PASS | 桌面和 530px 窗口验证通过 |
| AC-11 | PASS | 实际点击折叠、展开和菜单切换，确认当前项高亮 |
| AC-12 | PASS | 顶部导航和服务状态随路由及请求结果更新 |
| AC-13 | PASS | Axios 响应拆包、HTTP 错误、断联、超时和取消测试通过 |
| AC-14 | PASS | 默认前缀与 `/local/v1` 都收到 FastAPI 的实际响应 |
| AC-15 | PASS | Edge 验证工作台可渲染并显示状态、操作及导航入口 |
| AC-16 | PASS | FastAPI 真实响应映射为正常，实际停机显示离线 |
| AC-17 | PASS | SQLite 真实响应映射为正常，独立 503 显示不可用 |
| AC-18 | PASS | 实测 Vite 502、请求超时、业务 503 和手动恢复 |
| AC-19 | PASS | 占位页标注待开发并可返回工作台 |
| AC-20 | PASS | 直接访问未知多级路由显示 404 |
| AC-21 | PASS | 前端 22 项全部通过 |
| AC-22 | PASS | 生产构建成功 |
| AC-23 | PASS | 后端 30 项回归测试通过 |
| AC-24 | PASS | Windows 前端脚本从项目外目录启动 |
| AC-25 | PASS | 两项服务实际冷启动，重复执行未产生重复监听进程 |
| AC-26 | PASS | README 包含环境、启动、代理、联调和测试说明 |
| AC-27 | PASS | 构建仅显式公开 API 前缀，额外测试环境变量未进入产物 |
| AC-28 | PASS | 已生成本总结 |
| AC-29 | PASS | 后续模块仅提供占位，无 Phase 03 业务实现 |

## 已知问题与下一阶段

- 后端回归测试仍有 Phase 01 已记录的 Starlette 对 httpx 适配的弃用警告。
- Vite 对同一项目的多实例启动有进程锁。验证前清理了本次已有实例，启动脚本保留 Vite 默认行为。
- 生产部署需配置同源 API 代理及 SPA 路由回退。Phase 02 已验证本地开发代理和生产构建。
- 无未完成验收项。下一阶段为 Phase 03 数据库设计与项目管理，本期结束后等待用户确认。
