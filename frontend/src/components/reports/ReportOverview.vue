<script setup>
import { computed, ref, watch } from 'vue'
import ReportChart from './ReportChart.vue'
import { colors, series } from './reportCharts.js'
import { useApprovalStore } from '../../stores/approvals.js'
import { useReportContext } from '../../stores/reportContext.js'

const props = defineProps({ projectId: [String, Number] })
const auth = useApprovalStore()
const context = useReportContext()
const data = ref(null)
const activities = ref([])
const days = ref(30)
const error = ref('')
const loading = ref(false)
let generation = 0
const severityEntries = computed(() => Object.entries(data.value?.risks?.severity || {}))
const riskTrend = computed(() => data.value?.risks?.average_score_trend || [])
const groups = computed(() => Object.entries({
  报告:data.value?.reports, 工作流:data.value?.agents, 审批:data.value?.approvals,
  修复:data.value?.remediations, 任务:data.value?.tasks,
}))
watch([() => auth.session?.actor_id, () => props.projectId, days], async ([actor, project]) => {
  const id = ++generation
  data.value = null
  error.value = ''
  if (!actor) return
  if (project) context.select(project)
  loading.value = true
  try {
    const base = project ? '/projects/' + encodeURIComponent(project) + '/dashboard' : '/dashboard/overview'
    const [snapshot, activity] = await Promise.all([
      auth.fetchOwned(base,{ days:days.value }),
      auth.fetchOwned('/dashboard/activities',{ days:days.value, ...(project ? { project_id:project } : {}), page_size:8 }),
    ])
    if (id === generation) { data.value = snapshot; activities.value = activity.items }
  } catch (problem) {
    if (id === generation) error.value = problem.message
  } finally {
    if (id === generation) loading.value = false
  }
}, { immediate:true })
</script>

<template>
  <section class="report-overview" aria-label="分析概览" :aria-busy="loading">
    <header class="report-head">
      <h2>{{ projectId ? '项目分析概览' : '全局分析概览' }}</h2>
      <label v-if="auth.session">统计范围
        <select v-model.number="days"><option :value="7">近 7 天</option><option :value="30">近 30 天</option><option :value="90">近 90 天</option></select>
      </label>
    </header>
    <p v-if="!auth.session"><RouterLink to="/reports">登录查看分析概览</RouterLink></p>
    <p v-else-if="loading">正在读取真实统计…</p>
    <el-alert v-else-if="error" type="error" :title="error" show-icon />
    <template v-else-if="data">
      <div class="report-metrics">
        <div><strong>{{ data.projects.length }}</strong>可见项目</div>
        <div><strong>{{ data.comparisons }}</strong>Git 比较</div>
        <div><strong>{{ data.risks.latest?.score ?? '暂无' }}</strong>最近风险评分</div>
        <div><strong>{{ data.tests.pass_rate == null ? '无结果' : data.tests.pass_rate + '%' }}</strong>测试通过率</div>
      </div>
      <div v-if="severityEntries.length || riskTrend.length" class="report-chart-grid">
        <div v-if="severityEntries.length"><h3>风险等级分布</h3>
          <ReportChart label="风险等级分布" :option="series(severityEntries.map(x=>x[0]),severityEntries.map(x=>x[1]),'bar',colors.risk)" /></div>
        <div v-if="riskTrend.length"><h3>风险评分趋势</h3>
          <ReportChart label="风险评分趋势" :option="series(riskTrend.map(x=>x.day),riskTrend.map(x=>x.score),'line')" /></div>
      </div>
      <p v-else>所选范围暂无可见风险评估。</p>
      <p v-if="data.tests.states.NOT_RUN">{{ data.tests.states.NOT_RUN }} 个计划测试未执行。</p>
      <div class="report-actions" v-if="!projectId">
        <RouterLink v-for="row in data.projects" :key="row.id" :to="'/projects/' + row.id + '/dashboard'">{{ row.name }}</RouterLink>
      </div>
      <dl v-if="projectId" class="report-summary-list">
        <template v-for="[name, counts] in groups" :key="name">
          <dt>{{ name }}</dt><dd>{{ Object.entries(counts).map(([key,value]) => key + ' ' + value).join(' · ') || '暂无记录' }}</dd>
        </template>
      </dl>
      <h3 v-if="activities.length">最近分析活动</h3>
      <ul v-if="activities.length"><li v-for="item in activities" :key="item.kind + item.id"><RouterLink :to="item.path">{{ item.title }}</RouterLink></li></ul>
    </template>
  </section>
</template>

<style src="./reports.css"></style>
