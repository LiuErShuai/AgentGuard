<script setup>
import { onMounted } from 'vue'
import { ElButton } from 'element-plus'
import { useChangesStore } from '../../stores/changes.js'
import { comparisonStates, shortSha } from '../../utils/git.js'
import { localDate } from '../../utils/project.js'
const store = useChangesStore()
const load = () => store.history({ page_size: 3 })
onMounted(load)
</script>

<template>
  <section class="panel git-workspace" aria-label="最近 Git 比较">
    <div class="section-heading">
      <div><h2>最近 Git 比较</h2>
        <p v-if="store.comparisonHistory && !store.loading.history && !store.errors.history">
          已保存 {{ store.comparisonHistory.total }} 条比较
          <template v-if="store.comparisonHistory.items.length"> · 最近 {{ localDate(store.comparisonHistory.items[0].created_at) }}</template>
        </p>
      </div>
      <RouterLink to="/changes/history" class="project-link">比较历史</RouterLink>
    </div>
    <p v-if="store.loading.history">正在读取比较记录…</p>
    <div v-else-if="store.errors.history" class="git-error" role="alert">
      <p>比较统计获取失败。{{ store.errors.history }}</p>
      <ElButton text @click="load">重试</ElButton>
    </div>
    <p v-else-if="store.comparisonHistory && !store.comparisonHistory.items.length">暂无比较记录。</p>
    <ul v-else-if="store.comparisonHistory" class="git-commits">
      <li v-for="row in store.comparisonHistory.items" :key="row.comparison_id">
        <RouterLink :to="`/changes/${row.comparison_id}`" class="project-link">{{ row.project_name }}</RouterLink>
        <code>{{ shortSha(row.base_commit_sha) }} → {{ shortSha(row.target_commit_sha) }}</code>
        <span>{{ comparisonStates[row.status] }}</span>
      </li>
    </ul>
  </section>
</template>
