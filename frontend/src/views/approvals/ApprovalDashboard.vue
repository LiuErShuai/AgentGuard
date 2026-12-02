<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import StatusTag from '../../components/common/StatusTag.vue'
import { useRoute, useRouter } from 'vue-router'
import { listReports } from '../../api/riskAssessment.js'
import { useApprovalStore } from '../../stores/approvals.js'
import '../../assets/styles/approvals.css'

const store = useApprovalStore()
const route = useRoute()
const router = useRouter()
const token = ref('')
const error = ref('')
const busy = ref(false)
const tab = ref('queue')
const queue = ref({ items: [], counts: {}, total: 0 })
const reports = ref([])
const selectedReport = ref('')
const operation = ref('REVIEW_RESULT')
const replaces = ref('')
const comment = ref('')
const choice = ref('APPROVE')
const findingId = ref('')
const findingAction = ref('CONFIRM')
const project = ref(null)
const policyRisk = ref('HIGH')
const policyMode = ref('PARALLEL')
const policyCount = ref(1)
const policyName = ref('')
const policies = ref([])
const editingPolicy = ref('')
const audit = ref([])
const checked = ref(null)
const reviewers = ref([])
const assignment = ref('')
const repair = ref(null)
const repairError = ref('')
const delegations = ref([])
const delegate = ref('')
const current = computed(() => store.selected)
const activeFinding = computed(() => current.value?.snapshot.findings.find((item) => item.finding_id === findingId.value))
const scopeRoles = computed(() => store.session?.projects?.[project.value] || [])
const mayManage = computed(() => scopeRoles.value.some((name) => ['ADMIN','PROJECT_OWNER'].includes(name)))
const mayAudit = computed(() => mayManage.value || scopeRoles.value.includes('AUDITOR'))
const tabs = { queue:'审批任务', pending:'我的待办', policy:'审批策略', audit:'审计日志', notices:'通知' }
const states = { PENDING:'待审查', IN_REVIEW:'审查中', APPROVED:'已批准', REJECTED:'已拒绝', NEEDS_REVISION:'需修订', BLOCKED:'待配置', CANCELLED:'已取消', EXPIRED:'已过期' }

async function run(action) {
  if (busy.value) return
  busy.value = true
  error.value = ''
  try { return await action() }
  catch (problem) { error.value = problem.message }
  finally { busy.value = false }
}

async function loadTab() {
  if (!store.session) return
  if (['queue','pending'].includes(tab.value)) queue.value = await store.list(tab.value === 'pending')
  if (tab.value === 'policy' && project.value) {
    const [saved, roster, delegation] = await Promise.all([
      store.fetch('/approval-policies', { project_id:project.value }),
      store.fetch('/reviewers', { project_id:project.value }),
      store.fetch('/approval-delegations', { project_id:project.value }),
    ])
    policies.value = saved.items
    reviewers.value = roster.items
    delegations.value = delegation.items
  }
  if (tab.value === 'audit' && mayAudit.value) {
    const result = await store.fetch('/approval-audit-logs', { project_id:project.value })
    audit.value = result.items
  }
  if (tab.value === 'notices') await store.readNotices()
}
async function boot() {
  project.value = Number(Object.keys(store.session.projects)[0])
  await Promise.all([loadTab(), store.readNotices()])
  try { reports.value = (await listReports()).items } catch { reports.value = [] }
  if (typeof route.query.approval === 'string') store.follow(route.query.approval)
}
onMounted(async () => {
  await store.restore()
  if (store.session) await run(boot)
})
onBeforeUnmount(store.disconnect)
watch(() => route.query.approval, (id) => {
  findingId.value = ''
  comment.value = ''
  if (store.session && typeof id === 'string') store.follow(id)
})
watch(() => current.value?.status, (status) => {
  if (status && ['queue', 'pending'].includes(tab.value)) loadTab().catch((problem) => { error.value = problem.message })
})
watch(() => current.value?.id, async (id, _previous, onCleanup) => {
  repair.value = null
  repairError.value = ''
  const binding = current.value?.snapshot.remediation
  if (!id || !binding) return
  let active = true
  onCleanup(() => { active = false })
  try {
    const data = await store.fetch('/remediations/' + binding.session_id + '/approvals/' + id)
    if (active) repair.value = data
  } catch (problem) {
    if (active) repairError.value = problem.message
  }
})

