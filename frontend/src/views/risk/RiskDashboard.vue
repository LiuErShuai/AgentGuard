<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import * as api from '../../api/riskAssessment.js'
import { listWorkflows } from '../../api/agentWorkflow.js'
import RiskChart from '../../components/risk/RiskChart.vue'
import RiskNarrative from '../../components/risk/RiskNarrative.vue'
import StatusTag from '../../components/common/StatusTag.vue'
import RiskEvidenceGraph from '../../components/risk/RiskEvidenceGraph.vue'
import { selectableBaseline, useRiskAssessmentStore } from '../../stores/riskAssessment.js'
import { numericContext, useReportContext } from '../../stores/reportContext.js'
import '../../assets/styles/risk.css'

const route = useRoute()
const context = useReportContext()
const project = computed(() => numericContext(route.query.project))
const router = useRouter()
const store = useRiskAssessmentStore()
const workflows = ref([])
const workflowPage = ref(1)
const workflowTotal = ref(0)
const rules = ref([])
const workflowId = ref('')
const chartPage = ref(1)
const error = ref('')
const busy = ref(false)
const ai = ref(false)
const tab = ref('overview')
const findingId = ref('')
const reportId = ref('')
const reportFormat = ref('json')
const reportText = ref('')
const historyId = ref('')
const loadingPreview = ref(false)
const selection = computed(() => store.selected)
const data = computed(() => selection.value?.result)
const activeWorkflow = computed(() => workflows.value.find((row) => row.id === workflowId.value))
const finding = computed(() => data.value?.findings.find((row) => row.finding_id === findingId.value))
const proof = computed(() => data.value?.evidence.filter((row) => finding.value?.evidence_refs.includes(row.evidence_id)) || [])
const recs = computed(() => data.value?.recommendations.filter((row) => !finding.value || row.finding_id === findingId.value) || [])
const comparisons = computed(() => store.list.items.filter((prev) => selectableBaseline(selection.value, prev)))
const filters = { overview: '评估概览', evidence: '风险与证据', history: '历史比较', reports: '报告', rules: '规则目录' }
const dimensionLabels = { change: '代码变更', dependency: '依赖影响', security: '安全敏感度', test: '测试覆盖', evidence: '证据质量' }
const categoryLabels = { LOGIC_CHANGE: '业务逻辑', DEPENDENCY_IMPACT: '依赖影响', API_CHANGE: '接口变更',
  DATA_CHANGE: '数据变更', SECURITY_CHANGE: '安全敏感', TEST_GAP: '测试覆盖', CONFIG_CHANGE: '配置变更', UNKNOWN: '未知' }
const transitionLabels = { NEW: '新增', PERSISTING: '持续存在', NOT_OBSERVED: '本次未观察到', REGRESSED: '再次出现' }

const categoryChart = computed(() => {
  const items = Object.entries(data.value?.stats.categories || {})
  return {
    grid: { top: 15, right: 28, bottom: 30, left: 95 },
    tooltip: { trigger: 'axis', renderMode: 'richText' },
    xAxis: { type: 'value', minInterval: 1 },
    yAxis: { type: 'category', data: items.map(([key]) => categoryLabels[key] || key) },
    series: [{ type: 'bar', data: items.map(([, count]) => count), itemStyle: { color: '#277587' } }],
  }
})
const trend = computed(() => {
  const records = [...store.list.items].filter((row) => row.project_id === selection.value?.project_id).reverse()
  return {
    grid: { top: 15, right: 24, bottom: 35, left: 44 },
    tooltip: { trigger: 'axis', renderMode: 'richText' },
    xAxis: { type: 'category', data: records.map((row) => row.commit_sha.slice(0, 7)) },
    yAxis: { type: 'value', min: 0, max: 100 },
    series: [{ type: 'line', data: records.map((row) => row.score), itemStyle: { color: '#944e34' } }],
  }
})

