<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import StatusTag from '../../components/common/StatusTag.vue'
import { useRoute, useRouter } from 'vue-router'
import { ElCard, ElCheckbox, ElCheckboxGroup, ElEmpty, ElInput, ElLoading, ElPopconfirm } from 'element-plus'
import { useApprovalStore } from '../../stores/approvals.js'
import './remediation.css'

const store = useApprovalStore()
const vLoading = ElLoading.directive
const route = useRoute()
const router = useRouter()
const root = '/remediations'
const token = ref('')
const busy = ref(false)
const error = ref('')
const rows = ref([])
const page = ref(1)
const more = ref(false)
const task = ref(null)
const source = ref(null)
const approvalId = ref('')
const findingIds = ref([])
const diff = ref('')
const patch = ref(null)
const review = ref('')
const reviewers = ref('')
const external = ref(false)
const indexed = ref(false)
const feed = ref([])
let subscription
let approvalRefresh
const labels = { PLAN: '修复计划', PATCH: '补丁审批', FINAL: '验证结论' }
const versions = computed(() => task.value?.versions || {})
const gates = computed(() => task.value?.approvals || {})
const currentPath = computed(() => task.value ? root + '/' + task.value.id : '')
const locked = computed(() => ['CANCELLED', 'FINAL_APPROVED'].includes(task.value?.status))
const approved = (stage) => gates.value[stage]?.status === 'APPROVED' &&
  gates.value[stage].checkpoint_status === 'RESUMED' &&
  new Date(gates.value[stage].expires_at + 'Z') > new Date()

async function run(action) {
  if (busy.value) return
  busy.value = true
  error.value = ''
  try { await action() }
  catch (problem) { error.value = problem.message }
  finally { busy.value = false }
}

async function load() {
  const list = await store.fetch(root, { page: page.value })
  rows.value = list.items
  more.value = list.has_more
}

async function refresh(path, signal) {
  const data = await store.fetch(path)
  if (signal?.aborted) return
  task.value = data
  const asset = data.versions.PATCH?.id
  if (asset && patch.value?.id !== asset) {
    const saved = await store.fetch(path + '/assets/' + asset)
    if (!signal?.aborted && task.value?.versions.PATCH?.id === asset) patch.value = saved
  }
  if (!asset) patch.value = null
}

async function select(id) {
  subscription?.abort()
  clearInterval(approvalRefresh)
  subscription = new AbortController()
  const { signal } = subscription
  const path = root + '/' + encodeURIComponent(id)
  feed.value = []
  diff.value = ''
  review.value = ''
  external.value = false
  indexed.value = false
  await refresh(path, signal)
  await router.replace({ query: { task: id } })
  store.followStream(path + '/stream', 0, signal, (event) => {
    if (signal.aborted) return
    feed.value = [...feed.value, event].slice(-12)
    if (!busy.value) refresh(path, signal).catch((problem) => { if (!signal.aborted) error.value = problem.message })
  }).catch((problem) => { if (!signal.aborted) error.value = problem.message })
  approvalRefresh = setInterval(() => {
    if (!busy.value && Object.values(gates.value).some((entry) => ['PENDING', 'IN_REVIEW'].includes(entry.status) ||
      (entry.status === 'APPROVED' && entry.checkpoint_status !== 'RESUMED'))) {
      refresh(path, signal).catch((problem) => { if (!signal.aborted) error.value = problem.message })
    }
  }, 2200)
}

async function boot() {
  await load()
  if (typeof route.query.task === 'string') await select(route.query.task)
  else if (typeof route.query.source === 'string') {
    approvalId.value = route.query.source
    await readSource()
  }
}

onMounted(() => run(async () => {
  await store.restore()
  if (store.session) await boot()
}))
onBeforeUnmount(() => { subscription?.abort(); clearInterval(approvalRefresh); store.disconnect() })

const signIn = () => run(async () => {
  await store.signIn(token.value.trim())
  token.value = ''
  await boot()
})

function signOut() {
  subscription?.abort()
  clearInterval(approvalRefresh)
  store.signOut()
  task.value = null
  source.value = null
  rows.value = []
  feed.value = []
  error.value = ''
}