const signIn = () => run(async () => {
  await store.signIn(token.value.trim())
  token.value = ''
  await boot()
})
function open(id) {
  if (route.query.approval === id) store.follow(id)
  else router.replace({ query:{ approval:id } })
}
const create = () => run(async () => {
  const row = await store.create({ report_id:selectedReport.value, operation:operation.value, ...(replaces.value ? { replaces:replaces.value } : {}) })
  replaces.value = ''
  await loadTab()
  open(row.id)
})
const decide = () => run(async () => {
  await store.operate('decisions', { decision:choice.value, comment:comment.value.trim() || null,
    selected_findings:findingId.value ? [findingId.value] : [] })
  comment.value = ''
  await loadTab()
})
const review = () => run(async () => {
  await store.operate('findings/' + encodeURIComponent(findingId.value) + '/review', { action:findingAction.value, reason:comment.value.trim() })
  comment.value = ''
})
const assign = () => run(async () => {
  await store.operate('assignments', { reviewers:assignment.value.split(',').map((value) => value.trim()).filter(Boolean), reason:comment.value.trim() })
  assignment.value = ''
})
const delegateNow = () => run(async () => {
  const now = Date.now()
  const end = Math.min(now+30*60_000, Date.parse(current.value.expires_at))
  await store.post('/approval-delegations', { project_id:current.value.project_id, approval_id:current.value.id,
    delegate_id:delegate.value.trim(), starts_at:new Date(now).toISOString(), ends_at:new Date(end).toISOString() })
  delegate.value = ''
})
const cancel = () => run(() => store.operate('cancel', { reason:comment.value.trim() }))
function editPolicy(row) {
  editingPolicy.value = row.id
  policyName.value = row.name
  policyRisk.value = row.risk
  policyMode.value = row.mode
  policyCount.value = row.required_approvals
}
const savePolicy = () => run(async () => {
  const body = { project_id:project.value, name:policyName.value.trim(), risk:policyRisk.value, mode:policyMode.value,
    required_approvals:policyCount.value, reviewer_roles:['HIGH','CRITICAL'].includes(policyRisk.value) ? ['SECURITY_REVIEWER','APPROVER'] : ['REVIEWER','SECURITY_REVIEWER','APPROVER'] }
  if (editingPolicy.value) await store.update('/approval-policies/' + editingPolicy.value, body)
  else await store.post('/approval-policies', body)
  editingPolicy.value = ''
  policyName.value = ''
  await loadTab()
})
const togglePolicy = (row) => run(async () => {
  await store.post('/approval-policies/' + row.id + '/' + (row.enabled ? 'disable' : 'enable'))
  await loadTab()
})
const verify = () => run(async () => { checked.value = await store.fetch('/approval-audit-logs/verify', { project_id:project.value }) })
const generateRevision = () => run(async () => {
  const id = current.value.id
  const result = await store.operate('revision-report', { assessment_id:current.value.assessment_id })
  reports.value = (await listReports()).items
  selectedReport.value = result.id
  replaces.value = id
  operation.value = current.value.operation
  tab.value = 'queue'
})
const read = (id) => run(async () => {
  await store.post(id ? '/notifications/' + id + '/read' : '/notifications/read-all')
  await store.readNotices()
})
function navigate(name) { tab.value = name; checked.value = null; run(loadTab) }
function logout() { store.signOut(); error.value = ''; queue.value = { items:[], counts:{}, total:0 }; reports.value = [] }
</script>

