<script setup>
import { computed, onMounted, onUnmounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElButton, ElProgress } from 'element-plus'
import * as api from '../../api/agentWorkflow.js'
import { getComparisons } from '../../api/changes.js'
import { getComparisonDependencies } from '../../api/dependencies.js'
import { listKnowledge } from '../../api/knowledge.js'
import { getProjects } from '../../api/projects.js'
import { getStructureAnalyses } from '../../api/structures.js'
import WorkflowGraph from '../../components/agents/WorkflowGraph.vue'
import RiskNarrative from '../../components/risk/RiskNarrative.vue'
import StatusTag from '../../components/common/StatusTag.vue'
import { numericContext, useReportContext } from '../../stores/reportContext.js'
import { finished, useAgentWorkflowStore, workflowActive } from '../../stores/agentWorkflow.js'
import '../../assets/styles/workflow.css'

const route = useRoute()
const router = useRouter()
const store = useAgentWorkflowStore()
const context = useReportContext()
const tab = ref('execute')
const sections = { execute: '执行分析', history: '工作流历史', agents: '角色权限' }
const projectRows = ref([])
const comparisons = ref([])
const structures = ref([])
const dependencies = ref([])
const knowledge = ref([])
const agents = ref([])
const runs = ref({ items: [], counts: {}, total: 0 })
const page = ref(1)
const error = ref('')
const pending = ref(false)
const ready = ref(false)
const form = reactive({ project: '', comparison: '', structure: '', dependency: '', kb: '', question: '', consent: false, embedding: false, pause: false, specialists: [] })
const comparison = computed(() => comparisons.value.find((row) => row.comparison_id === form.comparison))
const current = computed(() => store.selection)
const report = computed(() => current.value?.report)
const planned = computed(() => report.value?.analysis_plan || store.agentStates.supervisor?.result?.result)
const statusLabel = {
  PENDING: '待执行', RUNNING: '运行中', PAUSED: '等待复核', COMPLETED: '已完成',
  PARTIAL: '部分完成', FAILED: '失败', CANCELLED: '已取消',
}
const usageCount = computed(() => store.usage?.total_tokens)
const lastCheckpoint = computed(() => store.checkpoints[0])
const actions = computed(() => [
  ['全部', runs.value.total],
  ['运行中', (runs.value.counts.PENDING || 0) + (runs.value.counts.RUNNING || 0)],
  ['已完成', runs.value.counts.COMPLETED || 0],
  ['失败', runs.value.counts.FAILED || 0],
])

async function loadHistory() {
  try { runs.value = await api.listWorkflows(page.value) }
  catch (problem) { error.value = problem.message }
}

async function openRun(id) {
  tab.value = 'execute'
  if (route.query.run !== id) await router.replace({ query: { run: id } })
  else follow(id)
}

async function follow(id) {
  await store.watchRun(id)
  if (route.query.run === id) await loadHistory()
}

watch(() => route.query.run, (id) => {
  if (typeof id === 'string') follow(id)
})
watch(() => [route.query.project, route.query.comparison], ([project, comparison]) => {
  if (route.query.run) return
  const id = numericContext(project)
  if (form.project !== id) form.project = id
  else if (comparisons.value.some((row) => String(row.comparison_id) === comparison)) {
    form.comparison = Number(comparison)
  }
}, { immediate:true })
watch(() => form.project, async (id) => {
  form.comparison = ''
  form.kb = ''
  comparisons.value = []
  knowledge.value = []
  if (!route.query.run) context.select(id, projectRows.value.find((row) => row.id === Number(id))?.name)
  if (!id) return
  try {
    const [history, bases] = await Promise.all([
      getComparisons({ project_id: id, page_size: 100 }),
      listKnowledge({ project_id: id, page_size: 100 }),
    ])
    if (form.project !== id) return
    comparisons.value = history.items.filter((row) => ['completed', 'partial'].includes(row.status))
    knowledge.value = bases.items
    const selected = comparisons.value.find((row) => String(row.comparison_id) === route.query.comparison)
    if (selected) form.comparison = selected.comparison_id
  } catch (problem) { if (form.project === id) error.value = problem.message }
}, { immediate:true })
watch(() => form.comparison, async (id) => {
  form.structure = ''
  form.dependency = ''
  structures.value = []
  dependencies.value = []
  if (!id) return
  if (!route.query.run && comparison.value) context.selectComparison(comparison.value)
  try {
    const [ast, graph] = await Promise.all([
      getStructureAnalyses(id, { page_size: 100 }),
      getComparisonDependencies(id, { page_size: 100 }),
    ])
    if (form.comparison !== id) return
    structures.value = ast.items
    dependencies.value = graph.items
  } catch (problem) { if (form.comparison === id) error.value = problem.message }
})
watch(() => form.dependency, (id) => {
  const record = dependencies.value.find((row) => row.id === id)
  if (record) form.structure = record.structure_analysis_id
})

