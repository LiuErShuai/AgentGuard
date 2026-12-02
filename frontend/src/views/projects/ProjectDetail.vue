<script setup>
import { CopyDocument, EditPen, Refresh } from '@element-plus/icons-vue'
import { ElAlert, ElButton, ElEmpty, ElSkeleton } from 'element-plus'
import { ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import PageHeader from '../../components/common/PageHeader.vue'
import ProjectForm from '../../components/projects/ProjectForm.vue'
import ProjectStatusTag from '../../components/projects/ProjectStatusTag.vue'
import { useProjectsStore } from '../../stores/projects.js'
import { useReportContext } from '../../stores/reportContext.js'
import { normalizeError } from '../../utils/error.js'
import { branchLabel, localDate } from '../../utils/project.js'

const route = useRoute()
const store = useProjectsStore()
const context = useReportContext()
const formOpen = ref(false)
const feedback = ref('')
const actionError = ref('')

watch(() => route.params.id, (id) => {
  formOpen.value = false
  feedback.value = ''
  actionError.value = ''
  if (id !== undefined) store.loadDetail(id)
}, { immediate: true })
watch(() => store.currentProject, (project) => {
  if (String(project?.id) === route.params.id) context.select(project.id, project.name)
}, { immediate:true })

async function refresh() {
  actionError.value = ''
  feedback.value = ''
  try {
    await store.refresh(store.currentProject.id)
    feedback.value = '仓库状态已刷新。'
  } catch (problem) {
    actionError.value = normalizeError(problem).message
  }
}

async function copy(value, label) {
  feedback.value = ''
  actionError.value = ''
  try {
    await navigator.clipboard.writeText(value)
    feedback.value = `${label}已复制。`
  } catch {
    actionError.value = '无法访问剪贴板，请选择文本后手动复制。'
  }
}
</script>

<template>
  <RouterLink class="project-back project-link" to="/projects">返回项目列表</RouterLink>
  <PageHeader :title="store.currentProject?.name || '项目详情'"
    :description="store.currentProject?.description || undefined">
    <template v-if="store.currentProject" #actions>
      <RouterLink :to="'/projects/' + store.currentProject.id + '/dashboard'">项目分析概览</RouterLink>
      <ElButton :icon="EditPen" :disabled="store.mutating" @click="formOpen = true">编辑项目</ElButton>
      <ElButton type="primary" :icon="Refresh" :loading="store.mutating" @click="refresh">刷新仓库状态</ElButton>
    </template>
  </PageHeader>
  <section v-if="store.detailLoading" class="panel" aria-label="正在加载项目详情">
    <ElSkeleton :rows="4" animated />
  </section>
  <section v-else-if="store.detailError" class="panel">
    <ElEmpty v-if="store.detailError.status === 404" description="项目不存在或已移除。" />
    <ElAlert v-else :title="store.detailError.message" type="error" :closable="false" show-icon>
      <ElButton text type="primary" @click="store.loadDetail(route.params.id)">重新加载</ElButton>
    </ElAlert>
  </section>
  <template v-else-if="store.currentProject">
    <section class="panel project-details" aria-label="仓库信息">
      <div class="section-heading">
        <div><h2>仓库信息</h2><p>最近一次检测保存的工作区信息。</p></div>
        <ProjectStatusTag :status="store.currentProject.status" />
      </div>
      <ElAlert v-if="actionError" :title="actionError" type="error" :closable="false" show-icon />
      <p v-if="feedback" class="project-feedback" role="status">{{ feedback }}</p>
      <dl class="project-detail-grid">
        <div class="detail-wide">
          <dt>本地仓库路径</dt>
          <dd class="detail-token">
            <code>{{ store.currentProject.repository_path }}</code>
            <ElButton :icon="CopyDocument" text @click="copy(store.currentProject.repository_path, '仓库路径')">复制路径</ElButton>
          </dd>
        </div>
        <div class="detail-wide">
          <dt>HEAD Commit</dt>
          <dd class="detail-token">
            <code>{{ store.currentProject.head_commit || '无提交信息' }}</code>
            <ElButton :icon="CopyDocument" text :disabled="!store.currentProject.head_commit"
              @click="copy(store.currentProject.head_commit, 'Commit SHA')">复制 SHA</ElButton>
          </dd>
        </div>
        <div><dt>当前分支</dt><dd class="mono">{{ branchLabel(store.currentProject) }}</dd></div>
        <div><dt>主要语言</dt><dd>{{ store.currentProject.language }}</dd></div>
        <div><dt>最近检测</dt><dd>{{ localDate(store.currentProject.last_checked_at) }}</dd></div>
        <div><dt>创建时间</dt><dd>{{ localDate(store.currentProject.created_at) }}</dd></div>
        <div><dt>更新时间</dt><dd>{{ localDate(store.currentProject.updated_at) }}</dd></div>
      </dl>
    </section>
    <section class="panel project-details" aria-label="Git 版本管理">
      <div class="section-heading"><h2>Git 版本管理</h2></div>
      <div class="git-inline">
        <RouterLink v-if="['active', 'empty'].includes(store.currentProject.status)"
          class="project-link" :to="`/projects/${store.currentProject.id}/commits`">Git 提交历史</RouterLink>
        <RouterLink v-if="store.currentProject.status === 'active'" class="project-link"
          :to="{ path: '/changes', query: { project: store.currentProject.id } }">代码变更分析</RouterLink>
        <RouterLink class="project-link"
          :to="{ path: '/changes/history', query: { project: store.currentProject.id } }">Git 比较历史</RouterLink>
      </div>
      <p v-if="store.currentProject.status === 'empty'" class="git-muted">仓库暂无提交，产生提交后可比较。</p>
      <p v-else-if="store.currentProject.status !== 'active'" class="git-error">仓库不可用，可查看已保存的比较。</p>
    </section>
    <section class="panel project-details" aria-label="项目业务入口">
      <div class="section-heading"><h2>项目业务入口</h2></div>
      <ul class="project-future">
        <li><RouterLink :to="context.destination('/knowledge')">项目知识库</RouterLink></li>
        <li><RouterLink :to="context.destination('/tasks')">分析任务</RouterLink></li>
        <li><RouterLink :to="context.destination('/reports')">历史分析报告</RouterLink></li>
      </ul>
    </section>
    <ProjectForm v-model="formOpen" :project="store.currentProject" />
  </template>
</template>
