<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { ElEmpty, ElInput, ElProgress } from 'element-plus'
import { useRoute, useRouter } from 'vue-router'
import { init } from 'echarts/core'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { LineChart } from 'echarts/charts'
import { GridComponent, TooltipComponent } from 'echarts/components'
import { useApprovalStore } from '../../stores/approvals.js'
import { useTaskStore } from '../../stores/tasks.js'
import { numericContext, useReportContext } from '../../stores/reportContext.js'
import StatusTag from '../../components/common/StatusTag.vue'
import './task-center.css'

use([CanvasRenderer, LineChart, GridComponent, TooltipComponent])
const auth = useApprovalStore()
const tasks = useTaskStore()
const context = useReportContext()
const route = useRoute()
const router = useRouter()
const credential = ref('')
const busy = ref(false)
const error = ref('')
const items = ref([])
const total = ref(0)
const page = ref(1)
const filters = ref({ project_id: '', status: '', task_type: '', priority: '' })
const showCreate = ref(false)
const types = ref([])
const form = ref({ project: '', kind: 'AST_ANALYSIS', scope: '', priority: 'P2', parameters: '{}' })
const current = ref(null)
const sub = ref({})
const data = ref([])
const entryToken = ref('')
const plot = ref(null)
let chart, resize, timer
let detailSequence = 0
let listSequence = 0
const states = {
  QUEUED:'排队', WAITING_DEPENDENCY:'等待依赖', RUNNING:'运行中', WAITING_APPROVAL:'等待审批',
  PAUSED:'已暂停', RETRY_WAITING:'等待重试', CANCELLING:'正在取消', COMPLETED:'已完成',
  PARTIAL:'部分完成', FAILED:'失败', BLOCKED:'受阻', CANCELLED:'已取消', TIMEOUT:'超时', INTERRUPTED:'已中断',
}
const labels = {
  GIT_ANALYSIS:'Git 比较', AST_ANALYSIS:'AST 结构分析', DEPENDENCY_ANALYSIS:'依赖分析',
  KNOWLEDGE_INDEX:'知识库索引', KNOWLEDGE_REBUILD:'重建知识库', LLM_ANALYSIS:'跟踪模型调用',
  AGENT_WORKFLOW:'Agent 工作流', RISK_ASSESSMENT:'风险评估', APPROVAL_WORKFLOW:'跟踪审批',
  REMEDIATION_PLAN:'修复计划', RISK_REASSESSMENT:'静态风险复评',
  PATCH_GENERATION:'生成补丁', PATCH_VALIDATION:'校验补丁', REMEDIATION_EXECUTION:'跟踪 Worktree',
  TEST_PLAN_GENERATION:'独立测试计划', REPORT_GENERATION:'风险报告',
}
const selectedType = computed(() => types.value.find((row) => row.task_type === current.value?.task_type))
const simple = computed(() => ['AST_ANALYSIS', 'TEST_PLAN_GENERATION', 'DEPENDENCY_ANALYSIS'].includes(form.value.kind))
const mayCancel = computed(() => ['QUEUED','WAITING_DEPENDENCY','RETRY_WAITING','PAUSED'].includes(current.value?.status) ||
  (current.value?.status === 'RUNNING' && selectedType.value?.supports_running_cancellation) ||
  (['RUNNING','WAITING_APPROVAL'].includes(current.value?.status) && current.value.result?.observe &&
    selectedType.value?.supports_business_cancellation))
const mayRetry = computed(() => selectedType.value?.retry && ['FAILED','PARTIAL','TIMEOUT','CANCELLED','INTERRUPTED'].includes(current.value?.status) &&
  current.value.attempt_number <= current.value.max_retries)

async function run(action) {
  if (busy.value) return
  busy.value = true
  error.value = ''
  try { await action() }
  catch (problem) { error.value = problem.message }
  finally { busy.value = false }
}

async function list() {
  const sequence = ++listSequence
  const params = Object.fromEntries(Object.entries(filters.value).filter(([, value]) => value !== ''))
  const result = await auth.fetch('/tasks', { ...params, page: page.value, page_size: 15 })
  if (sequence !== listSequence) return
  items.value = result.items
  total.value = result.total
}

