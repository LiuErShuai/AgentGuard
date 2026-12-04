<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { ElInput, ElEmpty } from 'element-plus'
import StatusTag from '../../components/common/StatusTag.vue'
import { useRoute, useRouter } from 'vue-router'
import EvidenceGraph from '../../components/reports/EvidenceGraph.vue'
import ReportChart from '../../components/reports/ReportChart.vue'
import RiskNarrative from '../../components/risk/RiskNarrative.vue'
import { colors, series } from '../../components/reports/reportCharts.js'
import { useApprovalStore } from '../../stores/approvals.js'
import { useReportContext } from '../../stores/reportContext.js'
import { useTaskStore } from '../../stores/tasks.js'
import '../../components/reports/reports.css'

const route = useRoute()
const router = useRouter()
const auth = useApprovalStore()
const tasks = useTaskStore()
const context = useReportContext()
const userToken = ref('')
const loading = ref(false)
const loadingDetail = ref(false)
const error = ref('')
const rows = ref([])
const total = ref(0)
const page = ref(1)
const query = ref('')
const reportType = ref('')
const types = ref([])
const sources = ref({})
const openForm = ref(false)
const createType = ref(route.path === '/testing' ? 'TEST_PLAN' : 'COMPREHENSIVE_ANALYSIS')
const sourceId = ref('')
const attachments = ref({})
const current = ref(null)
const versions = ref([])
const artifacts = ref([])
const busy = ref(false)
const pending = ref(null)
const selectedEvidence = ref('')
const renderTabs = ref('')
const canTest = computed(() => route.path === '/testing')
const newType = computed(() => types.value.find((item) => item.type === createType.value))
const choices = computed(() => {
  const list = sources.value[newType.value?.source_type] || []
  return context.comparison ? list.filter((item) => String(item.comparison_id) === context.comparison) : list
})
const currentSections = computed(() => current.value?.snapshot?.sections || [])
const statuses = { COMPLETED:'已保存', COMPLETE:'完整', PARTIAL:'部分完成', UNAVAILABLE:'暂无来源',
  NOT_RUN:'未执行', PARTIALLY_VERIFIED:'静态验证', WAITING_APPROVAL:'等待审批' }
const labels = { git:'Git 变更', ast:'代码结构', dependency:'依赖影响', workflow:'Agent 工作流',
  risk:'风险与证据', knowledge:'知识来源', test_plan:'测试计划', test_execution:'测试状态',
  approval:'人工审批', remediation:'修复验证' }
const attachmentTypes = {
  risk_report_id:['风险报告','risk_report'],test_plan_id:['测试计划','comparison_test_plan'],
  approval_id:['审批记录','approval'],remediation_report_id:['修复验证','remediation_report'],
}
const visibleSections = computed(() => renderTabs.value ?
  currentSections.value.filter((item)=>item.kind===renderTabs.value) : currentSections.value)
const formats = ['json','markdown','html']
let revision=0, sourceRevision=0, detailRevision=0, timer
let pendingRead = false

async function run(action) {
  if (busy.value) return
  busy.value = true
  error.value = ''
  try { await action() }
  catch (problem) { error.value = problem.message }
  finally { busy.value = false }
}

async function list() {
  const epoch=++revision
  loading.value=true
  rows.value=[]
  total.value=0
  try {
    const params={page:page.value,page_size:12,query:query.value}
    if (context.project) params.project_id=context.project
    if (context.comparison) params.comparison_id=context.comparison
    if (reportType.value) params.report_type=reportType.value
    const result=await auth.fetchOwned('/reports',params)
    if (epoch === revision) { rows.value=result.items; total.value=result.total }
  } catch (problem) {
    if (epoch===revision) error.value=problem.message
  } finally { if (epoch === revision) loading.value=false }
}

async function reloadSources() {
  const epoch=++sourceRevision
  const project=context.project
  sources.value={}
  if (!project) return
  try {
    const result=await auth.fetchOwned('/reports/sources',{project_id:project})
    if (epoch===sourceRevision) sources.value=result
  } catch (problem) {
    if (epoch===sourceRevision) error.value=problem.message
  }
}

