<script setup>
import { Plus, Refresh, Search } from '@element-plus/icons-vue'
import {
  ElAlert, ElButton, ElDialog, ElEmpty, ElInput, ElOption, ElPagination,
  ElSelect, ElSkeleton, ElTable, ElTableColumn,
} from 'element-plus'
import { onMounted, ref } from 'vue'
import PageHeader from '../../components/common/PageHeader.vue'
import ProjectForm from '../../components/projects/ProjectForm.vue'
import ProjectStats from '../../components/projects/ProjectStats.vue'
import ProjectStatusTag from '../../components/projects/ProjectStatusTag.vue'
import { useProjectsStore } from '../../stores/projects.js'
import { normalizeError } from '../../utils/error.js'
import { branchLabel, localDate, projectStatus } from '../../utils/project.js'

const store = useProjectsStore()
const search = ref(store.keyword)
const formOpen = ref(false)
const editing = ref(null)
const removing = ref(null)
const confirmOpen = ref(false)
const actionError = ref('')
const removeError = ref('')

function refreshList() {
  actionError.value = ''
  return Promise.all([store.loadList(), store.loadStatistics()])
}
onMounted(refreshList)

function searchProjects() {
  store.keyword = search.value
  store.page = 1
  store.loadList()
}

function filterStatus(value) {
  store.statusFilter = value || ''
  store.page = 1
  store.loadList()
}

function sortProjects({ prop, order }) {
  store.sortBy = order ? prop : 'created_at'
  store.sortOrder = order === 'ascending' ? 'asc' : 'desc'
  store.page = 1
  store.loadList()
}

function changePage(value) {
  if (store.page === value) return
  store.page = value
  store.loadList()
}

function changePageSize(value) {
  if (store.pageSize === value) return
  store.pageSize = value
  store.page = 1
  store.loadList()
}

function openForm(project = null) {
  editing.value = project
  formOpen.value = true
}

function askRemove(project) {
  removing.value = project
  removeError.value = ''
  confirmOpen.value = true
}

async function confirmRemove() {
  if (!removing.value || store.mutating) return
  removeError.value = ''
  try {
    await store.remove(removing.value.id)
    confirmOpen.value = false
  } catch (problem) {
    removeError.value = normalizeError(problem).message
  }
}

async function refreshProject(id) {
  actionError.value = ''
  try {
    await store.refresh(id)
  } catch (problem) {
    actionError.value = normalizeError(problem).message
  }
}
</script>