onMounted(async () => {
  const id = project.value
  try {
    const [, catalog] = await Promise.all([loadWorkflows(1), api.getRuleCatalog(), store.refresh(1, project.value)])
    rules.value = catalog.items
    if (route.path === '/risks' && project.value === id) {
      if (typeof route.query.assessment === 'string') store.select(route.query.assessment)
      else if (store.list.items[0]) open(store.list.items[0].id)
    }
  } catch (problem) { error.value = problem.message }
})
watch(selection, (row) => {
  if (!row || route.query.assessment !== row.id) return
  context.select(row.project_id)
  if (String(row.comparison_id) !== context.comparison) context.setComparison(row.comparison_id,'',row.commit_sha)
})
watch(project, async (id) => {
  workflowId.value = ''
  workflows.value = []
  chartPage.value = 1
  workflowPage.value = 1
  store.list = { items: [], total: 0 }
  try { await Promise.all([loadWorkflows(1), store.refresh(1, id)]) }
  catch (problem) { if (project.value === id) error.value = problem.message }
})
watch(() => route.query.assessment, (id) => {
  findingId.value = ''
  reportId.value = ''
  reportText.value = ''
  historyId.value = ''
  if (typeof id === 'string') store.select(id)
})
watch(() => store.reports, (rows) => {
  if (!rows.some((row) => row.id === reportId.value)) reportId.value = rows[0]?.id || ''
})
watch([reportId, reportFormat], async ([id, format]) => {
  reportText.value = ''
  if (!id) return
  loadingPreview.value = true
  try {
    const text = await api.previewReport(id, format)
    if (reportId.value === id && reportFormat.value === format) reportText.value = text
  } catch (problem) {
    if (reportId.value === id && reportFormat.value === format) error.value = problem.message
  } finally {
    if (reportId.value === id && reportFormat.value === format) loadingPreview.value = false
  }
})

async function open(id) {
  if (route.query.assessment !== id) await router.replace({ query: { ...route.query,assessment: id } })
  else await store.select(id)
}

async function evaluate() {
  const run = activeWorkflow.value
  if (!run || busy.value) return
  busy.value = true
  error.value = ''
  try {
    const assessed = await api.startAssessment({
      workflow_run_id: run.id, project_id: run.project_id, comparison_id: run.comparison_id,
      commit_sha: run.commit_sha, allow_ai_explanation: ai.value,
    })
    chartPage.value = 1
    await store.refresh(1, project.value)
    tab.value = 'overview'
    await open(assessed.id)
  } catch (problem) { error.value = problem.message }
  finally { busy.value = false }
}

async function turnPage(next) {
  try {
    await store.refresh(next, project.value)
    chartPage.value = next
  } catch (problem) { error.value = problem.message }
}

async function loadWorkflows(page) {
  const id = project.value
  try {
    const runs = await listWorkflows(page, id)
    if (project.value !== id) return
    workflows.value = runs.items.filter((row) => ['COMPLETED', 'PARTIAL'].includes(row.status))
    if (!workflows.value.some((row) => row.id === workflowId.value)) workflowId.value = ''
    workflowPage.value = page
    workflowTotal.value = runs.total
  } catch (problem) { error.value = problem.message }
}

async function generate() {
  busy.value = true
  error.value = ''
  try {
    const item = await store.createReport()
    if (item) reportId.value = item.id
  } catch (problem) { error.value = problem.message }
  finally { busy.value = false }
}

async function download() {
  try {
    const blob = await api.downloadReport(reportId.value, reportFormat.value)
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = 'agentguard-risk-' + reportId.value + '.' + ({ json: 'json', markdown: 'md', html: 'html' }[reportFormat.value])
    link.click()
    setTimeout(() => URL.revokeObjectURL(url), 1000)
  } catch (problem) { error.value = problem.message }
}
</script>

