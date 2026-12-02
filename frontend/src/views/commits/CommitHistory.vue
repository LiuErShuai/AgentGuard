<script setup>
import { ElAlert, ElButton, ElTag } from 'element-plus'
import { useReportContext } from '../../stores/reportContext.js'
import { reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import PageHeader from '../../components/common/PageHeader.vue'
import CommitDetail from '../../components/git/CommitDetail.vue'
import ProjectStatusTag from '../../components/projects/ProjectStatusTag.vue'
import { useCommitsStore } from '../../stores/commits.js'
import { copyGitText } from '../../utils/git.js'
import { localDate } from '../../utils/project.js'

const route = useRoute()
const context = useReportContext()
const router = useRouter()
const store = useCommitsStore()
const filters = reactive({ keyword: '', sha: '', author: '', since: '', until: '' })
const submitted = ref({})
const snapshot = ref(null)
const feedback = ref('')
const pageSize = 20
const iso = (value) => value ? new Date(value).toISOString() : undefined
const safe = () => ['active', 'empty'].includes(store.selectedProject?.status)

async function load(page = 1) {
  if (!safe()) return
  const id = route.params.id
  await store.loadCommits(id, {
    ...submitted.value, ref: snapshot.value || store.selectedBranch, page, page_size: pageSize,
  })
  if (route.params.id === id && store.commits) snapshot.value = store.commits.resolved_ref_sha
}
async function refresh() {
  snapshot.value = null
  if (safe()) await Promise.all([store.loadBranches(route.params.id), load()])
}
function search() {
  feedback.value = ''
  if (filters.since && filters.until && filters.since > filters.until) {
    feedback.value = '开始时间不能晚于结束时间。'
    return
  }
  submitted.value = { keyword: filters.keyword.trim() || undefined, author: filters.author.trim() || undefined,
    sha: filters.sha.trim() || undefined, since: iso(filters.since), until: iso(filters.until) }
  snapshot.value = null
  load()
}
function chooseBranch() { snapshot.value = null; load() }
function view(sha) { store.loadDetail(route.params.id, sha) }
async function copy(sha) {
  try { await copyGitText(sha); feedback.value = 'SHA 已复制。' }
  catch { feedback.value = '无法访问剪贴板，可在提交详情手动复制。' }
}
function compare(sha, key = 'target', mode = 'parent') {
  router.push({ path: '/changes', query: { project: route.params.id, mode, [key]: sha } })
}
watch(() => route.params.id, async (id) => {
  if (!id) return
  snapshot.value = null
  submitted.value = {}
  Object.assign(filters, { keyword: '', sha: '', author: '', since: '', until: '' })
  await store.open(id)
  if (route.params.id === id && String(store.selectedProject?.id) === String(id)) {
    context.select(id, store.selectedProject.name)
    await refresh()
  }
}, { immediate: true })
</script>

<template>
  <RouterLink class="project-back project-link" :to="`/projects/${route.params.id}`">返回项目详情</RouterLink>
  <PageHeader :title="store.selectedProject ? `${store.selectedProject.name} · 提交历史` : 'Git 提交历史'">
    <template #actions><ElButton :disabled="!safe()" @click="refresh">刷新提交</ElButton></template>
  </PageHeader>
  <ElAlert v-if="store.errors.project" :title="store.errors.project" type="error" :closable="false" />
  <section v-if="store.selectedProject" class="panel git-workspace">
    <div class="git-inline git-repository">
      <code>{{ store.selectedProject.repository_path }}</code>
      <ProjectStatusTag :status="store.selectedProject.status" />
    </div>
    <p v-if="!safe()" class="git-error">仓库不可用。可从项目详情查看已保存的比较。</p>
    <template v-else>
      <div class="git-inline git-toolbar">
        <label>分支
          <select v-model="store.selectedBranch" aria-label="分支" @change="chooseBranch">
            <option value="HEAD">{{ store.branches?.detached ? '分离 HEAD' : '当前 HEAD' }}</option>
            <option v-for="branch in store.branches?.items || []" :key="branch.full_ref" :value="branch.full_ref">
              {{ branch.name }}{{ branch.is_remote ? '（远程跟踪）' : '' }}{{ branch.is_current ? '（当前）' : '' }}
            </option>
          </select>
        </label>
        <span v-if="store.loading.branches">正在读取分支…</span>
        <span v-if="store.errors.branches" class="git-error">{{ store.errors.branches }}</span>
      </div>
      <p v-for="warning in store.branches?.warnings || []" :key="warning">{{ warning }}</p>
      <form class="git-filters" @submit.prevent="search">
        <label>提交信息<input v-model="filters.keyword" maxlength="200" placeholder="搜索提交信息"></label>
        <label>提交 SHA<input v-model="filters.sha" maxlength="64" placeholder="完整或短 SHA"></label>
        <label>作者<input v-model="filters.author" maxlength="200" placeholder="名称或邮箱"></label>
        <label>起始时间<input v-model="filters.since" type="datetime-local"></label>
        <label>结束时间<input v-model="filters.until" type="datetime-local"></label>
        <ElButton native-type="submit">搜索提交</ElButton>
      </form>
      <p v-if="feedback" role="status">{{ feedback }}</p>
      <p v-if="store.loading.commits" role="status">正在读取提交…</p>
      <p v-else-if="store.errors.commits" class="git-error" role="alert">{{ store.errors.commits }}</p>
      <p v-else-if="store.commits && !store.commits.items.length">
        {{ store.commits.resolved_ref_sha ? '没有匹配的提交。' : '暂无提交。' }}
      </p>
      <p v-for="warning in store.commits?.warnings || []" :key="warning" class="git-error">{{ warning }}</p>
      <ul v-if="store.commits?.items.length" class="git-commits">
        <li v-for="item in store.commits.items" :key="item.sha">
          <div class="git-commit-main">
            <button type="button" class="git-link-button" :title="item.sha" @click="view(item.sha)">{{ item.summary || '无提交摘要' }}</button>
            <div class="git-inline git-muted">
              <code>{{ item.short_sha }}</code><span>{{ item.author_name }}</span><time>{{ localDate(item.committed_at) }}</time>
              <ElTag v-if="item.is_merge" size="small">合并提交</ElTag><ElTag v-if="item.is_root" size="small" type="info">初始提交</ElTag>
            </div>
          </div>
          <div class="git-inline">
            <ElButton text @click="view(item.sha)">详情</ElButton>
            <ElButton text @click="copy(item.sha)">复制 SHA</ElButton>
            <ElButton text @click="compare(item.sha, 'base', 'custom')">设为基准</ElButton>
            <ElButton text @click="compare(item.sha, 'target', 'custom')">设为目标</ElButton>
            <ElButton text type="primary" @click="compare(item.sha)">分析此次提交</ElButton>
          </div>
        </li>
      </ul>
      <div v-if="store.commits && (store.commits.has_more || store.commits.page > 1)" class="git-pagination">
        <ElButton :disabled="store.commits.page === 1" @click="load(store.commits.page - 1)">上一页</ElButton>
        <span>第 {{ store.commits.page }} 页</span>
        <ElButton :disabled="!store.commits.has_more" @click="load(store.commits.page + 1)">下一页</ElButton>
      </div>
    </template>
  </section>
  <section v-if="store.currentCommit || store.loading.detail || store.errors.detail" class="panel git-workspace">
    <h2>提交详情</h2>
    <p v-if="store.loading.detail" role="status">正在读取提交详情…</p>
    <p v-if="store.errors.detail" class="git-error" role="alert">{{ store.errors.detail }}</p>
    <CommitDetail v-if="store.currentCommit" :commit="store.currentCommit" @parent="view"
      @compare="compare($event)" @base="compare($event, 'base', 'custom')" @target="compare($event, 'target', 'custom')" />
  </section>
</template>
