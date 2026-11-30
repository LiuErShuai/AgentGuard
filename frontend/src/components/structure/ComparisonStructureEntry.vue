<script setup>
import { ElButton } from 'element-plus'
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useStructuresStore } from '../../stores/structures.js'
import { normalizeError } from '../../utils/error.js'
import { localDate } from '../../utils/project.js'
import { analysisStates } from '../../utils/structure.js'

const props = defineProps({ comparisonId: { type: Number, required: true }, fileId: Number })
const store = useStructuresStore()
const route = useRoute()
const router = useRouter()
const error = ref('')
const ready = computed(() => store.availability?.ready && store.availability.supported_files > 0)
const latest = computed(() => store.history?.page === 1 ? store.history.items[0] : null)
watch(() => props.comparisonId, (id) => { error.value = ''; store.list(id) }, { immediate: true })

async function run() {
  if (!ready.value || store.creating) return
  const id = props.comparisonId
  const selected = props.fileId
  error.value = ''
  try {
    const result = await store.create(id)
    if (result && route.name === 'change-detail' && String(route.params.comparisonId) === String(id)) {
      const query = selected ? { file: selected } : {}
      router.push({ name: 'structure-analysis', params: { analysisId: result.id }, query })
    }
  } catch (problem) { error.value = normalizeError(problem).message }
}
</script>

<template>
  <section class="panel git-workspace" aria-label="代码结构分析">
    <div class="section-heading">
      <div><h2>代码结构分析</h2><p>比较已固定版本的 Python 符号、签名和行级证据。</p></div>
      <ElButton type="primary" :disabled="!ready" :loading="store.creating" @click="run">开始代码结构分析</ElButton>
    </div>
    <p v-if="store.loading.availability" role="status">正在检查可分析文件…</p>
    <p v-if="store.errors.availability || store.errors.history || error" class="git-error" role="alert">
      {{ error || store.errors.availability || store.errors.history }}
    </p>
    <p v-if="store.availability && !store.availability.ready">此比较还没有可分析的结果。</p>
    <p v-else-if="store.availability && !store.availability.supported_files">此比较没有可分析的 Python 文本文件。</p>
    <p v-else-if="store.availability" class="git-muted">{{ store.availability.supported_files }} 个 Python 文件可分析。</p>
    <div v-if="latest" class="git-inline structure-entry-row">
      <span>{{ analysisStates[latest.status] }} · {{ latest.statistics.changed_symbols }} 个变更符号</span>
      <RouterLink class="project-link" :to="`/structures/${latest.id}`">查看已有结构分析</RouterLink>
      <RouterLink v-if="fileId" class="project-link"
        :to="{ name: 'structure-analysis', params: { analysisId: latest.id }, query: { file: fileId } }">查看当前文件的结构</RouterLink>
    </div>
    <details v-if="store.history?.total" class="structure-history">
      <summary>历史分析（{{ store.history.total }}）</summary>
      <ul class="structure-list">
        <li v-for="item in store.history.items" :key="item.id">
          <RouterLink class="project-link" :to="`/structures/${item.id}`">{{ localDate(item.created_at) }} · {{ analysisStates[item.status] }}</RouterLink>
        </li>
      </ul>
      <div v-if="store.history.total > 10" class="git-pagination">
        <ElButton :disabled="store.history.page === 1" @click="store.list(comparisonId, store.history.page - 1)">上一页</ElButton>
        <ElButton :disabled="store.history.page * 10 >= store.history.total" @click="store.list(comparisonId, store.history.page + 1)">下一页</ElButton>
      </div>
    </details>
  </section>
</template>