<template>
  <div class="approval-stack">
    <el-alert v-if="error || store.error" type="error" :title="error || store.error" :closable="false" show-icon />
    <section v-if="!store.session" class="panel approval-panel" aria-label="审批登录">
      <h2>审批登录</h2>
      <form class="approval-stack" @submit.prevent="signIn">
        <label>审批凭据 <input v-model="token" aria-label="审批凭据" type="password" autocomplete="off" required></label>
        <el-button type="primary" native-type="submit" :loading="busy">进入审批中心</el-button>
      </form>
    </section>
    <template v-else>
      <nav class="approval-actions approval-tabs" aria-label="审批中心">
        <button v-for="(label, id) in tabs" :key="id" :aria-pressed="tab===id" @click="navigate(id)">{{ label }}</button>
        <span>当前身份 {{ store.session.actor_id }}</span>
        <el-button @click="logout">退出</el-button>
      </nav>
      <div v-if="['queue','pending'].includes(tab)" class="approval-grid">
        <aside class="approval-stack">
          <section v-if="tab==='queue' && reports.length" class="panel approval-panel" aria-label="发起审批">
            <h2>发起审批</h2>
            <form class="approval-stack" @submit.prevent="create">
              <label>风险报告<select v-model="selectedReport" aria-label="风险报告" required>
                <option value="">选择报告</option>
                <option v-for="r in reports" :key="r.id" :value="r.id">v{{ r.version }} · {{ r.id.slice(0, 8) }}</option>
              </select></label>
              <label>请求类型<select v-model="operation">
                <option value="REVIEW_RESULT">风险结果确认</option><option value="AUTHORIZE_FUTURE_VALIDATION">后续验证授权</option>
              </select></label>
              <label>原审批 ID（修订时）<input v-model="replaces"></label>
              <el-button type="primary" native-type="submit" :loading="busy">创建审批</el-button>
            </form>
          </section>
          <section class="panel approval-panel" aria-label="审批队列">
            <h2>{{ tab==='pending' ? '我的待办' : '审批记录' }}</h2>
            <div class="approval-metrics">
              <span><strong>{{ queue.total }}</strong>记录</span>
              <span><strong>{{ queue.counts.APPROVED || 0 }}</strong>已批准</span>
              <span><strong>{{ queue.counts.NEEDS_REVISION || 0 }}</strong>需修订</span>
            </div>
            <p v-if="!queue.items.length">当前没有可访问的审批。</p>
            <ul v-else class="approval-inbox">
              <li v-for="item in queue.items" :key="item.id">
                <button :aria-current="current?.id===item.id" @click="open(item.id)">{{ states[item.status] }} · {{ item.risk }} · 项目 #{{ item.project_id }} · v{{ item.report_version }}</button>
              </li>
            </ul>
          </section>
        </aside>
        <main v-if="current" class="approval-stack">
          <section class="approval-summary" aria-label="审批快照">
            <h2>{{ current.snapshot.project_name }}</h2>
            <strong><StatusTag :status="current.status" :label="states[current.status]" /> · {{ current.risk }}</strong>
            <p>报告 v{{ current.report_version }} · 策略 v{{ current.policy.version }} · {{ current.checkpoint_status }}</p>
            <code>{{ current.commit_sha }}</code>
            <p>{{ current.snapshot.summary }}</p>
            <small>期限 {{ current.expires_at }} · {{ store.connection }}</small>
            <RouterLink v-if="current.status === 'APPROVED' && !current.snapshot.remediation"
              :to="{ path:'/remediations', query:{ source:current.id } }">从此审批创建修复</RouterLink>
          </section>
          <section v-if="current.snapshot.remediation" class="panel approval-panel approval-stack">
            <h2>修复授权快照 · {{ current.snapshot.remediation.stage }}</h2>
            <el-alert v-if="repairError" :title="repairError" type="warning" :closable="false" />
            <template v-if="repair">
              <p>{{ repair.assets.PLAN.payload.objective }}</p>
              <ul><li v-for="step in repair.assets.PLAN.payload.steps" :key="step">{{ step }}</li></ul>
              <code>{{ repair.binding.patch_hash || repair.binding.plan_hash }}</code>
              <p v-if="repair.assets.TEST_PLAN">{{ repair.assets.TEST_PLAN.payload.mode === 'LOCAL_STATIC' ? '本地静态验证' : repair.assets.TEST_PLAN.payload.profiles.join(' · ') }}</p>
              <p v-if="repair.assets.REVIEW">{{ repair.assets.REVIEW.payload.summary }}</p>
              <details v-if="repair.ai_review_history?.length" open>
                <summary>AI 辅助审查记录</summary>
                <ul><li v-for="item in repair.ai_review_history" :key="item.id">
                  {{ item.payload.disposition }} · {{ item.payload.summary }}
                </li></ul>
              </details>
              <pre v-if="repair.assets.PATCH" style="overflow:auto;max-height:360px" tabindex="0">{{ repair.assets.PATCH.diff }}</pre>
              <details v-if="repair.assets.REPORT"><summary>验证结论 · {{ repair.assets.REPORT.payload.status }}</summary>
                <pre style="overflow:auto">{{ JSON.stringify(repair.assets.REPORT.payload, null, 2) }}</pre>
              </details>
            </template>
          </section>
          <section class="panel approval-panel" aria-label="审批步骤">
            <h2>步骤与历史</h2>
            <ol class="approval-ledger">
              <li v-for="step in current.steps" :key="step.id">
                第 {{ step.ordinal }} 步 · {{ step.status }} · 需要 {{ step.required }} 人
                <span v-for="member in current.assignments.filter((a) => a.step_id===step.id)" :key="member.reviewer_id"> · {{ member.reviewer_id }}</span>
              </li>
            </ol>
            <ul class="approval-ledger"><li v-for="(entry, index) in current.decisions" :key="index">
              {{ entry.actor_id }} · {{ entry.decision }} · {{ entry.data.comment || entry.data.reason || '' }}
            </li></ul>
            <details v-if="current.revisions.length"><summary>修订要求</summary>
              <ul><li v-for="item in current.revisions" :key="item.id">{{ item.data.comment }} · {{ item.successor_id || '等待新版本' }}</li></ul>
              <el-button v-if="current.status==='NEEDS_REVISION' && current.requested_by===store.session.actor_id && current.revisions.some((item) => item.data.decision==='REQUEST_REVISION' && !item.successor_id)" @click="generateRevision">生成修订报告版本</el-button>
            </details>
          </section>
          <section class="panel approval-panel approval-stack" aria-label="风险复核">
            <h2>风险复核</h2>
            <label>风险条目<select v-model="findingId" aria-label="风险条目">
              <option value="">选择风险</option>
              <option v-for="item in current.snapshot.findings" :key="item.finding_id" :value="item.finding_id">{{ item.title }} · {{ item.score.severity }}</option>
            </select></label>
            <template v-if="activeFinding">
              <p>{{ activeFinding.description }}</p>
              <ul><li v-for="proof in current.snapshot.evidence.filter((item) => activeFinding.evidence_refs.includes(item.evidence_id))" :key="proof.evidence_id"><code>{{ proof.evidence_id }}</code> · {{ proof.source_type }} · {{ proof.file_path || proof.content_summary }}</li></ul>
              <div v-if="current.can_decide" class="approval-actions">
                <select v-model="findingAction" aria-label="复核判断"><option v-for="action in ['CONFIRM','DISPUTE','REQUEST_MORE_EVIDENCE','MARK_FALSE_POSITIVE','REQUEST_REANALYSIS']" :key="action">{{ action }}</option></select>
                <el-button :disabled="!comment.trim()" @click="review">保存风险复核</el-button>
              </div>
            </template>
          </section>
          <section v-if="['PENDING','IN_REVIEW'].includes(current.status)" class="panel approval-panel approval-decision approval-stack" aria-label="审批决定">
            <h2>审批决定</h2>
            <label>意见<textarea v-model="comment" aria-label="意见" maxlength="500" /></label>
            <div v-if="current.can_decide" class="approval-actions">
              <select v-model="choice" aria-label="决定">
                <option value="APPROVE">批准</option><option value="REJECT">拒绝</option>
                <option value="REQUEST_REVISION">要求修订</option><option value="REQUEST_ADDITIONAL_ANALYSIS">要求补充分析</option>
              </select>
              <el-button type="primary" :loading="busy"
                :disabled="choice === 'APPROVE' ? Boolean(current.snapshot.remediation && !repair) : !comment.trim()"
                @click="decide">提交决定</el-button>
            </div>
            <div v-if="current.requested_by === store.session.actor_id || store.session.projects[current.project_id]?.some((r) => ['ADMIN','PROJECT_OWNER'].includes(r))" class="approval-actions">
              <el-button :disabled="!comment.trim()" @click="cancel">取消审批</el-button>
            </div>
            <details v-if="store.session.projects[current.project_id]?.some((r) => ['ADMIN','PROJECT_OWNER'].includes(r))"><summary>重新分配</summary>
              <label>审批人（逗号分隔）<input v-model="assignment"></label>
              <el-button :disabled="!comment.trim() || !assignment.trim()" @click="assign">保存分配</el-button>
            </details>
            <details v-if="current.assignments.some((a) => a.reviewer_id === store.session.actor_id)"><summary>临时委托</summary>
              <label>代理审批人<input v-model="delegate"></label>
              <el-button :disabled="!delegate.trim()" @click="delegateNow">委托 30 分钟</el-button>
            </details>
          </section>
          <section class="panel approval-panel" aria-label="实时审批记录">
            <h2>实时审批记录</h2>
            <p v-if="!store.events.length">等待审批事件。</p>
            <ol class="approval-ledger"><li v-for="event in [...store.events].reverse()" :key="event.id">{{ event.actor_id }} · {{ event.action }} · {{ event.created_at }}</li></ol>
          </section>
        </main>
        <p v-else>选择一项审批查看报告与证据。</p>
      </div>

      <section v-else-if="tab==='policy' || tab==='audit'" class="panel approval-panel approval-stack" :aria-label="tabs[tab]">
        <label>项目<select v-model="project" @change="run(loadTab)">
          <option v-for="key in Object.keys(store.session.projects)" :key="key" :value="Number(key)">项目 #{{ key }}</option>
        </select></label>
        <template v-if="tab==='policy'">
          <form v-if="mayManage" class="approval-stack" @submit.prevent="savePolicy">
            <h2>{{ editingPolicy ? '发布新策略版本' : '新建项目策略' }}</h2>
            <label>策略名称<input v-model="policyName" aria-label="策略名称" required></label>
            <label>风险等级<select v-model="policyRisk" :disabled="Boolean(editingPolicy)"><option v-for="r in ['LOW','MEDIUM','HIGH','CRITICAL','UNKNOWN']" :key="r">{{ r }}</option></select></label>
            <label>审批模式<select v-model="policyMode"><option v-for="mode in ['SEQUENTIAL','PARALLEL','QUORUM']" :key="mode">{{ mode }}</option></select></label>
            <label>通过人数<input v-model.number="policyCount" type="number" :min="policyRisk==='CRITICAL' ? 2 : 1" max="10" required></label>
            <el-button native-type="submit" type="primary" :loading="busy">发布策略</el-button>
          </form>
          <ul class="approval-ledger"><li v-for="item in policies" :key="item.id">{{ item.name }} · {{ item.risk }} · {{ item.mode }} · v{{ item.version }} · {{ item.enabled ? '生效' : '停用' }}
            <el-button v-if="mayManage && item.enabled" @click="editPolicy(item)">编辑</el-button>
            <el-button v-if="mayManage && item.enabled" @click="togglePolicy(item)">停用</el-button>
          </li></ul>
          <details><summary>项目人员</summary><ul><li v-for="item in reviewers" :key="item.user_id">{{ item.user_id }} · {{ item.roles.join('、') }}</li></ul></details>
          <details><summary>当前委托</summary><ul><li v-for="item in delegations" :key="item.id">{{ item.reviewer_id }} → {{ item.delegate_id }}
            <el-button v-if="!item.revoked && (mayManage || item.reviewer_id===store.session.actor_id)" @click="run(async () => { await store.post('/approval-delegations/' + item.id + '/revoke'); await loadTab() })">撤销</el-button>
          </li></ul></details>
        </template>
        <template v-else-if="mayAudit">
          <el-button @click="verify">验证审计完整性</el-button>
          <p v-if="checked">{{ checked.valid ? '完整性验证通过' : '审计记录不一致' }} · {{ checked.verified }} 条</p>
          <ul class="approval-ledger"><li v-for="event in audit" :key="event.id">{{ event.created_at }} · {{ event.actor_id }} · {{ event.action }}</li></ul>
        </template>
        <p v-else>当前角色没有项目审计权限。</p>
      </section>
      <section v-else class="panel approval-panel" aria-label="通知">
        <h2>站内通知</h2>
        <el-button @click="read()">全部标为已读</el-button>
        <p v-if="!store.notices.length">暂无通知。</p>
        <ul class="approval-ledger"><li v-for="notice in store.notices" :key="notice.id">{{ notice.kind }} · {{ notice.seen ? '已读' : '未读' }} 
          <el-button @click="read(notice.id); navigate('queue'); open(notice.approval_id)">查看审批</el-button>
        </li></ul>
      </section>
    </template>
  </div>
</template>
