<script setup>
import { ElButton } from 'element-plus'
import { ref, watch } from 'vue'
import { getDependencyHistory, getImpactHistory } from '../../api/dependencies.js'
import { latestRequests } from '../../utils/latest.js'
import { localDate } from '../../utils/project.js'
import { impactLabels } from '../../utils/dependency.js'

const props = defineProps({ compact: Boolean, project: String })
const history = ref(null)
const impacts = ref(null)
const { loading, errors, run } = latestRequests()
function load(page = 1) {
  return run('history', (options) => getDependencyHistory({
    page, page_size: props.compact ? 3 : 15, project_id:props.project || undefined,
  }, options),
    (value) => { history.value = value })
}
watch(() => [props.compact,props.project], () => {
  history.value = impacts.value = null
  load()
  run('impacts', (options) => getImpactHistory(null, { page_size: 3, project_id:props.project || undefined }, options),
    (value) => { impacts.value = value })
}, { immediate: true })
</script>

<template>
  <section class="panel git-workspace" aria-label="最近依赖分析">
    <div class="section-heading">
      <div><h2>{{ compact ? '最近依赖分析' : '依赖分析记录' }}</h2><p v-if="history">已保存 {{ history.total }} 条依赖分析</p></div>
      <RouterLink v-if="compact" class="project-link" to="/dependencies">查看全部</RouterLink>
      <RouterLink v-else class="project-link" :to="{path:'/changes/history',query:{project:project || undefined}}">打开 Git 比较历史</RouterLink>
    </div>
    <p v-if="loading.history" role="status">正在读取依赖分析…</p>
    <p v-else-if="errors.history" class="git-error" role="alert">{{ errors.history }}</p>
    <p v-else-if="history && !history.items.length" class="git-muted">打开 Git 比较或结构分析，创建第一条依赖分析。</p>
    <ul v-else-if="history" class="git-commits">
      <li v-for="row in history.items" :key="row.id">
        <RouterLink class="project-link" :to="`/dependencies/${row.id}`">{{ row.project_name }}</RouterLink>
        <span>{{ row.status === 'partial' ? '部分完成' : '已完成' }} · {{ row.graph_statistics.total_nodes }} 节点 ·
          {{ row.graph_statistics.total_edges }} 关系 · {{ row.graph_statistics.circular_dependency_groups }} 组循环导入</span>
        <time>{{ localDate(row.created_at) }}</time>
      </li>
    </ul>
    <div v-if="!compact && history?.total > history?.page_size" class="git-pagination">
      <ElButton size="small" :disabled="history.page === 1" @click="load(history.page - 1)">上一页</ElButton>
      <ElButton size="small" :disabled="history.page * history.page_size >= history.total" @click="load(history.page + 1)">下一页</ElButton>
    </div>
    <details v-if="impacts?.items.length" class="dependency-graph-list">
      <summary>最近影响分析</summary>
      <ul><li v-for="row in impacts.items" :key="row.id">
        <RouterLink class="project-link" :to="{ path: `/dependencies/${row.analysis_id}`, query: { impact: row.id } }">
          {{ row.project_name }} · {{ impactLabels[row.impact_type] }}
        </RouterLink><time>{{ localDate(row.created_at) }}</time>
      </li></ul>
    </details>
  </section>
</template>
