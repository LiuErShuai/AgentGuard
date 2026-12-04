<script setup>
import { ElButton } from 'element-plus'
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { getComparisonDependencies, getStructureDependencies } from '../../api/dependencies.js'
import { getStructureAnalyses } from '../../api/structures.js'
import { useDependenciesStore } from '../../stores/dependencies.js'
import { latestRequests } from '../../utils/latest.js'
import { normalizeError } from '../../utils/error.js'

const props = defineProps({ comparisonId: Number, structureId: Number, structureStatus: String })
const router = useRouter()
const store = useDependenciesStore()
const { run, cancel, loading, errors } = latestRequests()
const structures = ref([])
const records = ref([])
const error = ref('')
const roots = ref('.')
const thirdParty = ref('')
/** @type {import('vue').Ref<number | null>} */
const selected = ref(null)
const latest = computed(() => records.value[0])
const split = (value) => value.split(',').map((item) => item.trim()).filter(Boolean)

watch(() => [props.comparisonId, props.structureId], ([comparison, structure]) => {
  selected.value = structure ?? null
  records.value = structures.value = []
  error.value = ''
  if (structure || comparison) {
    run('history', (options) => structure ? getStructureDependencies(structure, { page_size: 5 }, options)
      : getComparisonDependencies(comparison, { page_size: 5 }, options), (value) => { records.value = value.items })
  } else cancel('history')
  if (!structure && comparison) {
    run('structures', (options) => getStructureAnalyses(comparison, { page_size: 20 }, options), (value) => {
      structures.value = value.items.filter((item) => ['completed', 'partial'].includes(item.status))
      selected.value = structures.value[0]?.id ?? null
    })
  } else cancel('structures')
}, { immediate: true })
onBeforeUnmount(() => {
  cancel('history')
  cancel('structures')
})

async function create() {
  if (!selected.value || store.creating) return
  error.value = ''
  const source = selected.value
  const startingRoute = router.currentRoute.value.fullPath
  try {
    const result = await store.create(source, { source_roots: split(roots.value), third_party: split(thirdParty.value) })
    if (result && router.currentRoute.value.fullPath === startingRoute) router.push(`/dependencies/${result.id}`)
  } catch (problem) { error.value = normalizeError(problem).message }
}
</script>

<template>
  <section class="panel git-workspace dependency-entry" aria-label="依赖分析">
    <div class="section-heading">
      <div><h2>依赖分析</h2><p>查看固定 Git 版本的依赖关系与静态影响范围。</p></div>
      <ElButton type="primary" :loading="store.creating"
        :disabled="!selected || structureStatus === 'failed'" @click="create">开始依赖分析</ElButton>
    </div>
    <label v-if="structures.length" class="dependency-field">使用结构分析
      <select v-model="selected"><option v-for="row in structures" :key="row.id" :value="row.id">#{{ row.id }} · {{ row.status === 'partial' ? '部分完成' : '已完成' }}</option></select>
    </label>
    <p v-else-if="!structureId && !loading.structures && !errors.structures" class="git-muted">先完成此比较的代码结构分析。</p>
    <p v-if="structureStatus === 'failed'" class="git-muted">当前结构分析没有可用结果。</p>
    <details v-if="selected" class="dependency-graph-list">
      <summary>源码目录与外部模块</summary>
      <div class="dependency-tools">
        <label class="dependency-field">源码根目录
          <input v-model="roots" maxlength="512" placeholder="., backend">
        </label>
        <label class="dependency-field">已知第三方模块
          <input v-model="thirdParty" maxlength="512" placeholder="numpy, pandas">
        </label>
      </div>
      <p class="git-muted">多项用英文逗号分隔。点号表示仓库根目录。</p>
    </details>
    <p v-if="error || errors.history || errors.structures" role="alert" class="git-error">{{ error || errors.history || errors.structures }}</p>
    <template v-if="latest">
      <div class="git-inline structure-entry-row">
        <span>{{ latest.status === 'partial' ? '部分完成' : '已完成' }} · 直接影响 {{ latest.graph_statistics.direct_impacted_nodes }} ·
          传递影响 {{ latest.graph_statistics.transitive_impacted_nodes }} · 循环导入 {{ latest.graph_statistics.circular_dependency_groups }}</span>
        <RouterLink :to="`/dependencies/${latest.id}`" class="project-link">查看依赖图</RouterLink>
      </div>
      <details class="dependency-graph-list">
        <summary>已有依赖分析</summary>
        <ul><li v-for="row in records" :key="row.id">
          <RouterLink :to="`/dependencies/${row.id}`" class="project-link">分析 #{{ row.id }}</RouterLink>
          <code>{{ row.commit_sha.slice(0, 12) }}</code>
        </li></ul>
      </details>
    </template>
  </section>
</template>
