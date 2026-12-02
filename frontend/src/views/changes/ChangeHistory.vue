<script setup>
import { ElAlert, ElButton, ElDialog } from 'element-plus'
import StatusTag from '../../components/common/StatusTag.vue'
import { ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { deleteComparison } from '../../api/changes.js'
import PageHeader from '../../components/common/PageHeader.vue'
import ProjectPicker from '../../components/git/ProjectPicker.vue'
import { useChangesStore } from '../../stores/changes.js'
import { normalizeError } from '../../utils/error.js'
import { comparisonStates, shortSha } from '../../utils/git.js'
import { localDate } from '../../utils/project.js'

const route = useRoute()
const router = useRouter()
const store = useChangesStore()
const project = ref('')
const removing = ref(null)
const dialog = ref(false)
const busy = ref(false)
const deleteError = ref('')
const size = 20
const load = (page = 1) => store.history({ page, page_size: size, project_id: project.value || undefined })
watch(() => route.query.project, (id) => {
  project.value = typeof id === 'string' && /^\d+$/.test(id) ? id : ''
  if (route.name === 'change-history') load()
}, { immediate: true })
function filter(id) { router.replace({ query: id ? { project: id } : {} }) }
function ask(row) { removing.value = row; deleteError.value = ''; dialog.value = true }
async function remove() {
  if (!removing.value || busy.value) return
  busy.value = true
  deleteError.value = ''
  try {
    await deleteComparison(removing.value.comparison_id)
    dialog.value = false
    const previous = store.comparisonHistory
    await load(previous?.items.length === 1 ? Math.max(1, previous.page - 1) : previous?.page || 1)
  } catch (error) { deleteError.value = normalizeError(error).message }
  finally { busy.value = false }
}
</script>

<template>
  <PageHeader title="Git 比较历史" description="查看保存时固定的版本、统计和文件差异。">
    <template #actions><RouterLink class="project-link" :to="{ path: '/changes', query: project ? { project } : {} }">新建比较</RouterLink></template>
  </PageHeader>
  <section class="panel git-workspace" aria-label="比较历史">
    <div class="git-inline git-toolbar">
      <ProjectPicker :model-value="project" @update:model-value="filter" />
      <ElButton @click="load()">刷新历史</ElButton>
    </div>
    <p v-if="store.loading.history" role="status">正在读取比较历史…</p>
    <ElAlert v-else-if="store.errors.history" :title="store.errors.history" type="error" :closable="false" />
    <p v-else-if="store.comparisonHistory && !store.comparisonHistory.items.length">暂无比较记录。</p>
    <div v-else-if="store.comparisonHistory" class="git-history-table">
      <table>
        <thead><tr><th>项目</th><th>基准 → 目标</th><th>模式</th><th>文件 / 行</th><th>状态</th><th>时间</th><th>操作</th></tr></thead>
        <tbody>
          <tr v-for="row in store.comparisonHistory.items" :key="row.comparison_id">
            <td><strong>{{ row.project_name }}</strong></td>
            <td class="mono">{{ shortSha(row.base_commit_sha) }} → {{ shortSha(row.target_commit_sha) }}</td>
            <td>{{ row.compare_mode === 'parent' ? '父提交' : '自定义' }}</td>
            <td>{{ row.statistics ? `${row.statistics.total_files} / +${row.statistics.total_additions} −${row.statistics.total_deletions}` : '—' }}</td>
            <td><StatusTag :status="row.status" :label="comparisonStates[row.status]" /></td>
            <td>{{ localDate(row.created_at) }}</td>
            <td><RouterLink class="project-link" :to="`/changes/${row.comparison_id}`">查看</RouterLink>
              <ElButton text type="danger" @click="ask(row)">删除</ElButton></td>
          </tr>
        </tbody>
      </table>
    </div>
    <div v-if="store.comparisonHistory?.total > size" class="git-pagination">
      <ElButton :disabled="store.comparisonHistory.page === 1" @click="load(store.comparisonHistory.page - 1)">上一页</ElButton>
      <span>第 {{ store.comparisonHistory.page }} 页 · {{ store.comparisonHistory.total }} 条</span>
      <ElButton :disabled="store.comparisonHistory.page * size >= store.comparisonHistory.total" @click="load(store.comparisonHistory.page + 1)">下一页</ElButton>
    </div>
  </section>
  <ElDialog v-model="dialog" title="删除比较记录" width="min(30rem, calc(100vw - 2rem))"
    :close-on-click-modal="false" :show-close="!busy" :close-on-press-escape="!busy">
    <p>删除此比较及保存的差异。原始 Git 仓库和提交会保留。</p>
    <ElAlert v-if="deleteError" :title="deleteError" type="error" :closable="false" />
    <template #footer>
      <ElButton :disabled="busy" @click="dialog = false">取消</ElButton>
      <ElButton type="danger" :loading="busy" @click="remove">确认删除</ElButton>
    </template>
  </ElDialog>
</template>
