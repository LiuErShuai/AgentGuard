<script setup>
import { ElAlert, ElButton, ElSkeleton } from 'element-plus'
import { computed } from 'vue'
import { useProjectsStore } from '../../stores/projects.js'

const store = useProjectsStore()
const numbers = computed(() => {
  const stats = store.statistics
  return stats ? [
    { label: '项目总数', value: stats.total },
    { label: '正常仓库', value: stats.active, tone: 'normal' },
    { label: '空仓库', value: stats.empty },
    { label: '异常仓库', value: stats.missing + stats.invalid + stats.unavailable, tone: 'attention' },
  ] : []
})
</script>

<template>
  <section class="panel project-stats" aria-label="项目统计" :aria-busy="store.statisticsLoading">
    <div class="section-heading">
      <div><h2>项目统计</h2><p>按最近保存的仓库状态汇总。</p></div>
      <RouterLink v-if="$route.path !== '/projects'" class="project-link" to="/projects">管理项目</RouterLink>
    </div>
    <ElSkeleton v-if="store.statisticsLoading" :rows="1" animated aria-label="正在获取项目统计" />
    <ElAlert v-else-if="store.statisticsError" title="项目统计获取失败" type="warning"
      :closable="false" show-icon>
      <p>{{ store.statisticsError }}</p>
      <ElButton text type="primary" @click="store.loadStatistics()">重新获取</ElButton>
    </ElAlert>
    <dl v-else-if="numbers.length" class="project-metrics">
      <div v-for="{ label, value, tone } in numbers" :key="label" :data-tone="tone">
        <dt>{{ label }}</dt><dd class="mono">{{ value }}</dd>
      </div>
    </dl>
  </section>
</template>
