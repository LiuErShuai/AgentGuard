<script setup>
import { ElButton } from 'element-plus'
import { reactive, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import PageHeader from '../../components/common/PageHeader.vue'
import StatusTag from '../../components/common/StatusTag.vue'
import DependencyEntry from '../../components/dependency/DependencyEntry.vue'
import SymbolDetail from '../../components/structure/SymbolDetail.vue'
import SymbolTree from '../../components/structure/SymbolTree.vue'
import { getAnalyzedFile } from '../../api/structures.js'
import { useStructuresStore } from '../../stores/structures.js'
import { useReportContext } from '../../stores/reportContext.js'
import { normalizeError } from '../../utils/error.js'
import { localDate } from '../../utils/project.js'
import { analysisStates, symbolChanges, symbolTypes } from '../../utils/structure.js'

const route = useRoute()
const store = useStructuresStore()
const context = useReportContext()
const fileFilters = reactive({ keyword: '', status: '' })
const symbolFilters = reactive({ keyword: '', symbol_type: '', change_type: '' })
const fileError = ref('')
const tab = ref('tree')
const fileSize = 30
const symbolSize = 100
const refSize = 30

const clear = (obj) => Object.keys(obj).forEach((key) => { obj[key] = '' })
const sum = (stats, group) => stats[`added_${group}`] + stats[`deleted_${group}`] + stats[`modified_${group}`]
const params = (obj) => Object.fromEntries(Object.entries(obj).map(([key, value]) => [key, value.trim() || undefined]))
function loadFiles(page = 1) {
  return store.files(route.params.analysisId, { ...params(fileFilters), page, page_size: fileSize })
}
function loadChanges(page = 1) {
  if (!store.selectedFile) return
  return store.changes(route.params.analysisId, { ...params(symbolFilters), page,
    page_size: symbolSize, file_id: store.selectedFile.file_id })
}
function choose(file) {
  clear(symbolFilters)
  tab.value = 'tree'
  store.selectFile(file)
  loadChanges()
}
function loadReferences(kind, page = 1) {
  if (!store.selectedFile) return
  tab.value = kind
  store.references(route.params.analysisId, kind,
    { page, page_size: refSize, file_id: store.selectedFile.file_id, side: 'target' })
}
watch(() => [route.params.analysisId, route.query.file], async ([id, fileId], _, onCleanup) => {
  if (!id) return
  const controller = new AbortController()
  onCleanup(() => controller.abort())
  fileError.value = ''
  clear(fileFilters)
  await store.open(id)
  if (controller.signal.aborted || String(store.currentAnalysis?.id) !== String(id)) return
  context.selectComparison(store.currentAnalysis)
  await loadFiles()
  if (controller.signal.aborted) return
  const first = store.analyzedFiles?.items[0]
  if (typeof fileId === 'string' && /^\d+$/.test(fileId)) {
    try {
      const chosen = await getAnalyzedFile(id, fileId, { signal: controller.signal })
      if (!controller.signal.aborted) choose(chosen)
    } catch (problem) {
      if (!controller.signal.aborted) fileError.value = normalizeError(problem).message
    }
  } else if (first) choose(first)
}, { immediate: true })
</script>

<template>
  <RouterLink v-if="store.currentAnalysis" class="project-back project-link"
    :to="`/changes/${store.currentAnalysis.comparison_id}`">返回 Git 比较详情</RouterLink>
  <PageHeader title="代码结构分析" :description="store.currentAnalysis?.project_name" />
  <p v-if="store.loading.analysis" role="status">正在读取结构分析…</p>
  <p v-if="store.errors.analysis || fileError" class="git-error" role="alert">{{ store.errors.analysis || fileError }}</p>
  <template v-if="store.currentAnalysis">
    <DependencyEntry :structure-id="store.currentAnalysis.id" :structure-status="store.currentAnalysis.status" />
    <section class="panel git-workspace">
      <div class="git-inline">
        <StatusTag :status="store.currentAnalysis.status" :label="analysisStates[store.currentAnalysis.status]" />
        <time>{{ localDate(store.currentAnalysis.created_at) }}</time>
        <span class="git-muted">{{ store.currentAnalysis.analyzer_version }} · {{ store.currentAnalysis.parser_version }}</span>
      </div>
      <div class="git-versions git-range">
        <div class="git-version"><span>基准</span><code>{{ store.currentAnalysis.base_commit_sha || '空文件树' }}</code></div>
        <div class="git-version"><span>目标</span><code>{{ store.currentAnalysis.target_commit_sha }}</code></div>
      </div>
      <dl class="git-stats" aria-label="分析统计">
        <div><dt>已分析文件</dt><dd>{{ store.statistics.analyzed_files }}</dd></div>
        <div><dt>变更函数</dt><dd>{{ sum(store.statistics, 'functions') }}</dd></div>
        <div><dt>变更类</dt><dd>{{ sum(store.statistics, 'classes') }}</dd></div>
        <div><dt>变更方法</dt><dd>{{ sum(store.statistics, 'methods') }}</dd></div>
        <div><dt>签名变化</dt><dd>{{ store.statistics.signature_changed_symbols }}</dd></div>
        <div><dt>失败 / 跳过 / 不支持</dt>
          <dd>{{ store.statistics.failed_files }} / {{ store.statistics.skipped_files }} / {{ store.statistics.unsupported_files }}</dd>
        </div>
      </dl>
      <p class="git-muted">类级汇总和方法级明细分别计数。结果仅描述静态结构。</p>
      <p v-for="warning in store.warnings" :key="warning" class="git-error">{{ warning }}</p>
    </section>
    <div class="structure-layout">
      <section class="panel structure-column" aria-label="文件分析结果">
        <h2>文件</h2>
        <form class="structure-filter" @submit.prevent="loadFiles()">
          <input v-model="fileFilters.keyword" aria-label="搜索分析文件" placeholder="搜索文件路径" maxlength="200">
          <select v-model="fileFilters.status" aria-label="文件分析状态">
            <option value="">全部状态</option>
            <option v-for="[key, label] in Object.entries(analysisStates)" :key="key" :value="key">{{ label }}</option>
          </select>
          <ElButton native-type="submit" size="small">筛选文件</ElButton>
        </form>
        <p v-if="store.loading.files" role="status">正在读取文件…</p>
        <p v-else-if="store.errors.files" class="git-error">{{ store.errors.files }}</p>
        <p v-else-if="!store.analyzedFiles?.items.length" class="git-muted">没有匹配的文件。</p>
        <ul v-else class="git-files">
          <li v-for="file in store.analyzedFiles.items" :key="file.file_id">
            <button type="button" :aria-pressed="file.file_id === store.selectedFile?.file_id" @click="choose(file)">
              <code>{{ file.new_path || file.old_path }}</code>
              <span>{{ analysisStates[file.status] }} · {{ file.changed_symbols }} 个变更符号</span>
            </button>
          </li>
        </ul>
        <div v-if="store.analyzedFiles?.total > fileSize" class="git-pagination">
          <ElButton :disabled="store.analyzedFiles.page === 1" @click="loadFiles(store.analyzedFiles.page - 1)">上一页</ElButton>
          <ElButton :disabled="store.analyzedFiles.page * fileSize >= store.analyzedFiles.total" @click="loadFiles(store.analyzedFiles.page + 1)">下一页</ElButton>
        </div>
      </section>
      <section class="panel structure-column" aria-label="符号与引用">
        <h2>符号与引用</h2>
        <template v-if="store.selectedFile">
          <p v-if="store.selectedFile.text_only" class="git-muted">文本有变更，AST 结构无变化。</p>
          <p v-for="problem in store.selectedFile.diagnostics" :key="`${problem.side}-${problem.code}`" class="git-error">
            {{ problem.side ? (problem.side === 'base' ? '基准 · ' : '目标 · ') : '' }}{{ problem.message }}
          </p>
          <p v-for="warning in store.selectedFile.warnings" :key="warning" class="git-error">{{ warning }}</p>
          <div class="git-inline structure-entry-row">
            <ElButton size="small" :type="tab === 'tree' ? 'primary' : undefined" @click="tab = 'tree'">符号树</ElButton>
            <ElButton size="small" @click="loadReferences('imports')">目标导入</ElButton>
            <ElButton size="small" @click="loadReferences('calls')">目标调用点</ElButton>
          </div>
          <template v-if="tab === 'tree'">
            <form class="structure-filter" @submit.prevent="loadChanges()">
              <input v-model="symbolFilters.keyword" aria-label="搜索符号" maxlength="200" placeholder="限定名称">
              <select v-model="symbolFilters.symbol_type" aria-label="符号类型">
                <option value="">全部符号</option>
                <option v-for="[key, label] in Object.entries(symbolTypes)" :key="key" :value="key">{{ label }}</option>
              </select>
              <select v-model="symbolFilters.change_type" aria-label="符号变更类型">
                <option value="">全部变更</option>
                <option v-for="[key, label] in Object.entries(symbolChanges)" :key="key" :value="key">{{ label }}</option>
              </select>
              <ElButton native-type="submit" size="small">筛选符号</ElButton>
            </form>
            <p v-if="store.loading.changes" role="status">正在读取符号…</p>
            <p v-else-if="store.errors.changes" class="git-error">{{ store.errors.changes }}</p>
            <SymbolTree v-else-if="store.symbolChanges?.items.length" :items="store.symbolChanges.items"
              @select="store.detail(route.params.analysisId, $event)" />
            <p v-else class="git-muted">没有可展示的符号。</p>
            <div v-if="store.symbolChanges?.total > symbolSize" class="git-pagination">
              <ElButton :disabled="store.symbolChanges.page === 1" @click="loadChanges(store.symbolChanges.page - 1)">上一页</ElButton>
              <ElButton :disabled="store.symbolChanges.page * symbolSize >= store.symbolChanges.total"
                @click="loadChanges(store.symbolChanges.page + 1)">下一页</ElButton>
            </div>
          </template>
          <template v-else>
            <p class="git-muted">仅显示目标版本静态提取的表达式。</p>
            <p v-if="store.loading[tab]" role="status">正在读取引用…</p>
            <p v-else-if="store.errors[tab]" class="git-error">{{ store.errors[tab] }}</p>
            <p v-else-if="!store[tab]?.items.length">暂无记录。</p>
            <ul v-else class="structure-list">
              <li v-for="(item, index) in store[tab].items" :key="index">
                L{{ item.line_number }} · <code>{{ item.callee_expression || [item.module, item.imported_name].filter(Boolean).join(' · ') }}</code>
              </li>
            </ul>
            <div v-if="store[tab]?.total > refSize" class="git-pagination">
              <ElButton :disabled="store[tab].page === 1" @click="loadReferences(tab, store[tab].page - 1)">上一页</ElButton>
              <ElButton :disabled="store[tab].page * refSize >= store[tab].total" @click="loadReferences(tab, store[tab].page + 1)">下一页</ElButton>
            </div>
          </template>
        </template>
        <p v-else class="git-muted">请先选择一个文件。</p>
      </section>
      <section class="panel structure-column">
        <p v-if="store.loading.detail" role="status">正在读取符号详情…</p>
        <p v-else-if="store.errors.detail" class="git-error">{{ store.errors.detail }}</p>
        <SymbolDetail v-else-if="store.selectedSymbolChange" :item="store.selectedSymbolChange"
          :comparison-id="store.currentAnalysis.comparison_id" />
        <div v-else><h2>符号详情</h2><p class="git-muted">选择符号查看签名和 Git Diff 证据。</p></div>
      </section>
    </div>
  </template>
</template>