async function read(id) {
  const epoch=++detailRevision
  current.value=null
  loadingDetail.value=true
  const root='/reports/'+encodeURIComponent(id)
  try {
    const [item,history,downloads]=await Promise.all([
      auth.fetchOwned(root+'/content'),auth.fetchOwned(root+'/versions'),auth.fetchOwned(root+'/artifacts'),
    ])
    if (epoch===detailRevision) {
      current.value=item; versions.value=history.items; artifacts.value=downloads.items
      renderTabs.value=''; selectedEvidence.value=''
    }
  } catch (problem) {
    if (epoch===detailRevision) error.value=problem.message
  } finally { if (epoch===detailRevision) loadingDetail.value=false }
}

const open = (id) => router.replace({query:{...route.query,report:id}})
function scopedProject(project) {
  router.replace({ query:{...route.query,project,comparison:undefined} })
}

function scopedComparison(id) {
  router.replace({ query:{...route.query,project:context.project || undefined,comparison:id || undefined} })
}

watch([() => auth.session?.actor_id, () => route.path, () => route.query.project, () => route.query.comparison], async ([actor], _, onCleanup) => {
  if (!actor) return
  let currentScope = true
  onCleanup(() => { currentScope = false })
  const projects=Object.keys(auth.session.projects)
  const requested=String(route.query.project ?? (context.project || projects[0] || ''))
  const project=projects.includes(requested) ? requested : ''
  const comparison=String(route.query.comparison ?? '')
  context.select(project)
  context.setComparison(route.query.project ? comparison : context.comparison)
  sourceId.value=''
  attachments.value={}
  page.value=1
  error.value=''
  if (canTest.value) { createType.value='TEST_PLAN'; reportType.value='TEST_PLAN' }
  else if (reportType.value==='TEST_PLAN') reportType.value=''
  await Promise.all([
    auth.fetch('/reports/types').then((catalog)=>{ if (currentScope) types.value=catalog.items }),
    list(),
    reloadSources(),
  ]).catch((problem)=>{ if (currentScope) error.value=problem.message })
  if (currentScope) {
    const selected=sources.value.comparison?.find((item)=>item.id===context.comparison)
    if (selected) context.setComparison(selected.id,selected.base_commit_sha,selected.target_commit_sha)
  }
}, {immediate:true})
watch(() => [auth.session?.actor_id,route.query.report], ([actor,id]) => {
  if (actor && typeof id==='string') void read(id)
  else { detailRevision++;current.value=null;loadingDetail.value=false }
}, {immediate:true})
watch(createType,()=>{ sourceId.value=''; attachments.value={} })
watch(sourceId,()=>{attachments.value={}})

const signIn=()=>run(async()=>{
  await auth.signIn(userToken.value.trim())
  userToken.value=''
})
function signOut() {
  auth.signOut()
  revision++
  sourceRevision++
  detailRevision++
  rows.value=[]
  current.value=null
  pending.value=null
}

const generate=()=>run(async()=>{
  const options=Object.fromEntries(Object.entries(attachments.value).filter(([,value])=>value))
  const task=await auth.postOwned('/reports/generate',{
    project_id:Number(context.project),report_type:createType.value,source_id:sourceId.value,
    idempotency_key:crypto.randomUUID(),...options,
  })
  pending.value={id:task.task_id}
  openForm.value=false
  check()
})
async function downloadReport(id,format) {
  const blob=await auth.downloadOwned('/reports/'+encodeURIComponent(id)+'/download',{format})
  const url=URL.createObjectURL(blob)
  const file=document.createElement('a')
  file.href=url
  file.download='agentguard-'+id+'.'+(format==='markdown'?'md':format)
  file.click()
  setTimeout(()=>URL.revokeObjectURL(url),1000)
}
const exportReport=(format)=>run(async()=>{
  const id=current.value.metadata.id
  if (artifacts.value.some((item)=>item.format===format)) return await downloadReport(id,format)
  const task=await auth.postOwned('/reports/'+id+'/export',{format,idempotency_key:crypto.randomUUID()})
  pending.value={id:task.task_id,format}
  check()
})
async function check() {
  if (!pending.value || pendingRead) return
  const wait=pending.value
  pendingRead=true
  try {
    const task=await auth.fetch('/tasks/'+wait.id)
    if (pending.value!==wait) return
    if (['COMPLETED','PARTIAL'].includes(task.status) && task.result?.id) {
      pending.value=null
      if (wait.format) {
        await read(task.result.id)
        await downloadReport(task.result.id,wait.format)
      } else {
        await list()
        await open(task.result.id)
      }
    } else if (['FAILED','BLOCKED','CANCELLED','TIMEOUT','INTERRUPTED'].includes(task.status)) {
      pending.value=null
      error.value='报告任务 '+task.status+(task.error_code?' · '+task.error_code:'')
    }
  } catch (problem) { error.value=problem.message }
  finally {
    pendingRead=false
    if (pending.value) { clearTimeout(timer); timer=setTimeout(check,2000) }
  }
}
watch(()=>tasks.lastEvent,(event)=>{
  if (event?.task_id===pending.value?.id) check()
})
onBeforeUnmount(()=>{ clearTimeout(timer);revision++;sourceRevision++;detailRevision++;pending.value=null })