async function readSource() {
  source.value = null
  findingIds.value = []
  const row = await store.fetch('/approvals/' + encodeURIComponent(approvalId.value.trim()))
  if (row.status !== 'APPROVED') throw new Error('请选择已批准的风险报告。')
  source.value = row
}

const create = () => run(async () => {
  const data = await store.postOwned(root, {
    approval_id: source.value.id, report_id: source.value.report_id, finding_ids: findingIds.value,
  })
  source.value = null
  await load()
  await select(data.id)
})

const action = (endpoint, body) => run(async () => {
  const path = currentPath.value
  await store.longPost(path + endpoint, body)
  await refresh(path, subscription?.signal)
  await load()
})

const ask = (stage) => run(async () => {
  await store.postOwned(currentPath.value + '/approvals', {
    stage, reviewers: reviewers.value.split(',').map((name) => name.trim()).filter(Boolean),
  })
  await refresh(currentPath.value, subscription?.signal)
})

const model = (path) => action(path, { allow_external_context: true, include_indexed_context: indexed.value })

const saveReport = (format) => run(async () => {
  const id = versions.value.REPORT.id
  const blob = await store.download(currentPath.value + '/reports/' + id + '/download?format=' + format)
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = 'remediation-' + id + '.' + (format === 'markdown' ? 'md' : format)
  link.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
})
</script>