<template>
  <PageHeader title="项目管理" description="登记本地 Git 工作区，查看分支与最近一次仓库检测结果。">
    <template #actions>
      <ElButton type="primary" :icon="Plus" @click="openForm()">新增项目</ElButton>
    </template>
  </PageHeader>
  <ProjectStats />
  <section class="panel project-list" aria-label="项目列表" :aria-busy="store.loading">
    <div class="project-toolbar">
      <form class="project-search" role="search" @submit.prevent="searchProjects">
        <ElInput v-model="search" aria-label="搜索项目名称或描述" placeholder="搜索项目名称或描述"
          maxlength="200" :prefix-icon="Search" clearable @clear="searchProjects" />
        <ElButton native-type="submit">搜索</ElButton>
      </form>
      <ElSelect :model-value="store.statusFilter" aria-label="筛选仓库状态" class="project-filter"
        placeholder="全部状态" clearable @change="filterStatus">
        <ElOption label="全部状态" value="" />
        <ElOption v-for="[value, info] in Object.entries(projectStatus)" :key="value" :label="info.label" :value="value" />
      </ElSelect>
      <ElButton :icon="Refresh" :loading="store.loading" @click="refreshList">刷新列表</ElButton>
    </div>
    <ElAlert v-if="actionError" :title="actionError" type="error" :closable="false" show-icon />
    <ElAlert v-if="store.error" title="项目列表获取失败" type="error" :closable="false" show-icon>
      <p>{{ store.error }}</p>
      <ElButton text type="primary" @click="refreshList">重试</ElButton>
    </ElAlert>
    <ElSkeleton v-else-if="store.loading && !store.projects.length" :rows="4" animated
      aria-label="正在加载项目" />
    <ElEmpty v-else-if="!store.projects.length"
      :description="store.keyword || store.statusFilter ? '没有匹配的项目' : '尚未注册项目'">
      <ElButton v-if="!store.keyword && !store.statusFilter" type="primary" @click="openForm()">注册第一个项目</ElButton>
    </ElEmpty>
    <ElTable v-else class="project-table" :data="store.projects" row-key="id" @sort-change="sortProjects"
      :default-sort="{ prop: store.sortBy, order: store.sortOrder === 'asc' ? 'ascending' : 'descending' }">
      <ElTableColumn label="项目" prop="name" min-width="215" sortable="custom">
        <template #default="{ row }">
          <RouterLink class="project-link" :to="{ name: 'project-detail', params: { id: row.id } }">{{ row.name }}</RouterLink>
          <p v-if="row.description" class="table-description" :title="row.description">{{ row.description }}</p>
          <p class="table-path mono" :title="row.repository_path">{{ row.repository_path }}</p>
        </template>
      </ElTableColumn>
      <ElTableColumn label="语言" prop="language" min-width="105" sortable="custom" show-overflow-tooltip />
      <ElTableColumn label="当前分支" prop="current_branch" min-width="135" sortable="custom" show-overflow-tooltip>
        <template #default="{ row }"><span class="mono">{{ branchLabel(row) }}</span></template>
      </ElTableColumn>
      <ElTableColumn label="仓库状态" prop="status" min-width="112" sortable="custom">
        <template #default="{ row }"><ProjectStatusTag :status="row.status" /></template>
      </ElTableColumn>
      <ElTableColumn label="最近检测" prop="last_checked_at" min-width="132" sortable="custom">
        <template #default="{ row }"><time :datetime="row.last_checked_at || undefined">{{ localDate(row.last_checked_at) }}</time></template>
      </ElTableColumn>
      <ElTableColumn label="更新时间" prop="updated_at" min-width="132" sortable="custom">
        <template #default="{ row }"><time :datetime="row.updated_at">{{ localDate(row.updated_at) }}</time></template>
      </ElTableColumn>
      <ElTableColumn label="操作" width="208">
        <template #default="{ row }">
          <div class="project-row-actions">
            <RouterLink class="project-link" :to="{ name: 'project-detail', params: { id: row.id } }">查看详情</RouterLink>
            <ElButton text :disabled="store.mutating" @click="openForm(row)">编辑</ElButton>
            <ElButton text :disabled="store.mutating" @click="refreshProject(row.id)">刷新状态</ElButton>
            <ElButton text type="danger" :disabled="store.mutating" @click="askRemove(row)">删除</ElButton>
          </div>
        </template>
      </ElTableColumn>
    </ElTable>
    <ElPagination v-if="!store.error && store.total > 0"
      class="project-pagination" :current-page="store.page" :page-size="store.pageSize"
      :total="store.total" :page-sizes="[10, 20, 50, 100]" layout="total, sizes, prev, pager, next"
      @update:current-page="changePage" @update:page-size="changePageSize" />
  </section>
  <ProjectForm v-model="formOpen" :project="editing" />
  <ElDialog v-model="confirmOpen" title="删除项目记录" width="min(31rem, calc(100vw - 2rem))"
    :close-on-click-modal="false" :close-on-press-escape="!store.mutating" :show-close="!store.mutating">
    <p>将移除「{{ removing?.name }}」的注册记录。</p>
    <p>此操作仅移除 AgentGuard 中的项目记录，不会删除本地 Git 仓库及源代码。</p>
    <ElAlert v-if="removeError" :title="removeError" type="error" :closable="false" show-icon />
    <template #footer>
      <ElButton :disabled="store.mutating" @click="confirmOpen = false">取消</ElButton>
      <ElButton type="danger" :loading="store.mutating" @click="confirmRemove">确认删除</ElButton>
    </template>
  </ElDialog>
</template>