function attachmentChoices(key) {
  const comp=choices.value.find((item)=>item.id===sourceId.value)?.comparison_id
  return (sources.value[key] || []).filter((item)=>item.comparison_id===comp)
}
const topFiles=(section)=>(section.data.affected_files || []).slice(0,10)
const testStats=(section)=>Object.entries(section.data.statistics?.states || {})
const evidenceFocus=(section,id)=>{
  selectedEvidence.value=(section.data.evidence||[]).some((item)=>item.evidence_id===id)?id:''
}
const riskPlot=(section)=>Object.entries(section.data.statistics?.categories || {})
const repairScores=(section)=>section.data.verification?.risk_comparison
const cite=(section)=>section.data.path
function evidenceDestination(item) {
  const scope=current.value.snapshot.scope
  const files=currentSections.value.find((section)=>section.kind==='git')?.data.files || []
  const side=item.commit_sha===scope.target_commit ? 'target' :
    item.commit_sha===scope.base_commit ? 'base' : ''
  if (!item.file_path || !side) return null
  const file=files.find((row)=>(side==='base' ? row.old_path : row.new_path)===item.file_path)
  if (!file) return null
  const line=Number(item.metadata?.start_line)
  return { path:'/changes/'+scope.comparison_id,query:{
    file:file.id,side,...(Number.isSafeInteger(line) && line>0 ? {line} : {}),
  } }
}
</script>

