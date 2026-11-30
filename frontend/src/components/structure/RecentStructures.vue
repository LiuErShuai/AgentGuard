<script setup>
import { onMounted } from 'vue'
import { useStructuresStore } from '../../stores/structures.js'
import { localDate } from '../../utils/project.js'
import { analysisStates } from '../../utils/structure.js'

const store = useStructuresStore()
onMounted(() => store.loadRecent())
</script>

<template>
  <section class="panel git-workspace" aria-label="最近结构分析">
    <div class="section-heading"><div><h2>最近结构分析</h2>
      <p v-if="store.recent && !store.errors.recent">已保存 {{ store.recent.total }} 条结构分析</p>
    </div></div>
    <p v-if="store.loading.recent">正在读取结构分析记录…</p>
    <p v-else-if="store.errors.recent" class="git-error" role="alert">{{ store.errors.recent }}</p>
    <p v-else-if="store.recent && !store.recent.items.length" class="git-muted">暂无结构分析记录。</p>
    <ul v-else-if="store.recent" class="git-commits">
      <li v-for="item in store.recent.items" :key="item.id">
        <RouterLink :to="`/structures/${item.id}`" class="project-link">{{ item.project_name }}</RouterLink>
        <span>{{ analysisStates[item.status] }} · {{ item.statistics.changed_symbols }} 个变更符号</span>
        <time>{{ localDate(item.created_at) }}</time>
      </li>
    </ul>
  </section>
</template>