async function read(id) {
  const seq = ++detailSequence
  const path = '/tasks/' + encodeURIComponent(id)
  const [row, progress, children, linked, timeline, logs, attempts] = await Promise.all([
    auth.fetch(path), auth.fetch(path+'/progress'), auth.fetch(path+'/children'),
    auth.fetch(path+'/dependencies'), auth.fetch(path+'/events', { page_size:100 }),
    auth.fetch(path+'/logs', { page_size:100 }), auth.fetch(path+'/attempts'),
  ])
  const plan = row.result?.kind === 'comparison_test_plan' ? await auth.fetch(path+'/test-plan') : null
  if (seq !== detailSequence) return
  current.value = row
  sub.value = { progress, children:children.items, dependencies:linked.items, timeline:timeline.items, logs:logs.items, attempts:attempts.items }
  data.value = plan?.items || []
}

async function open(id) {
  await router.replace({ query:{ ...route.query,task:id } })
}

function applyScope() {
  const project = numericContext(route.query.project)
  const permitted = Object.keys(auth.session?.projects || {}).includes(project)
  filters.value.project_id = permitted ? project : ''
  form.value.project = permitted ? project : (Object.keys(auth.session?.projects || {})[0] || '')
  if (route.query.create === 'test-plan') {
    form.value.kind = 'TEST_PLAN_GENERATION'
    showCreate.value = true
  }
  form.value.scope = permitted && form.value.kind !== 'DEPENDENCY_ANALYSIS' ? numericContext(route.query.comparison) : ''
  if (permitted) context.select(project)
}
async function load() {
  if (!auth.session) return
  applyScope()
  const [supported] = await Promise.all([auth.fetch('/tasks/types'), list()])
  types.value = supported.items
  if (typeof route.query.task === 'string') await read(route.query.task)
}

async function signIn() {
  await auth.signIn(credential.value.trim())
  credential.value = ''
  await load()
}

function signOut() {
  auth.signOut()
  detailSequence += 1
  listSequence += 1
  items.value = []
  current.value = null
  error.value = ''
}

const create = () => run(async () => {
  const parameters = simple.value
    ? { [form.value.kind === 'DEPENDENCY_ANALYSIS' ? 'structure_id' : 'comparison_id']: Number(form.value.scope) }
    : JSON.parse(form.value.parameters)
  entryToken.value ||= crypto.randomUUID()
  const item = await auth.postOwned('/tasks', {
    task_type: form.value.kind, project_id: Number(form.value.project), priority: form.value.priority,
    idempotency_key: entryToken.value, parameters,
  })
  entryToken.value = ''
  showCreate.value = false
  await list()
  await open(item.task_id)
})

const operate = (operation) => run(async () => {
  const id = current.value.task_id
  await auth.post('/tasks/' + id + '/' + operation, {})
  await Promise.all([list(), read(id)])
})

onMounted(async () => {
  if (!auth.session) await auth.restore()
  if (auth.session && !busy.value) await run(load)
})
watch(() => route.query.task, (id) => {
  if (auth.session && typeof id === 'string') read(id).catch((problem) => { error.value = problem.message })
  else { detailSequence += 1; current.value = null }
})
watch(() => [route.query.project,route.query.comparison], ([project,comparison], [previousProject,previousComparison]) => {
  if (!auth.session || (project===previousProject && comparison===previousComparison)) return
  applyScope()
  items.value = []
  total.value = 0
  page.value = 1
  list().catch((problem) => { error.value = problem.message })
})
watch(() => tasks.lastEvent, (event) => {
  if (!event) return
  clearTimeout(timer)
  timer = setTimeout(() => {
    list().catch(() => {})
    if (route.query.task) read(route.query.task).catch(() => {})
  }, 300)
})
watch(form, () => { entryToken.value = '' }, { deep:true })
watch(() => tasks.statistics?.daily, async (rows) => {
  await nextTick()
  if (!plot.value || !rows?.length) return
  if (!chart) {
    chart = init(plot.value)
    resize = new ResizeObserver(() => chart.resize())
    resize.observe(plot.value)
  }
  chart.setOption({
    grid:{ left:30, right:12, top:10, bottom:26 },
    xAxis:{ type:'category', data:rows.map((entry) => entry.day.slice(5)), axisLabel:{ color:'#536477' } },
    yAxis:{ type:'value', minInterval:1, axisLabel:{ color:'#536477' } },
    tooltip:{ trigger:'axis' },
    series:[{ type:'line', data:rows.map((entry) => entry.count), lineStyle:{ color:'#1c6680' }, itemStyle:{ color:'#1c6680' }, symbolSize:6 }],
  })
}, { immediate:true })
onBeforeUnmount(() => { clearTimeout(timer); resize?.disconnect(); chart?.dispose(); detailSequence += 1; listSequence += 1 })