<template>
  <div class="risk-page">
    <el-alert v-if="error || store.error" :title="error || store.error" type="error" show-icon :closable="false" />
    <aside class="risk-rail">
      <section class="panel risk-panel" aria-label="启动风险评估">
        <h2>风险评估</h2>
        <form class="risk-stack" @submit.prevent="evaluate">
          <label>工作流
            <select v-model="workflowId" aria-label="工作流">
              <option value="">选择已生成报告的运行</option>
              <option v-for="row in workflows" :key="row.id" :value="row.id">
                项目 #{{ row.project_id }} · 比较 #{{ row.comparison_id }} · {{ row.commit_sha.slice(0, 9) }}
              </option>
            </select>
          </label>
          <div v-if="workflowTotal > 20" class="risk-actions" aria-label="工作流分页">
            <el-button :disabled="workflowPage === 1" @click="loadWorkflows(workflowPage - 1)">较新运行</el-button>
            <el-button :disabled="workflowPage * 20 >= workflowTotal" @click="loadWorkflows(workflowPage + 1)">较早运行</el-button>
          </div>
          <code v-if="activeWorkflow">{{ activeWorkflow.commit_sha }}</code>
          <label class="risk-check"><input v-model="ai" type="checkbox"> 允许发送风险与证据编号，获取 AI 复核重点</label>
          <el-button native-type="submit" type="primary" :loading="busy" :disabled="!activeWorkflow">生成风险评估</el-button>
        </form>
      </section>
      <section class="panel risk-panel" aria-label="最近评估">
        <h2>最近评估</h2>
        <p v-if="!store.list.items.length" class="risk-muted">当前浏览器暂无评估。</p>
        <ol class="risk-rows">
          <li v-for="row in store.list.items" :key="row.id">
            <button type="button" :aria-current="selection?.id === row.id" @click="open(row.id)">
              <strong>{{ row.project_name }}</strong><span> · {{ row.severity }}</span>
              <code>{{ row.commit_sha.slice(0, 10) }}</code>
            </button>
          </li>
        </ol>
        <div class="risk-actions">
          <el-button :disabled="chartPage === 1" @click="turnPage(chartPage - 1)">上一页</el-button>
          <el-button :disabled="chartPage * 20 >= store.list.total" @click="turnPage(chartPage + 1)">下一页</el-button>
        </div>
      </section>
    </aside>

    <main class="risk-stack">
      <nav class="risk-tabs" aria-label="风险工作台">
        <button v-for="(label, id) in filters" :key="id" type="button" :aria-pressed="tab === id" @click="tab = id">{{ label }}</button>
      </nav>
      <p v-if="store.pending" role="status">正在读取评估…</p>
      <section v-if="tab === 'rules'" class="panel risk-panel" aria-label="规则目录">
        <h2>确定性规则</h2>
        <ul class="risk-rows"><li v-for="rule in rules" :key="rule.rule_id">
          <code>{{ rule.rule_id }}</code> · {{ rule.name }} · v{{ rule.rule_version }} · {{ rule.enabled ? '启用' : '停用' }}
        </li></ul>
      </section>
      <section v-else-if="!selection" class="panel risk-panel"><p>选择一项工作流，或打开已保存的风险评估。</p></section>
      <template v-else>
        <section class="risk-score" aria-label="风险评分">
          <div><div class="risk-score-number">{{ selection.score ?? '未知' }}</div><small>风险评分 / 100</small></div>
          <div class="risk-score-meta">
            <h2>{{ selection.project_name }}</h2>
            <p>{{ selection.severity }} · <StatusTag :status="selection.status" /> · {{ selection.confidence }} 可信度</p>
            <code>{{ selection.commit_sha }}</code>
          </div>
          <dl><dt>高与严重风险</dt><dd>{{ data.stats.severity.HIGH + data.stats.severity.CRITICAL }}</dd><dt>证据</dt><dd>{{ data.evidence.length }}</dd></dl>
        </section>

        <template v-if="tab === 'overview'">
          <section class="panel risk-panel" aria-label="评分依据">
            <h2>评分依据</h2>
            <div class="risk-dimensions">
              <div v-for="item in data.scoring.calculation" :key="item.dimension">
                <span>{{ dimensionLabels[item.dimension] }}</span><strong>{{ item.score ?? '未知' }}</strong>
                <meter v-if="item.score !== null" :value="item.score" min="0" max="100" />
                <small>原权重 {{ item.weight }}% · 有效权重 {{ Number(item.effective_weight.toFixed(2)) }}%</small>
              </div>
            </div>
            <ul v-if="data.scoring.adjustments.length"><li v-for="row in data.scoring.adjustments" :key="row">{{ row }}</li></ul>
          </section>
          <div class="risk-columns">
            <section class="panel risk-panel" aria-label="风险分类"><h2>风险分类</h2><RiskChart :options="categoryChart" label="类别分布图" /></section>
            <section class="panel risk-panel" aria-label="评分趋势"><h2>评分趋势</h2><RiskChart :options="trend" label="评分趋势图" /></section>
          </div>
          <section class="panel risk-panel" aria-label="影响范围">
            <h2>影响范围</h2>
            <ul class="risk-rows"><li v-for="row in data.affected_files.slice(0, 12)" :key="row.path">{{ row.path }} · {{ row.severity }} · {{ row.count }} 项关联风险</li></ul>
            <ul class="risk-rows"><li v-for="row in data.affected_modules.slice(0, 12)" :key="row.ref">{{ row.module }} · {{ row.impact_type }} · {{ row.path_names.join(' → ') }}</li></ul>
            <p v-if="!data.affected_files.length && !data.affected_modules.length">暂无可显示的影响明细。</p>
            <p>测试覆盖 {{ data.test_impact.status }} · {{ data.test_impact.candidate_files.length }} 个候选测试</p>
          </section>
        </template>

        <template v-if="tab === 'evidence'">
          <section class="panel risk-panel risk-stack" aria-label="风险条目">
            <h2>风险条目</h2>
            <label>在图中聚焦
              <select v-model="findingId" aria-label="在图中聚焦">
                <option value="">显示全部风险</option>
                <option v-for="item in data.findings" :key="item.finding_id" :value="item.finding_id">{{ item.title }} · {{ item.score.severity }}</option>
              </select>
            </label>
            <p v-if="!data.findings.length">当前评估没有可展示的风险条目。</p>
            <div v-if="finding" class="risk-note" aria-label="风险详情">
              <h3>{{ finding.title }} · {{ finding.score.severity }}</h3>
              <p>{{ finding.category }} · 分数 {{ finding.score.score ?? '未知' }} · {{ finding.confidence.level }} 可信度</p>
              <p>{{ finding.source_agents.join('、') }}</p>
              <RiskNarrative :finding="finding" />
              <ul><li v-for="(line, index) in finding.explanation" :key="index">{{ line }}</li></ul>
              <ul class="risk-rows"><li v-for="item in proof" :key="item.evidence_id">
                <code>{{ item.evidence_id }}</code> · {{ item.source_type }} · {{ item.file_path || item.content_summary }}
              </li></ul>
            </div>
            <RiskEvidenceGraph :graph="store.graph" :finding-id="findingId" />
          </section>
          <section class="panel risk-panel" aria-label="验证建议"><h2>验证建议</h2>
            <p v-if="!recs.length">暂无建议。</p>
            <details v-for="rec in recs" :key="rec.recommendation_id">
              <summary>{{ rec.priority }} · {{ rec.description }}</summary>
              <ol><li v-for="line in rec.verification_steps" :key="line">{{ line }}</li></ol>
            </details>
          </section>
        </template>

        <section v-if="tab === 'history'" class="panel risk-panel risk-stack" aria-label="历史比较结果">
          <h2>历史比较</h2>
          <label>基线
            <select v-model="historyId" aria-label="基线" @change="store.compare(historyId)">
              <option value="">最近一个不同提交</option>
              <option v-for="row in comparisons" :key="row.id" :value="row.id">{{ row.commit_sha.slice(0, 12) }}</option>
            </select>
          </label>
          <p v-if="!store.history?.previous">同项目暂无可比较的历史评估。</p>
          <template v-else>
            <p><code>{{ store.history.previous.commit_sha }}</code> → <code>{{ selection.commit_sha }}</code></p>
            <ul class="risk-rows"><li v-for="row in store.history.items" :key="row.fingerprint">
              <strong>{{ transitionLabels[row.transition] }}</strong> · {{ row.title }}
              <span> · {{ row.previous_severity || '—' }} → {{ row.current_severity || '—' }}</span>
              <small v-if="row.transition === 'NOT_OBSERVED'"> · 解决状态待验证</small>
            </li></ul>
          </template>
        </section>

        <section v-if="tab === 'reports'" class="panel risk-panel risk-stack" aria-label="报告阅览">
          <h2>风险报告</h2>
          <div class="risk-actions">
            <el-button type="primary" :loading="busy" @click="generate">生成报告</el-button>
            <el-button :disabled="!reportId" @click="download">下载报告</el-button>
          </div>
          <div v-if="store.reports.length" class="risk-columns">
            <label>报告版本<select v-model="reportId" aria-label="报告版本">
              <option v-for="item in store.reports" :key="item.id" :value="item.id">v{{ item.version }} · 模板 {{ item.template_version }}</option>
            </select></label>
            <label>报告格式<select v-model="reportFormat" aria-label="报告格式">
              <option value="json">JSON</option><option value="markdown">Markdown</option><option value="html">HTML</option>
            </select></label>
          </div>
          <p v-if="loadingPreview" role="status">正在读取报告…</p>
          <iframe v-else-if="reportText && reportFormat === 'html'" title="HTML 风险报告预览" sandbox="" :srcdoc="reportText" />
          <pre v-else-if="reportText" aria-label="报告正文">{{ reportText }}</pre>
          <p v-else class="risk-muted">生成报告后可预览和下载。</p>
        </section>
        <details class="panel risk-panel" v-if="data.limitations.length">
          <summary>评估限制（{{ data.limitations.length }}）</summary>
          <ul><li v-for="line in data.limitations" :key="line">{{ line }}</li></ul>
        </details>
      </template>
    </main>
  </div>
</template>