onMounted(async () => {
  if (typeof route.query.run === 'string') follow(route.query.run)
  await loadHistory()
  try {
    const [projects, roles] = await Promise.all([getProjects({ page_size: 100 }), api.listAgents()])
    projectRows.value = projects.items
    agents.value = roles.items
  } catch (problem) { error.value = problem.message }
  finally { ready.value = true }
})
onUnmounted(store.stop)

async function start() {
  if (!comparison.value || !form.consent || pending.value) return
  pending.value = true
  error.value = ''
  try {
    const row = await api.startWorkflow({
      project_id: form.project, comparison_id: form.comparison, commit_sha: comparison.value.target_commit_sha,
      ...(form.structure ? { structure_analysis_id: form.structure } : {}),
      ...(form.dependency ? { dependency_analysis_id: form.dependency } : {}),
      ...(form.kb ? { knowledge_base_id: form.kb } : {}),
      ...(form.question.trim() ? { question: form.question.trim() } : {}),
      agents: form.specialists, allow_external_context: true,
      allow_external_embedding: form.embedding, pause_for_review: form.pause,
    })
    await openRun(row.id)
  } catch (problem) { error.value = problem.message }
  finally { pending.value = false }
}

async function control(decision) {
  const id = current.value.id
  pending.value = true
  error.value = ''
  try {
    if (decision === 'cancel') await api.cancelWorkflow(id)
    else await api.resumeWorkflow(id, decision)
    if (route.query.run === id) follow(id)
  } catch (problem) { error.value = problem.message }
  finally { pending.value = false }
}

function selectTab(name) {
  tab.value = name
  if (name === 'history') loadHistory()
}
async function changePage(amount) {
  page.value += amount
  await loadHistory()
}
function timestamp(value) {
  if (!value) return '—'
  const input = /(?:Z|[+-]\d\d:\d\d)$/.test(value) ? value : value + 'Z'
  return new Date(input).toLocaleString('zh-CN', { dateStyle: 'short', timeStyle: 'medium' })
}
</script>

