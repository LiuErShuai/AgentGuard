<script setup>
import { ElButton, ElMessageBox } from 'element-plus'
import { computed, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import PageHeader from '../../components/common/PageHeader.vue'
import CommitSelector from '../../components/git/CommitSelector.vue'
import IndexingProgress from '../../components/knowledge/IndexingProgress.vue'
import KnowledgeSearch from '../../components/knowledge/KnowledgeSearch.vue'
import { getCommits } from '../../api/commits.js'
import { getProjects } from '../../api/projects.js'
import { documentLabels, jobLabels, jobRunning, useKnowledgeStore } from '../../stores/knowledge.js'
import { numericContext, useReportContext } from '../../stores/reportContext.js'
import { latestRequests } from '../../utils/latest.js'
import { localDate } from '../../utils/project.js'

const route = useRoute()
const router = useRouter()
const store = useKnowledgeStore()
const context = useReportContext()
const data = store.data
const { run, errors: auxiliaryErrors } = latestRequests()
const id = computed(() => route.params.knowledgeId)
const project = computed(() => numericContext(route.query.project))
const projects = ref([])
const commits = ref([])
const commit = ref(null)
const tab = ref('documents')
const consent = ref(false)
const includeAnalysis = ref(true)
const paths = ref('')
const editing = ref(false)
const form = reactive({ project_id: '', name: '', description: '' })
const filters = reactive({ commit_sha: '', document_type: '', keyword: '', page: 1, page_size: 20 })
const external = computed(() => data.base?.embedding_provider === 'openai')
const actionLocked = computed(() => store.busy || jobRunning(data.job))

const listBases = (page) => store.list({ page, page_size:20, project_id:project.value || undefined })
watch([id,project], async ([value,projectId], _, onCleanup) => {
  let active = true
  onCleanup(() => { active = false })
  tab.value = 'documents'
  consent.value = false
  commit.value = null
  commits.value = []
  filters.commit_sha = filters.document_type = filters.keyword = ''
  filters.page = 1
  if (!value) {
    form.project_id = projectId
    listBases(1)
    run('projects', (options) => getProjects({ page_size: 100 }, options), (result) => { projects.value = result.items })
    return
  }
  await store.open(value)
  if (active && String(data.base?.id) === value && data.base.status !== 'deleting') {
    context.select(data.base.project_id)
    run('commits', (options) => getCommits(data.base.project_id, { page_size: 100 }, options),
      (result) => { commits.value = result.items })
  }
}, { immediate: true })

watch(() => [id.value, data.job?.id, data.job?.status, store.errors.job], ([routeId, jobId, status, error], _, onCleanup) => {
  if (!routeId || !jobId || !jobRunning({ status }) || error) return
  let active = true
  let timer
  async function poll() {
    await store.monitor(jobId)
    if (active && jobRunning(data.job) && !store.errors.job) timer = setTimeout(poll, 650)
  }
  timer = setTimeout(poll, 350)
  onCleanup(() => { active = false; clearTimeout(timer) })
})

async function save() {
  if (!form.name.trim()) return
  const payload = { name: form.name, description: form.description.trim() || null }
  if (id.value) {
    if (await store.update(id.value, payload)) editing.value = false
  } else {
    const result = await store.create({ ...payload, project_id: Number(form.project_id) })
    if (result) router.push(`/knowledge/${result.id}`)
  }
}
function edit() {
  form.name = data.base.name
  form.description = data.base.description || ''
  editing.value = true
}
function index(rebuild) {
  if (!commit.value) return
  store.start({ commit_sha: commit.value.sha, files: paths.value.split(/\r?\n/).map((item) => item.trim()).filter(Boolean),
    include_analysis: includeAnalysis.value, allow_external: consent.value }, rebuild)
}
function listDocuments(page = 1) {
  filters.page = page
  const params = { ...filters, commit_sha: filters.commit_sha || undefined,
    document_type: filters.document_type || undefined }
  return store.documents(params)
}
async function confirm(text, action) {
  try { await ElMessageBox.confirm(text, '确认删除', { confirmButtonText: '删除', cancelButtonText: '取消', type: 'warning' }) }
  catch { return }
  await action()
}
function remove() {
  confirm('删除知识库和其中的向量索引？', async () => {
    if (await store.remove(id.value)) router.push('/knowledge')
  })
}
function removeDocument(row) {
  confirm(`删除 ${row.file_path} 在所选提交中的索引？`, () => store.removeDocument(row.id, {
    ...filters, commit_sha: filters.commit_sha || undefined, document_type: filters.document_type || undefined,
  }))
}
</script>

<template>
  <RouterLink v-if="id" to="/knowledge" class="project-link project-back">返回知识库列表</RouterLink>
  <PageHeader :title="id ? data.base?.name || '知识库详情' : '项目知识库'"
    :description="id ? data.base?.description : '从指定 Git 提交检索带出处的代码与文档。'" />
  <p v-if="store.actionError" role="alert" class="git-error">{{ store.actionError }}</p>
  <template v-if="!id">
    <form class="panel git-workspace knowledge-panel" aria-label="创建知识库" @submit.prevent="save">
      <h2>创建知识库</h2>
      <div class="dependency-tools">
        <label class="dependency-field">关联项目<select v-model="form.project_id" aria-label="关联项目" required>
          <option value="">选择项目</option><option v-for="project in projects" :key="project.id" :value="project.id">{{ project.name }}</option>
        </select></label>
        <label class="dependency-field">知识库名称<input v-model.trim="form.name" maxlength="100" required></label>
        <label class="dependency-field">说明<input v-model="form.description" maxlength="2000"></label>
        <ElButton type="primary" native-type="submit" :disabled="!form.project_id" :loading="store.busy">创建知识库</ElButton>
      </div>
      <p v-if="auxiliaryErrors.projects" role="alert" class="git-error">{{ auxiliaryErrors.projects }}</p>
      <RouterLink class="project-link" to="/projects">管理关联项目</RouterLink>
    </form>
    <section class="panel git-workspace knowledge-panel" aria-label="知识库列表">
      <h2>知识库列表</h2>
      <p v-if="store.loading.bases" role="status">正在读取知识库…</p>
      <p v-else-if="store.errors.bases" class="git-error" role="alert">{{ store.errors.bases }}</p>
      <p v-else-if="data.bases && !data.bases.items.length" class="git-muted">尚未创建知识库。</p>
      <ul v-else-if="data.bases" class="git-commits">
        <li v-for="row in data.bases.items" :key="row.id">
          <RouterLink class="project-link" :to="`/knowledge/${row.id}`">{{ row.name }}</RouterLink>
          <span>{{ row.embedding_model }} · {{ row.default_commit?.slice(0, 12) || '待索引' }}</span>
          <time>{{ localDate(row.updated_at) }}</time>
        </li>
      </ul>
      <div v-if="data.bases?.total > data.bases?.page_size" class="git-pagination">
        <ElButton size="small" :disabled="data.bases.page === 1" @click="listBases(data.bases.page - 1)">上一页</ElButton>
        <ElButton size="small" :disabled="data.bases.page * data.bases.page_size >= data.bases.total"
          @click="listBases(data.bases.page + 1)">下一页</ElButton>
      </div>
    </section>
  </template>
  <template v-else>
    <p v-if="store.loading.base" role="status">正在读取知识库详情…</p>
    <p v-else-if="store.errors.base" role="alert" class="git-error">{{ store.errors.base }}</p>
    <template v-else-if="data.base">
      <section class="panel git-workspace knowledge-panel" aria-label="知识库详情">
        <div class="section-heading">
          <div><h2>索引概览</h2><p><RouterLink :to="`/projects/${data.base.project_id}`" class="project-link">关联项目 #{{ data.base.project_id }}</RouterLink></p></div>
          <div class="git-inline"><ElButton size="small" @click="edit">编辑</ElButton>
            <ElButton size="small" type="danger" plain :disabled="actionLocked" @click="remove">删除知识库</ElButton></div>
        </div>
        <p>{{ data.base.embedding_provider }} · <strong>{{ data.base.embedding_model }}</strong> · {{ data.base.embedding_dimension }} 维</p>
        <p><code>{{ data.base.collection_name }}</code></p>
        <p>默认提交 <code>{{ data.base.default_commit || '待索引' }}</code>
          <span class="structure-pill" :data-kind="data.base.status === 'ready' ? 'completed' : data.base.status">
            {{ { ready: '可检索', empty: '待索引', deleting: '清理中' }[data.base.status] }}
          </span>
        </p>
        <p v-if="store.errors.stats" role="alert" class="git-error">{{ store.errors.stats }}</p>
        <template v-else-if="data.stats">
          <dl class="git-stats">
            <div><dt>文档</dt><dd>{{ data.stats.documents }}</dd></div>
            <div><dt>分块</dt><dd>{{ data.stats.chunks }}</dd></div>
            <div><dt>向量</dt><dd>{{ data.stats.vectors }}</dd></div>
            <div><dt>最近索引</dt><dd>{{ data.stats.last_indexed_at ? localDate(data.stats.last_indexed_at) : '—' }}</dd></div>
          </dl>
          <p v-if="!data.stats.consistent" role="alert" class="git-error">向量与文档记录不一致，请重建索引。</p>
        </template>
        <form v-if="editing" class="dependency-tools" aria-label="编辑知识库" @submit.prevent="save">
          <label class="dependency-field">知识库名称<input v-model.trim="form.name" maxlength="100" required></label>
          <label class="dependency-field">说明<input v-model="form.description" maxlength="2000"></label>
          <ElButton native-type="submit" :loading="store.busy">保存</ElButton>
          <ElButton @click="editing = false">取消</ElButton>
        </form>
        <label v-if="external"><input v-model="consent" type="checkbox">
          授权将所选提交的筛选后分块和本次查询发送到已配置的 Embedding 服务
        </label>
      </section>
      <nav class="dependency-tabs" aria-label="知识库视图">
        <button type="button" :aria-current="tab === 'documents' ? 'page' : undefined" @click="tab = 'documents'">文档与索引</button>
        <button type="button" :aria-current="tab === 'search' ? 'page' : undefined" @click="tab = 'search'">知识检索</button>
      </nav>
      <template v-if="tab === 'documents'">
        <section class="panel git-workspace knowledge-panel" aria-label="提交索引">
          <h2>索引 Git 快照</h2>
          <CommitSelector id="knowledge-commit" v-model="commit" :project="String(data.base.project_id)"
            title="索引提交" initial="HEAD" :items="commits" />
          <p v-if="auxiliaryErrors.commits" class="git-error">{{ auxiliaryErrors.commits }}</p>
          <details class="dependency-graph-list">
            <summary>索引范围</summary>
            <label class="knowledge-field">指定文件路径（每行一项）
              <textarea v-model="paths" rows="3" maxlength="4000"></textarea>
            </label>
            <label><input v-model="includeAnalysis" type="checkbox">包含已保存的 AST 和依赖分析</label>
          </details>
          <div class="dependency-tools">
            <ElButton type="primary" :disabled="!commit || actionLocked || (external && !consent)" @click="index(false)">开始索引</ElButton>
            <ElButton :disabled="!commit || actionLocked || (external && !consent)" @click="index(true)">重建索引</ElButton>
          </div>
        </section>
        <IndexingProgress v-if="data.job" :job="data.job" :busy="store.busy" @cancel="store.cancelCurrent" @retry="store.retry(consent)" />
        <p v-if="store.errors.job" role="alert" class="git-error">{{ store.errors.job }} <button type="button" class="dependency-link" @click="store.monitor(data.job.id)">重新读取</button></p>
        <section class="panel git-workspace knowledge-panel" aria-label="索引任务历史">
          <h2>索引任务历史</h2>
          <p v-if="store.loading.jobs" role="status">正在查询任务…</p>
          <p v-else-if="store.errors.jobs" role="alert" class="git-error">{{ store.errors.jobs }}</p>
          <p v-else-if="!data.jobs?.items.length" class="git-muted">暂无索引任务。</p>
          <ul v-else class="git-commits"><li v-for="job in data.jobs.items" :key="job.id">
            <button type="button" class="dependency-link" @click="store.monitor(job.id)">任务 #{{ job.id }}</button>
            <span>{{ jobLabels[job.status] }} · <code>{{ job.commit_sha.slice(0, 12) }}</code></span><time>{{ localDate(job.created_at) }}</time>
          </li></ul>
          <div v-if="data.jobs?.total > data.jobs?.page_size" class="git-pagination">
            <ElButton size="small" :disabled="data.jobs.page === 1" @click="store.history(data.jobs.page - 1)">上一页</ElButton>
            <ElButton size="small" :disabled="data.jobs.page * data.jobs.page_size >= data.jobs.total" @click="store.history(data.jobs.page + 1)">下一页</ElButton>
          </div>
        </section>
        <section class="panel git-workspace knowledge-panel" aria-label="索引文档">
          <h2>索引文档</h2>
          <form class="dependency-tools" @submit.prevent="listDocuments()">
            <label class="dependency-field">文档提交<select v-model="filters.commit_sha" aria-label="文档提交">
              <option value="">默认提交</option><option v-for="sha in data.stats?.commits" :key="sha" :value="sha">{{ sha.slice(0, 12) }}</option>
            </select></label>
            <label class="dependency-field">文档类型<select v-model="filters.document_type" aria-label="文档类型">
              <option value="">全部</option><option v-for="(label, key) in documentLabels" :value="key" :key="key">{{ label }}</option>
            </select></label>
            <label class="dependency-field">路径关键词<input v-model.trim="filters.keyword" maxlength="200"></label>
            <ElButton native-type="submit">筛选文档</ElButton>
          </form>
          <p v-if="store.loading.docs" role="status">正在读取文档…</p>
          <p v-else-if="store.errors.docs" role="alert" class="git-error">{{ store.errors.docs }}</p>
          <p v-else-if="!data.docs?.items.length" class="git-muted">当前提交没有索引文档。</p>
          <ul v-else class="git-commits">
            <li v-for="row in data.docs.items" :key="row.id">
              <button class="dependency-link" type="button" @click="store.document(row.id)">{{ row.file_path }}</button>
              <span>{{ documentLabels[row.document_type] }} · {{ row.chunk_count }} 分块</span>
              <ElButton size="small" :disabled="actionLocked" @click="removeDocument(row)">删除索引</ElButton>
            </li>
          </ul>
          <div v-if="data.docs?.total > data.docs?.page_size" class="git-pagination">
            <ElButton size="small" :disabled="data.docs.page === 1" @click="listDocuments(data.docs.page - 1)">上一页</ElButton>
            <ElButton size="small" :disabled="data.docs.page * data.docs.page_size >= data.docs.total" @click="listDocuments(data.docs.page + 1)">下一页</ElButton>
          </div>
          <p v-if="store.errors.document" role="alert" class="git-error">{{ store.errors.document }}</p>
          <div v-if="data.document" class="knowledge-evidence" aria-label="文档详情" role="region">
            <h3>{{ data.document.file_path }}</h3><p><code>{{ data.document.commit_sha }}</code></p>
            <p>{{ data.document.language }} · {{ data.document.file_size }} 字节 · {{ data.document.chunk_count }} 分块</p>
            <pre>{{ JSON.stringify(data.document.metadata_json, null, 2) }}</pre>
          </div>
        </section>
      </template>
      <KnowledgeSearch v-else :consent="consent" />
    </template>
  </template>
</template>