const formatTime = (value) => value ? new Intl.DateTimeFormat('zh-CN', { dateStyle:'short', timeStyle:'medium' }).format(new Date(value)) : '—'
</script>

<template>
  <section class="task-center">
    <header class="task-head">
      <div><h1>任务中心</h1><p>跟踪分析、审批和修复工作，查看每次执行记录。</p></div>
      <div v-if="auth.session" class="task-actions">
        <el-button type="primary" @click="showCreate = !showCreate">{{ showCreate ? '收起新建' : '新建任务' }}</el-button>
        <el-button @click="signOut">退出 {{ auth.session.actor_id }}</el-button>
      </div>
    </header>
    <el-alert v-if="error" :title="error" type="error" show-icon @close="error = ''" />
    <form v-if="!auth.session" class="task-panel task-actions" @submit.prevent="run(signIn)">
      <ElInput v-model="credential" aria-label="审批凭据" placeholder="输入审批凭据" type="password" />
      <el-button native-type="submit" type="primary" :disabled="busy || !credential.trim()">登录任务中心</el-button>
    </form>
    <template v-else>
      <form v-if="showCreate" class="task-panel task-form" @submit.prevent="create">
        <label>项目<select v-model="form.project"><option v-for="(_, project) in auth.session.projects" :key="project" :value="project">项目 {{ project }}</option></select></label>
        <label>类型<select v-model="form.kind"><option v-for="type in types" :key="type.task_type" :value="type.task_type">{{ labels[type.task_type] || type.task_type }}</option></select></label>
        <label>优先级<select v-model="form.priority"><option v-for="value in ['P0','P1','P2','P3']" :key="value">{{ value }}</option></select></label>
        <label v-if="simple">{{ form.kind === 'DEPENDENCY_ANALYSIS' ? '结构分析 ID' : 'Git 比较 ID' }}<input v-model="form.scope" required type="number" min="1" /></label>
        <label v-else class="task-json">任务参数 JSON<textarea v-model="form.parameters" maxlength="12000" rows="3" required /></label>
        <el-button native-type="submit" type="primary" :disabled="busy || !form.project">提交任务</el-button>
      </form>
      <section v-if="tasks.statistics" class="task-overview" aria-label="任务统计">
        <div class="task-panel task-metrics">
          <div><strong>{{ tasks.statistics.by_status.RUNNING || 0 }}</strong>运行中</div>
          <div><strong>{{ tasks.statistics.by_status.WAITING_APPROVAL || 0 }}</strong>等待审批</div>
          <div><strong>{{ tasks.statistics.by_status.COMPLETED || 0 }}</strong>已完成</div>
          <div><strong>{{ tasks.statistics.by_status.FAILED || 0 }}</strong>失败</div>
        </div>
        <div class="task-panel"><h2>每日任务量</h2><div ref="plot" class="task-plot" aria-label="每日任务数量折线图" /></div>
      </section>
      <p v-if="tasks.resources" class="task-resources">
        可见运行任务 {{ tasks.resources.visible_running }} · 调度并发上限 {{ tasks.resources.global_limit }}
        <span v-if="tasks.statistics?.linked_model_tokens != null"> · 关联模型用量 {{ tasks.statistics.linked_model_tokens }} Token</span>
      </p>
      <div class="task-layout">
        <section class="task-panel task-list" aria-label="任务历史">
          <h2>任务历史</h2>
          <form class="task-filter" @submit.prevent="run(async () => { page = 1; await list() })">
            <select v-model="filters.project_id" aria-label="按项目筛选"><option value="">所有项目</option><option v-for="(_, project) in auth.session.projects" :key="project" :value="project">项目 {{ project }}</option></select>
            <select v-model="filters.status" aria-label="按状态筛选"><option value="">所有状态</option><option v-for="(label,key) in states" :key="key" :value="key">{{ label }}</option></select>
            <select v-model="filters.task_type" aria-label="按类型筛选"><option value="">所有类型</option><option v-for="type in types" :key="type.task_type" :value="type.task_type">{{ labels[type.task_type] || type.task_type }}</option></select>
            <el-button native-type="submit" :disabled="busy">筛选</el-button>
          </form>
          <button v-for="item in items" :key="item.task_id" type="button" class="task-item" :aria-current="current?.task_id === item.task_id ? 'true' : null" @click="open(item.task_id)">
            <span><strong>{{ labels[item.task_type] || item.task_type }}</strong><small>项目 {{ item.project_id }} · {{ formatTime(item.created_at) }}</small></span>
            <StatusTag :status="item.status" :label="states[item.status]" />
          </button>
          <ElEmpty v-if="!items.length" :description="busy ? '正在读取任务' : '暂无符合条件的任务'" :image-size="42" />
          <div v-if="total > 15" class="task-actions">
            <el-button :disabled="page === 1" @click="run(async () => { page--; await list() })">上一页</el-button>
            <el-button :disabled="page * 15 >= total" @click="run(async () => { page++; await list() })">下一页</el-button>
          </div>
        </section>

        <section v-if="current" class="task-panel task-detail" aria-label="任务详情">
          <div class="task-head"><h2>{{ labels[current.task_type] || current.task_type }}</h2><StatusTag :status="current.status" :label="states[current.status]" /></div>
          <code>{{ current.task_id }}</code>
          <p v-if="current.commit_sha">目标提交 <code>{{ current.commit_sha }}</code></p>
          <p>{{ current.stage || '等待调度' }}<span v-if="current.result?.business_status"> · 业务结果 {{ current.result.business_status }}</span></p>
          <ElProgress v-if="current.progress != null || current.status === 'RUNNING'" :percentage="current.progress ?? 50"
            :indeterminate="current.progress == null" :show-text="current.progress != null" :duration="2" />
          <p v-if="current.error_code">错误 {{ current.error_code }}</p>
          <div class="task-actions">
            <el-button v-if="mayCancel" :disabled="busy" @click="operate('cancel')">取消任务</el-button>
            <el-button v-if="mayRetry" :disabled="busy" @click="operate('retry')">重试任务</el-button>
            <el-button v-if="current.status === 'QUEUED'" :disabled="busy" @click="operate('pause')">暂停排队</el-button>
            <el-button v-if="current.status === 'PAUSED'" :disabled="busy" @click="operate('resume')">恢复排队</el-button>
            <RouterLink v-if="current.result?.path && current.result.kind !== 'comparison_test_plan'" :to="current.result.path">
              {{ current.status === 'WAITING_APPROVAL' ? '打开原审批或工作流' : '查看业务结果' }}
            </RouterLink>
          </div>
          <section v-if="data.length">
            <h3>独立测试计划</h3>
            <ul class="task-trace"><li v-for="(item, index) in data" :key="index">
              <strong>{{ item.priority }} · {{ item.kind === 'EXISTING_TEST' ? '已有测试' : '建议测试' }} · {{ item.objective }}</strong>
              <p>{{ item.basis }} · {{ item.preconditions }}</p>
              <p>预期 {{ item.expected_result }} · 未运行</p>
            </li></ul>
          </section>
          <section v-if="sub.children?.length || sub.dependencies?.length">
            <h3>关联任务</h3>
            <p v-if="sub.children.length">子任务完成 {{ sub.progress.children_completed }} / {{ sub.progress.child_count }}</p>
            <p v-if="sub.progress.children_progress_percent != null">子任务汇总进度 {{ sub.progress.children_progress_percent }}%</p>
            <ul><li v-for="child in [...sub.children, ...sub.dependencies]" :key="child.task_id">
              <RouterLink :to="{ path:'/tasks', query:{ task:child.task_id } }">{{ labels[child.task_type] || child.task_type }} · {{ states[child.status] }}</RouterLink>
            </li></ul>
          </section>
          <section>
            <h3>事件时间线</h3>
            <ol class="task-trace"><li v-for="event in sub.timeline" :key="event.event_id">
              <time>{{ formatTime(event.created_at) }}</time><span>{{ event.message }}<small v-if="event.stage"> · {{ event.stage }}</small></span>
            </li></ol>
          </section>
          <details><summary>执行历史与任务日志</summary>
            <ol><li v-for="attempt in sub.attempts" :key="attempt.attempt_id">第 {{ attempt.number }} 次 · {{ states[attempt.status] }} · {{ formatTime(attempt.started_at) }}</li></ol>
            <ul class="task-logs"><li v-for="log in sub.logs" :key="log.id">{{ formatTime(log.created_at) }} {{ log.level }} {{ log.message }}</li></ul>
          </details>
        </section>
        <ElEmpty v-else :image-size="52" description="选择一个任务查看执行详情" />
      </div>
    </template>
  </section>
</template>