<template>
  <nav class="workflow-tabs" aria-label="工作流工作台">
    <button v-for="(label, key) in sections" :key="key" type="button" :aria-pressed="tab === key" @click="selectTab(key)">{{ label }}</button>
  </nav>
  <el-alert v-if="error || store.error" :title="error || store.error" type="error" show-icon :closable="false" />
  <div v-if="tab === 'execute'" class="workflow-split">
    <section class="panel workflow-panel" aria-label="启动分析">
      <h2>分析范围</h2>
      <form class="workflow-stack" @submit.prevent="start">
        <label>项目
          <select v-model="form.project" aria-label="项目" required><option value="">选择项目</option>
            <option v-for="row in projectRows" :key="row.id" :value="row.id">{{ row.name }}</option>
          </select>
        </label>
        <label>Git 比较
          <select v-model="form.comparison" aria-label="Git 比较" :disabled="!form.project" required><option value="">选择已完成的比较</option>
            <option v-for="row in comparisons" :key="row.comparison_id" :value="row.comparison_id">#{{ row.comparison_id }} · {{ row.target_commit_sha.slice(0, 12) }}</option>
          </select>
        </label>
        <code v-if="comparison">{{ comparison.target_commit_sha }}</code>
        <label>结构分析
          <select v-model="form.structure" aria-label="结构分析" :disabled="Boolean(form.dependency)"><option value="">未选</option>
            <option v-for="row in structures" :key="row.id" :value="row.id">#{{ row.id }}</option>
          </select>
        </label>
        <label>依赖分析
          <select v-model="form.dependency" aria-label="依赖分析"><option value="">未选</option>
            <option v-for="row in dependencies" :key="row.id" :value="row.id">#{{ row.id }}</option>
          </select>
        </label>
        <label>知识库
          <select v-model="form.kb" aria-label="知识库"><option value="">未选</option>
            <option v-for="row in knowledge" :key="row.id" :value="row.id">{{ row.name }}</option>
          </select>
        </label>
        <label>分析重点 <textarea v-model="form.question" maxlength="1000" placeholder="例如查看这次变更的依赖影响" /></label>
        <details>
          <summary>指定专业角色</summary>
          <fieldset>
            <legend>留空由主管分配</legend>
            <label v-for="item in agents.filter((row) => row.enabled && row.allowed_tools.length)" :key="item.name" class="workflow-check">
              <input v-model="form.specialists" type="checkbox" :value="item.name"> {{ item.label }}
            </label>
          </fieldset>
        </details>
        <label class="workflow-check"><input v-model="form.pause" type="checkbox"> 完成自动复核后等待人工确认</label>
        <label class="workflow-check"><input v-model="form.consent" type="checkbox" required> 授权将当前历史版本中选定的证据发给配置的对话模型</label>
        <label v-if="form.kb" class="workflow-check"><input v-model="form.embedding" type="checkbox"> 若该知识库使用远程向量服务，允许发送检索问题</label>
        <ElButton type="primary" native-type="submit" :disabled="!ready || !comparison || !form.consent" :loading="pending">启动工作流</ElButton>
      </form>
    </section>

    <div class="workflow-stack">
      <section class="panel workflow-panel" aria-label="执行进度">
        <h2>执行进度</h2>
        <p v-if="store.loading">正在读取工作流…</p>
        <p v-else-if="!current">启动分析或从历史打开一次工作流。</p>
        <template v-if="current">
          <p><StatusTag :status="current.status" :label="statusLabel[current.status]" /> · 项目 #{{ current.project_id }} · 比较 #{{ current.comparison_id }}</p>
          <p><code>{{ current.commit_sha }}</code></p>
          <ElProgress :percentage="current.progress" />
          <p>模型用量 <strong>{{ usageCount ?? '—' }}</strong> Token · {{ current.duration_ms == null ? '—' : current.duration_ms + ' ms' }}</p>
          <p v-if="current.error_code"><code>{{ current.error_code }}</code></p>
          <div class="workflow-actions">
            <ElButton v-if="current.status === 'PAUSED'" :disabled="pending" type="primary" @click="control('approve')">继续并生成结果</ElButton>
            <ElButton v-if="current.status === 'PAUSED'" :disabled="pending" @click="control('finish_partial')">按部分结果结束</ElButton>
            <ElButton v-if="current.status === 'FAILED' && lastCheckpoint?.next?.length" :disabled="pending" @click="control('retry')">从检查点恢复</ElButton>
            <ElButton v-if="workflowActive(current.status) || current.status === 'PAUSED'" :disabled="pending" @click="control('cancel')">取消工作流</ElButton>
            <ElButton v-if="store.error" @click="follow(current.id)">重新连接</ElButton>
          </div>
        </template>
      </section>
      <WorkflowGraph :agents="agents" :states="store.agentStates" :plan="planned" :ended="finished(current?.status)" />
      <section v-if="current" class="panel workflow-panel workflow-stack" aria-label="执行记录">
        <div>
          <h2>执行记录</h2>
          <p v-if="!store.events.length">暂无事件。</p>
          <ol class="workflow-events workflow-timeline">
            <li v-for="item in [...store.events].reverse()" :key="item.event_id">
              <time>{{ timestamp(item.timestamp) }}</time> · {{ item.message }}
              <small v-if="item.node_name"> · {{ item.node_name }}</small>
            </li>
          </ol>
        </div>
        <details v-if="store.checkpoints.length">
          <summary>检查点（最近 {{ store.checkpoints.length }} 条）</summary>
          <ol class="workflow-events">
            <li v-for="saved in store.checkpoints" :key="saved.checkpoint_id">
              第 {{ saved.step }} 步 · {{ timestamp(saved.created_at) }}<span v-if="saved.interrupted"> · 等待输入</span>
            </li>
          </ol>
        </details>
        <details v-for="agent in store.executions.filter((row) => row.result?.result)" :key="agent.agent_name + '-' + agent.attempt">
          <summary>{{ agents.find((item) => item.name === agent.agent_name)?.label || agent.agent_name }} · {{ statusLabel[agent.status] || agent.status }} · 第 {{ agent.attempt + 1 }} 次</summary>
          <pre>{{ JSON.stringify(agent.result.result, null, 2) }}</pre>
        </details>
      </section>
      <section v-if="report" class="panel workflow-panel workflow-details" aria-label="分析结果">
        <h2>{{ current.status === 'PAUSED' ? '待复核结果' : '分析结果' }}</h2>
        <p v-if="report.review_result">
          <strong>{{ report.review_result.passed ? '自动复核通过' : '自动复核未通过' }}</strong>
          · 人工复核参考 · {{ report.review_result.summary }}
        </p>
        <strong>通过复核的风险</strong>
        <p v-if="!report.risk_findings.length">没有通过出处校验和复核的风险条目。</p>
        <ul v-else class="workflow-findings">
          <li v-for="finding in report.risk_findings" :key="finding.finding_id">
            <strong>{{ finding.severity }} · {{ finding.title }}</strong>
            <RiskNarrative :finding="finding" />
            <p>{{ finding.basis }}</p>
            <a v-for="reference in finding.evidence_refs" :key="reference" :href="'#' + reference">{{ reference }} </a>
          </li>
        </ul>
        <details v-if="Object.keys(report.risk_review_reasons || {}).length">
          <summary>未发布的候选风险</summary>
          <ul>
            <li v-for="(reason, id) in report.risk_review_reasons" :key="id">
              <code>{{ id }}</code> · {{ reason }}
            </li>
          </ul>
        </details>
        <strong>证据</strong>
        <ul class="workflow-findings">
          <li v-for="item in report.evidence_registry" :id="item.evidence_id" :key="item.evidence_id">
            <strong>{{ item.source_type }}</strong> · {{ item.file_path || item.content_summary }}
            <p><code>{{ item.evidence_id }}</code> · 来源 {{ item.source_id }}</p>
            <ul v-if="item.metadata?.diff_reference?.locations?.length">
              <li v-for="(location, index) in item.metadata.diff_reference.locations" :key="index">
                {{ location.side === 'base' ? '基准' : '目标' }} · {{ location.file_path }}
                · L{{ location.start_line }}–{{ location.end_line }} · <code>{{ location.commit_sha }}</code>
              </li>
            </ul>
          </li>
        </ul>
        <details v-if="report.limitations.length"><summary>分析限制</summary><ul><li v-for="note in report.limitations" :key="note">{{ note }}</li></ul></details>
      </section>
    </div>
  </div>
  <section v-else-if="tab === 'history'" class="panel workflow-panel workflow-stack" aria-label="工作流历史">
    <ul class="workflow-metrics"><li v-for="[label, value] in actions" :key="label"><strong>{{ value }}</strong>{{ label }}</li></ul>
    <p v-if="!runs.items.length">当前浏览器还没有工作流记录。</p>
    <ul v-else class="workflow-history">
      <li v-for="run in runs.items" :key="run.id">
        <button type="button" :aria-current="run.id === current?.id" @click="openRun(run.id)">
          {{ statusLabel[run.status] }} · 项目 #{{ run.project_id }} · 比较 #{{ run.comparison_id }} · {{ timestamp(run.created_at) }}
        </button>
      </li>
    </ul>
    <div class="workflow-actions">
      <ElButton :disabled="page <= 1" @click="changePage(-1)">上一页</ElButton>
      <ElButton :disabled="page * 20 >= runs.total" @click="changePage(1)">下一页</ElButton>
    </div>
  </section>
  <section v-else class="workflow-grid" aria-label="角色权限">
    <article v-for="agent in agents" :key="agent.name" class="panel workflow-panel">
      <h3>{{ agent.label }}</h3>
      <p>{{ agent.description }}</p>
      <p><code>{{ agent.prompt_id }}</code> · v{{ agent.prompt_version }} · {{ agent.enabled ? '已启用' : '已禁用' }}</p>
      <ul v-if="agent.allowed_tools.length"><li v-for="tool in agent.allowed_tools" :key="tool"><code>{{ tool }}</code></li></ul>
      <p v-else>无业务工具权限。</p>
    </article>
  </section>
</template>
