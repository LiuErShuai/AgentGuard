<script setup>
import { Connection, Cpu, Coin, Monitor, Refresh } from '@element-plus/icons-vue'
import { computed, onMounted } from 'vue'
import PageHeader from '../../components/common/PageHeader.vue'
import StatusTag from '../../components/common/StatusTag.vue'
import ProjectStats from '../../components/projects/ProjectStats.vue'
import RecentComparisons from '../../components/diff/RecentComparisons.vue'
import RecentStructures from '../../components/structure/RecentStructures.vue'
import DependencyHistory from '../../components/dependency/DependencyHistory.vue'
import ReportOverview from '../../components/reports/ReportOverview.vue'
import { apiPrefix } from '../../api/request.js'
import { navigation } from '../../router/navigation.js'
import { useAppStore } from '../../stores/app.js'
import { useProjectsStore } from '../../stores/projects.js'
import { useSystemStore } from '../../stores/system.js'

const app = useAppStore()
const system = useSystemStore()
const projects = useProjectsStore()
onMounted(() => projects.loadStatistics())
const corePaths = ['/projects', '/changes', '/dependencies', '/knowledge', '/llm', '/risks', '/testing']
const features = corePaths.map((path) => navigation.find((item) => item.path === path))
const featureNames = { '/changes': 'Git 代码变更分析', '/risks': '多 Agent 风险分析', '/testing': '智能测试管理' }
const architecture = [
  ['代码证据', 'Git Commit · Git Diff · AST'],
  ['影响与知识', 'Dependency Graph · RAG'],
  ['综合判断', 'Multi-Agent · Risk Assessment'],
  ['验证与交付', 'Test Plan · Report'],
]
const lastCheck = computed(() => system.lastCheckedAt
  ? new Intl.DateTimeFormat('zh-CN', { dateStyle: 'short', timeStyle: 'medium' })
    .format(new Date(system.lastCheckedAt))
  : '尚未检测')
const probes = computed(() => [
  { id: 'backend', title: '后端服务', icon: Cpu, status: system.backendStatus,
    error: system.backendError, endpoint: `${apiPrefix}/health`,
    detail: '检查 HTTP 服务是否响应。', success: 'HTTP 服务可以响应请求。' },
  { id: 'database', title: 'SQLite 数据库', icon: Coin, status: system.databaseStatus,
    error: system.databaseError, endpoint: `${apiPrefix}/health/database`,
    detail: '独立检查数据库连接。', success: '数据库连接检查通过。' },
])
</script>

<template>
  <PageHeader :title="app.appName" description="智能代码变更风险分析与测试辅助系统">
    <template #context>
      <div class="release-line"><span>本地工作台</span>
        <span class="mono">v{{ app.appVersion }}</span></div>
    </template>
  </PageHeader>

  <ReportOverview />

  <section class="panel health-panel" aria-labelledby="health-heading">
    <div class="section-heading">
      <div>
        <h2 id="health-heading">系统连接</h2>
        <p>最近检测 <time :datetime="system.lastCheckedAt || undefined" class="mono">{{ lastCheck }}</time></p>
      </div>
      <el-button :icon="Refresh" :loading="system.checking" @click="system.refreshSystemStatus()">
        重新检测
      </el-button>
    </div>
    <div class="connection" aria-live="polite" :aria-busy="system.checking">
      <div class="connection-origin">
        <el-icon class="node-icon"><Monitor /></el-icon>
        <div><strong>本地工作台</strong><span class="mono">Vue · Vite Proxy</span></div>
      </div>
      <div class="connection-wire" aria-hidden="true"><el-icon><Connection /></el-icon></div>
      <article v-for="probe in probes" :key="probe.id" class="probe" :data-probe="probe.id">
        <div class="probe-heading">
          <el-icon class="node-icon"><component :is="probe.icon" /></el-icon>
          <h3>{{ probe.title }}</h3>
          <StatusTag :status="probe.status" />
        </div>
        <code class="endpoint">GET {{ probe.endpoint }}</code>
        <p :class="{ 'probe-error': probe.error }">
          {{ probe.error?.message || (probe.status === 'healthy' ? probe.success : probe.detail) }}
        </p>
      </article>
    </div>
  </section>

  <ProjectStats />
  <RecentComparisons />
  <RecentStructures />
  <DependencyHistory compact />

  <section class="features" aria-labelledby="features-heading">
    <div class="section-heading">
      <div><h2 id="features-heading">核心功能</h2><p>按开发阶段陆续开放。</p></div>
    </div>
    <div class="feature-grid">
      <RouterLink v-for="feature in features" :key="feature.path" :to="feature.path" class="feature">
        <el-icon class="node-icon"><component :is="feature.icon" /></el-icon>
        <div><h3>{{ featureNames[feature.path] || feature.title }}</h3><p>{{ feature.description }}</p></div>
        <span class="future-label">{{ feature.available ? '已开放' : '待开发' }}</span>
      </RouterLink>
    </div>
  </section>

  <section class="panel architecture" aria-labelledby="arch-heading">
    <div class="section-heading"><div><h2 id="arch-heading">分析流程</h2>
      <p>已开放提交与差异读取，后续分析按阶段交付。</p></div></div>
    <ol class="pipeline">
      <li v-for="[title, detail] in architecture" :key="title">
        <strong>{{ title }}</strong><span class="mono">{{ detail }}</span>
      </li>
    </ol>
  </section>
</template>