<template>
  <section class="remediation" v-loading="busy && !task">
    <header class="remediation-head">
      <div><h1>代码修复与验证</h1><p>从已审批的风险发现创建修复任务，查看补丁、测试与复评证据。</p></div>
      <el-button v-if="store.session" @click="signOut">退出 {{ store.session.actor_id }}</el-button>
    </header>
    <el-alert v-if="error" :title="error" type="error" show-icon @close="error = ''" />
    <el-card v-if="!store.session" class="remediation-card">
      <form class="remediation-row" @submit.prevent="signIn">
        <el-input v-model="token" type="password" show-password placeholder="输入审批凭据" aria-label="审批凭据" />
        <el-button native-type="submit" type="primary" :disabled="!token || busy">登录</el-button>
      </form>
    </el-card>
    <div v-else class="remediation-grid">
      <aside class="remediation-card">
        <h2>修复任务</h2>
        <button v-for="row in rows" :key="row.id" class="remediation-item"
          :aria-current="task?.id === row.id ? 'true' : null" @click="run(() => select(row.id))">
          <strong>项目 {{ row.project_id }} · {{ row.commit_sha.slice(0, 8) }}</strong><small>{{ row.status }}</small>
        </button>
        <el-empty v-if="!rows.length" description="尚无修复任务" :image-size="48" />
        <div v-if="page > 1 || more" class="remediation-row">
          <el-button :disabled="page === 1 || busy" @click="run(async () => { page--; await load() })">上一页</el-button>
          <el-button :disabled="!more || busy" @click="run(async () => { page++; await load() })">下一页</el-button>
        </div>
        <h3>从审批创建</h3>
        <form @submit.prevent="run(readSource)">
          <label for="remediation-source">原审批 ID</label>
          <el-input id="remediation-source" v-model="approvalId" aria-label="原审批 ID" clearable />
          <el-button native-type="submit" :disabled="!approvalId || busy">读取风险发现</el-button>
        </form>
        <template v-if="source">
          <el-checkbox-group v-model="findingIds">
            <el-checkbox v-for="item in source.snapshot.findings" :key="item.finding_id" :value="item.finding_id">
              {{ item.title }}
            </el-checkbox>
          </el-checkbox-group>
          <el-button type="primary" :disabled="!findingIds.length || findingIds.length > 10 || busy" @click="create">创建任务</el-button>
        </template>
      </aside>
      <section v-if="task" class="remediation-main">
        <article class="remediation-card">
          <div class="remediation-row"><h2>项目 {{ task.project_id }}</h2><StatusTag :status="task.status" :label="task.status" /></div>
          <code class="remediation-hash">{{ task.commit_sha }}</code>
          <div class="remediation-gates" aria-label="人工审批">
            <div v-for="(label, stage) in labels" :key="stage">
              <strong>{{ label }}</strong>
              <RouterLink v-if="gates[stage]" :to="{ path:'/approvals', query:{ approval:gates[stage].id } }">{{ gates[stage].status }}</RouterLink>
              <small v-else>待提交</small>
            </div>
          </div>
          <el-input v-if="!locked" v-model="reviewers" placeholder="可选，使用逗号分隔审批人" aria-label="审批人" />
        </article>

        <article class="remediation-card">
          <h2>修复计划</h2>
          <ul><li v-for="item in task.source.findings" :key="item.finding_id">{{ item.title }} · {{ item.score.severity }}</li></ul>
          <template v-if="versions.PLAN">
            <el-tag>{{ versions.PLAN.payload.strategy }}</el-tag>
            <p>{{ versions.PLAN.payload.objective }}</p>
            <ol><li v-for="(step, index) in versions.PLAN.payload.steps" :key="index">{{ step }}</li></ol>
          </template>
          <template v-if="!locked && !versions.WORKSPACE">
            <el-checkbox v-model="external">同意向模型发送任务的限定证据和历史源码</el-checkbox>
            <el-checkbox v-if="external" v-model="indexed">同时提供同版本依赖和本地知识库片段</el-checkbox>
            <div class="remediation-row">
              <el-button :disabled="busy" @click="action('/plans')">建立本地计划</el-button>
              <el-button :disabled="busy || !external" @click="model('/plans/generate')">AI 生成计划</el-button>
              <el-button v-if="versions.PLAN?.payload.strategy && versions.PLAN.payload.strategy !== 'MANUAL_REVIEW' && !approved('PLAN')"
                type="primary" :disabled="busy" @click="ask('PLAN')">申请计划审批</el-button>
            </div>
          </template>
        </article>

        <article v-if="approved('PLAN') || patch" class="remediation-card">
          <h2>补丁与审查</h2>
          <template v-if="patch">
            <p>版本 {{ patch.version }}</p><code class="remediation-hash">{{ patch.digest }}</code>
            <pre class="remediation-diff" tabindex="0" aria-label="统一差异">{{ patch.diff }}</pre>
            <p v-if="versions.REVIEW">{{ versions.REVIEW.payload.disposition }} · {{ versions.REVIEW.payload.summary }}</p>
          </template>
          <template v-if="!locked && !versions.WORKSPACE">
            <el-input v-model="diff" type="textarea" :rows="4" placeholder="粘贴 Unified Diff" aria-label="Unified Diff" />
            <div class="remediation-row">
              <el-button :disabled="busy || !diff" @click="action('/patches', { diff })">校验并保存补丁</el-button>
              <el-button :disabled="busy || !external" @click="model('/patches/generate')">AI 生成补丁</el-button>
            </div>
            <template v-if="patch">
              <el-input v-model="review" maxlength="600" placeholder="摘要与待核对项" aria-label="补丁审查意见" />
              <div class="remediation-row">
                <el-button :disabled="busy || !review" @click="action('/patches/review', { summary: review, disposition:'REVIEW_REQUIRED' })">保存提交说明</el-button>
                <el-button :disabled="busy || !external" @click="model('/patches/review/generate')">AI 辅助审查</el-button>
              </div>
              <h3>验证范围</h3>
              <p>检查补丁、Python 结构和可分析的依赖关系。项目测试未运行。</p>
              <div class="remediation-row">
                <el-button :disabled="busy" @click="action('/test-plans', {})">保存静态验证范围</el-button>
                <el-button v-if="versions.TEST_PLAN && versions.REVIEW && !approved('PATCH')" type="primary"
                  :disabled="busy || versions.REVIEW.payload.disposition === 'NEEDS_CHANGES'" @click="ask('PATCH')">申请补丁审批</el-button>
              </div>
            </template>
          </template>
        </article>

        <article v-if="approved('PATCH') || versions.WORKSPACE" class="remediation-card">
          <h2>本地静态验证</h2>
          <el-button v-if="!versions.WORKSPACE && !locked" type="primary" :disabled="busy" @click="action('/apply')">应用到隔离工作区</el-button>
          <el-button v-if="versions.WORKSPACE && !versions.REPORT && !locked" :disabled="busy" @click="action('/reassess')">运行静态验证并生成报告</el-button>
          <template v-if="versions.EXECUTION">
            <el-tag :type="versions.EXECUTION.payload.status === 'BLOCKED' ? 'warning' : 'info'">
              {{ versions.EXECUTION.payload.status === 'NOT_RUN' ? '项目测试未运行' : versions.EXECUTION.payload.status }}
            </el-tag>
            <p v-if="versions.EXECUTION.payload.reason && versions.EXECUTION.payload.status !== 'NOT_RUN'">{{ versions.EXECUTION.payload.reason }}</p>
            <ul v-if="versions.EXECUTION.payload.results.length">
              <li v-for="result in versions.EXECUTION.payload.results" :key="result.profile">
                {{ result.profile }} · {{ result.status }}
                <details v-if="result.stdout || result.stderr || result.junit_reported">
                  <summary>执行输出</summary>
                  <pre v-if="result.junit_reported">{{ JSON.stringify(result.junit_reported, null, 2) }}</pre>
                  <pre v-if="result.stdout">{{ result.stdout }}</pre>
                  <pre v-if="result.stderr">{{ result.stderr }}</pre>
                </details>
              </li>
            </ul>
            <el-button v-if="!locked && versions.EXECUTION.payload.status === 'FAILED'" :disabled="busy || !external"
              @click="model('/executions/analyze')">AI 分析失败</el-button>
            <p v-if="versions.FAILURE_ANALYSIS">{{ versions.FAILURE_ANALYSIS.payload.summary }}</p>
          </template>
        </article>

        <article v-if="versions.REPORT" class="remediation-card">
          <h2>风险对比与验证报告</h2>
          <StatusTag :status="versions.REPORT.payload.status" :label="versions.REPORT.payload.status" />
          <ul><li v-for="finding in versions.REPORT.payload.findings" :key="finding.finding_id">{{ finding.finding_id }} · {{ finding.before }} → {{ finding.after }}</li></ul>
          <template v-if="versions.REPORT.payload.risk_comparison">
            <p>受限范围评分 {{ versions.REPORT.payload.risk_comparison.before.score.score ?? '未知' }} →
              {{ versions.REPORT.payload.risk_comparison.after.score.score ?? '未知' }}</p>
            <p>新增发现 {{ versions.REPORT.payload.risk_comparison.new_findings.length }}，其中 CRITICAL
              {{ versions.REPORT.payload.risk_comparison.new_critical_findings.length }}</p>
          </template>
          <details><summary>修改前后签名与导入变化</summary><pre>{{ JSON.stringify(versions.REPORT.payload.static_comparison, null, 2) }}</pre></details>
          <p v-for="line in versions.REPORT.payload.limitations" :key="line">{{ line }}</p>
          <div class="remediation-row">
            <el-button v-for="format in ['json','markdown','html']" :key="format" :disabled="busy" @click="saveReport(format)">{{ format.toUpperCase() }}</el-button>
            <el-button v-if="!locked && !approved('FINAL')" :disabled="busy" @click="ask('FINAL')">申请最终审查</el-button>
            <el-button v-if="!locked && approved('FINAL')" :disabled="busy" @click="action('/finish')">记录最终审查</el-button>
          </div>
        </article>

        <article class="remediation-card">
          <h2>修复活动</h2>
          <ul aria-live="polite"><li v-for="event in feed" :key="event.id">{{ event.action }} · {{ event.actor }} · {{ event.status }}</li></ul>
          <el-popconfirm v-if="!locked" title="取消任务并清理隔离工作区？" @confirm="action('/cancel')">
            <template #reference><el-button type="danger" plain :disabled="busy">取消任务</el-button></template>
          </el-popconfirm>
          <el-popconfirm v-if="['BLOCKED', 'FAILED', 'PARTIALLY_VERIFIED'].includes(task.status)"
            title="清理当前隔离工作区并开始新补丁版本？" @confirm="action('/retry')">
            <template #reference><el-button :disabled="busy">开始新补丁版本</el-button></template>
          </el-popconfirm>
        </article>
      </section>
      <el-empty v-else description="选择或创建一个修复任务" />
    </div>
  </section>
</template>