<template>
  <main class="report-shell">
    <header class="report-head">
      <div><h1>{{ canTest ? '测试计划与报告' : '报告中心' }}</h1><p>按提交查看分析依据、验证证据和历史版本。</p></div>
      <div v-if="auth.session" class="report-actions">
        <el-button v-if="canTest" @click="router.push({path:'/tasks',query:{...context.destination('/tasks').query,create:'test-plan'}})">生成独立测试计划</el-button>
        <el-button type="primary" @click="openForm=!openForm">{{ openForm?'收起生成':'生成报告' }}</el-button>
        <el-button @click="signOut">退出</el-button>
      </div>
    </header>
    <el-alert v-if="error" type="error" :title="error" show-icon @close="error=''" />
    <form v-if="!auth.session" class="report-panel report-actions" @submit.prevent="signIn">
      <ElInput v-model="userToken" aria-label="审批凭据" type="password" placeholder="输入审批凭据" />
      <el-button native-type="submit" type="primary" :disabled="busy || !userToken.trim()">登录报告中心</el-button>
    </form>
    <template v-else>
      <form v-if="openForm" class="report-panel report-form" @submit.prevent="generate">
        <label>报告类型 <select v-model="createType"><option v-for="item in types" :value="item.type" :key="item.type">{{ item.title }}</option></select></label>
        <label>报告数据来源 <select v-model="sourceId" required><option value="">选择来源</option><option v-for="item in choices" :value="item.id" :key="item.id">{{ item.label }}</option></select></label>
        <template v-if="createType==='COMPREHENSIVE_ANALYSIS' && sourceId">
          <label v-for="([label,key],field) in attachmentTypes" :key="field">{{ label }}
            <select v-model="attachments[field]" :aria-label="label"><option value="">未选择</option><option v-for="item in attachmentChoices(key)" :value="item.id" :key="item.id">{{ item.label }}</option></select>
          </label>
        </template>
        <el-button native-type="submit" type="primary" :disabled="busy || !sourceId || !context.project || !!pending">创建报告任务</el-button>
      </form>
      <p v-if="pending" role="status">正在处理报告。<RouterLink :to="{path:'/tasks',query:{task:pending.id}}">查看任务进度</RouterLink></p>
      <section class="report-filter report-panel">
        <label>项目 <select :value="context.project" @change="scopedProject($event.target.value)">
          <option value="">所有可见项目</option><option v-for="(_,id) in auth.session.projects" :key="id" :value="id">项目 {{ id }}</option>
        </select></label>
        <label>目标提交 <select :value="context.comparison" @change="scopedComparison($event.target.value)">
          <option value="">所有比较</option><option v-for="item in sources.comparison || []" :key="item.id" :value="item.id">{{ item.label }}</option>
        </select></label>
        <label>按报告类型筛选 <select v-model="reportType" @change="page=1; run(list)"><option value="">所有类型</option>
          <option v-for="item in types" :key="item.type" :value="item.type">{{ item.title }}</option></select></label>
        <form class="report-actions" @submit.prevent="page=1;run(list)">
          <ElInput v-model="query" maxlength="80" aria-label="搜索报告" placeholder="标题、来源 ID 或提交" />
          <el-button native-type="submit">搜索</el-button>
        </form>
      </section>
      <div class="report-layout">
        <aside class="report-panel report-list" aria-label="报告历史">
          <h2>报告历史</h2>
          <p v-if="loading" role="status">正在读取报告…</p>
          <button v-for="item in rows" :key="item.id" type="button" @click="open(item.id)" :aria-current="route.query.report===item.id?'true':null">
            <strong>{{ item.title }}</strong><small>项目 {{ item.project_id }} · v{{ item.version }} · {{ item.target_commit.slice(0,10) }}</small>
          </button>
          <ElEmpty v-if="!loading && !rows.length" description="当前范围暂无统一报告" :image-size="42" />
          <div class="report-actions" v-if="total>12">
            <el-button :disabled="page===1" @click="page--;run(list)">上一页</el-button>
            <el-button :disabled="page*12>=total" @click="page++;run(list)">下一页</el-button>
          </div>
        </aside>
        <p v-if="loadingDetail" role="status">正在校验报告快照…</p>
        <article v-else-if="current" class="report-panel report-detail" aria-label="报告内容">
          <header class="report-detail-head">
            <h2>{{ current.metadata.title }}</h2>
            <div>{{ current.snapshot.scope.project_name }} · 版本 {{ current.metadata.version }} · <StatusTag :status="current.metadata.completeness" /></div>
            <code>{{ current.metadata.target_commit }}</code>
            <div class="report-actions">
              <RouterLink :to="'/projects/'+current.metadata.project_id+'/dashboard'">项目概览</RouterLink>
              <RouterLink :to="'/changes/'+current.metadata.comparison_id">原 Git 比较</RouterLink>
              <label>报告版本 <select :value="current.metadata.id" @change="open($event.target.value)">
                <option v-for="item in versions" :key="item.id" :value="item.id">版本 {{ item.version }}</option>
              </select></label>
            </div>
          </header>
          <div class="report-actions">
            <el-button v-for="format in formats" :key="format" :disabled="!!pending || busy" @click="exportReport(format)">
              导出 {{ format==='markdown'?'Markdown':format.toUpperCase() }}
            </el-button>
          </div>
          <div class="report-contents" aria-label="报告章节">
            <button type="button" :aria-pressed="!renderTabs" @click="renderTabs=''">全部章节</button>
            <button type="button" v-for="section in currentSections" :key="section.kind" :aria-pressed="renderTabs===section.kind" @click="renderTabs=section.kind">{{ labels[section.kind] || section.kind }}</button>
          </div>
          <section v-for="section in visibleSections" :key="section.kind" class="report-section">
            <div class="report-head">
              <h3>{{ labels[section.kind] || section.kind }}</h3><StatusTag :status="section.status" :label="statuses[section.status]" />
            </div>
            <RouterLink v-if="cite(section)" :to="cite(section)">打开原始记录</RouterLink>
            <p v-if="section.status==='UNAVAILABLE'">此章节缺少对应的已保存来源。</p>
            <template v-if="section.kind==='risk' && section.status!=='UNAVAILABLE'">
              <p class="report-score">{{ section.data.score ?? '未知' }} <span>{{ section.data.severity }}</span></p>
              <p>{{ section.data.summary }}</p>
              <ReportChart v-if="riskPlot(section).length" label="风险类别分布" :option="series(riskPlot(section).map(x=>x[0]),riskPlot(section).map(x=>x[1]),'bar',colors.risk)" />
              <ol v-if="topFiles(section).length" aria-label="文件风险排行">
                <li v-for="file in topFiles(section)" :key="file.file_path || file.path">{{ file.file_path || file.path }} · {{ file.severity }} · {{ file.count }}</li>
              </ol>
              <EvidenceGraph :graph="section.data.graph" kind="risk" @select="evidenceFocus(section,$event)" />
              <details v-for="finding in section.data.findings" :key="finding.finding_id">
                <summary>{{ finding.title || finding.finding_id }} · {{ finding.score?.severity }}</summary>
                <RiskNarrative :finding="finding" />
                <button type="button" v-for="id in finding.evidence_refs" :key="id" @click="evidenceFocus(section,id)">{{ id }}</button>
              </details>
              <article v-for="item in section.data.evidence.filter((item)=>item.evidence_id===selectedEvidence)" :key="item.evidence_id" class="report-evidence" aria-live="polite">
                <strong>{{ item.evidence_id }} · {{ item.source_type }}</strong><p>{{ item.file_path }} {{ item.symbol_name }}</p>
                <p>{{ item.content_summary }}</p><code>{{ item.commit_sha }}</code>
                <p v-if="evidenceDestination(item)"><RouterLink :to="evidenceDestination(item)">查看对应 Git 差异</RouterLink></p>
              </article>
            </template>
            <EvidenceGraph v-if="section.kind==='dependency'" :graph="section.data.graph" kind="dependency" />
            <template v-if="section.kind==='workflow' && section.status!=='UNAVAILABLE'">
              <p v-if="section.data.graph">图展示报告生成时的工作流拓扑，橙色节点在本次运行事件中出现。</p>
              <EvidenceGraph :graph="section.data.graph" kind="workflow" />
              <table v-if="section.data.agents?.length">
                <thead><tr><th>Agent</th><th>状态</th><th>耗时 (ms)</th></tr></thead>
                <tbody><tr v-for="(agent,index) in section.data.agents" :key="index">
                  <td><details><summary>{{ agent.agent }}</summary>
                    <p v-if="agent.model">{{ agent.model }} · 第 {{ agent.attempt }} 次执行</p>
                    <p v-if="agent.error_code">{{ agent.error_code }}</p>
                    <p v-if="agent.usage">Token {{ agent.usage.total_tokens ?? '未知' }}</p>
                    <ul v-if="agent.tools?.length"><li v-for="(tool,i) in agent.tools" :key="i">{{ tool.name }} · {{ tool.status }}</li></ul>
                  </details></td>
                  <td>{{ statuses[agent.status] || agent.status }}</td><td>{{ agent.duration_ms ?? '未知' }}</td>
                </tr></tbody>
              </table>
              <details v-if="section.data.events?.length">
                <summary>工作流事件时间线</summary>
                <ol><li v-for="event in section.data.events" :key="event.id"><time :datetime="event.time">{{ event.time }}</time> · {{ event.message }}<span v-if="event.node"> · {{ event.node }}</span></li></ol>
              </details>
            </template>
            <template v-if="section.kind.startsWith('test_') && section.data.statistics">
              <p v-if="section.kind==='test_execution'">{{ section.data.statistics.pass_rate == null ? '暂无可计算的测试通过率' : '通过率 '+section.data.statistics.pass_rate+'%' }}</p>
              <ReportChart v-if="testStats(section).length" label="测试状态统计" :option="series(testStats(section).map(x=>x[0]),testStats(section).map(x=>x[1]))" />
              <table v-if="section.data.items.length">
                <thead><tr><th>优先级</th><th>测试目标</th><th>来源</th><th>执行状态</th></tr></thead>
                <tbody><tr v-for="(item,index) in section.data.items" :key="index"><td>{{ item.priority }}</td><td>{{ item.objective }}</td>
                  <td>{{ item.kind }}</td><td>{{ statuses[item.status] || item.status }}</td></tr></tbody>
              </table>
            </template>
            <ReportChart v-if="section.kind==='remediation' && repairScores(section)?.before?.score?.score != null && repairScores(section)?.after?.score?.score != null"
              label="修复前后评分" :option="series(['修复前','修复后'],[repairScores(section).before.score.score,repairScores(section).after.score.score])" />
            <details v-if="section.source_id">
              <summary>结构化数据与来源 ID</summary><code>{{ section.source_id }}</code><pre>{{ JSON.stringify(section.data,null,2) }}</pre>
            </details>
          </section>
          <div v-if="current.metadata.limitations.length"><h3>报告限制</h3><ul><li v-for="line in current.metadata.limitations" :key="line">{{ line }}</li></ul></div>
        </article>
        <ElEmpty v-else description="选择一份报告查看内容与来源" :image-size="55" />
      </div>
    </template>
  </main>
</template>
