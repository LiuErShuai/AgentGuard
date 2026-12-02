<script setup>
import { ElButton } from 'element-plus'
import StatusTag from '../../components/common/StatusTag.vue'
import { reactive, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import PageHeader from '../../components/common/PageHeader.vue'
import ChangeStatistics from '../../components/diff/ChangeStatistics.vue'
import DiffViewer from '../../components/diff/DiffViewer.vue'
import ComparisonStructureEntry from '../../components/structure/ComparisonStructureEntry.vue'
import DependencyEntry from '../../components/dependency/DependencyEntry.vue'
import { useChangesStore } from '../../stores/changes.js'
import { useReportContext } from '../../stores/reportContext.js'
import { changeTypes, comparisonStates } from '../../utils/git.js'
import { localDate } from '../../utils/project.js'

const route = useRoute()
const store = useChangesStore()
const context = useReportContext()
const search = reactive({ keyword: '', change_type: '', is_binary: '', sort_by: 'path', sort_order: 'asc' })
const selected = ref(null)
const filePage = ref(1)
const pageSize = 30
function pick(file) {
  selected.value = file.id
  return store.loadFile(route.params.comparisonId, file.id)
}
async function loadFiles(page = 1) {
  const id = route.params.comparisonId
  filePage.value = page
  await store.loadFiles(id, {
    page, page_size: pageSize, keyword: search.keyword.trim() || undefined,
    change_type: search.change_type || undefined, is_binary: search.is_binary || undefined,
    sort_by: search.sort_by, sort_order: search.sort_order,
  })
  if (route.params.comparisonId !== id || store.errors.files || store.loading.files) return
  const first = store.changedFiles?.items[0]
  if (first) pick(first)
  else selected.value = null
}
watch(() => [route.params.comparisonId, route.query.file], async ([id, requested]) => {
  if (!id) return
  selected.value = null
  Object.assign(search, { keyword: '', change_type: '', is_binary: '', sort_by: 'path', sort_order: 'asc' })
  await store.open(id)
  if (route.params.comparisonId === id && String(store.currentComparison?.comparison_id) === id) {
    context.selectComparison(store.currentComparison)
  }
  if (route.params.comparisonId === id && route.query.file === requested &&
    String(store.currentComparison?.comparison_id) === id && store.currentComparison.statistics) {
    await loadFiles()
    const fileId = Number(requested)
    if (route.params.comparisonId === id && route.query.file === requested &&
      Number.isSafeInteger(fileId) && fileId > 0) await pick({ id: fileId })
  }
}, { immediate: true })
</script>

<template>
  <RouterLink class="project-back project-link" to="/changes/history">返回比较历史</RouterLink>
  <PageHeader title="代码差异" :description="store.currentComparison?.project_name" />
  <p v-if="store.loading.comparison" role="status">正在读取比较…</p>
  <p v-if="store.errors.comparison" class="git-error" role="alert">{{ store.errors.comparison }}</p>
  <template v-if="store.currentComparison">
    <section class="panel git-workspace">
      <div class="git-inline">
        <StatusTag :status="store.currentComparison.status" :label="comparisonStates[store.currentComparison.status]" />
        <span>{{ store.currentComparison.compare_mode === 'parent' ? '父提交比较' : '自定义比较' }}</span>
        <time>{{ localDate(store.currentComparison.created_at) }}</time>
      </div>
      <div class="git-versions git-range">
        <div class="git-version"><span>基准版本</span><code>{{ store.currentComparison.base_commit_sha || '空文件树' }}</code></div>
        <div class="git-version"><span>目标版本</span><code>{{ store.currentComparison.target_commit_sha }}</code></div>
      </div>
      <p v-for="warning in store.currentComparison.warnings" :key="warning" class="git-error">{{ warning }}</p>
    </section>
    <ChangeStatistics v-if="store.currentComparison.statistics" :statistics="store.currentComparison.statistics" />
    <ComparisonStructureEntry :comparison-id="store.currentComparison.comparison_id" :file-id="selected || undefined" />
    <DependencyEntry :comparison-id="store.currentComparison.comparison_id" />
    <section v-if="store.currentComparison.statistics" class="panel git-workspace git-diff-layout">
      <div class="git-file-panel">
        <h2>变更文件</h2>
        <form class="git-file-filters" @submit.prevent="loadFiles()">
          <label>路径<input v-model="search.keyword" maxlength="255" placeholder="搜索文件路径"></label>
          <label>变更类型<select v-model="search.change_type" aria-label="变更类型">
            <option value="">全部类型</option><option v-for="[key, label] in Object.entries(changeTypes)" :key="key" :value="key">{{ label }}</option>
          </select></label>
          <label>内容<select v-model="search.is_binary" aria-label="文件内容">
            <option value="">全部文件</option><option value="true">二进制</option><option value="false">文本</option>
          </select></label>
          <label>排序<select v-model="search.sort_by">
            <option value="path">路径</option><option value="additions">新增行</option><option value="deletions">删除行</option>
          </select></label>
          <label>方向<select v-model="search.sort_order">
            <option value="asc">升序</option><option value="desc">降序</option>
          </select></label>
          <ElButton native-type="submit">筛选文件</ElButton>
        </form>
        <p v-if="store.loading.files" role="status">正在读取文件…</p>
        <p v-else-if="store.errors.files" class="git-error">{{ store.errors.files }}</p>
        <p v-else-if="store.changedFiles && !store.changedFiles.items.length" class="git-muted">没有匹配的变更文件。</p>
        <ul v-else-if="store.changedFiles" class="git-files">
          <li v-for="file in store.changedFiles.items" :key="file.id">
            <button type="button" :aria-pressed="selected === file.id" @click="pick(file)">
              <code>{{ file.new_path || file.old_path }}</code>
              <span>{{ changeTypes[file.change_type] }} <template v-if="file.is_binary">· 二进制</template>
                <template v-else-if="file.additions !== null">· +{{ file.additions }} −{{ file.deletions }}</template>
                <template v-else>· 行数未知</template></span>
            </button>
          </li>
        </ul>
        <div v-if="store.changedFiles?.total > pageSize" class="git-pagination">
          <ElButton :disabled="filePage === 1" @click="loadFiles(filePage - 1)">上一页</ElButton>
          <ElButton :disabled="filePage * pageSize >= store.changedFiles.total" @click="loadFiles(filePage + 1)">下一页</ElButton>
        </div>
      </div>
      <div class="git-diff-body" :aria-busy="store.loading.file">
        <p v-if="selected && store.loading.file" role="status">正在读取 Patch…</p>
        <div v-else-if="selected && store.errors.file" class="git-error">
          <p>{{ store.errors.file }}</p><ElButton @click="store.loadFile(route.params.comparisonId, selected)">重试</ElButton>
        </div>
        <DiffViewer v-else-if="selected && store.fileDiff?.id === selected" :file="store.fileDiff"
          :focus-side="String(route.query.side || '')" :focus-line="Number(route.query.line) || 0" />
        <p v-else class="git-muted">从文件列表选择要查看的差异。</p>
      </div>
    </section>
  </template>
</template>
