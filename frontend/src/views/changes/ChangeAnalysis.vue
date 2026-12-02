<script setup>
import { ElButton } from 'element-plus'
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import PageHeader from '../../components/common/PageHeader.vue'
import CommitSelector from '../../components/git/CommitSelector.vue'
import ProjectPicker from '../../components/git/ProjectPicker.vue'
import { useChangesStore } from '../../stores/changes.js'
import { useCommitsStore } from '../../stores/commits.js'
import { numericContext, useReportContext } from '../../stores/reportContext.js'
import { normalizeError } from '../../utils/error.js'
import { shortSha } from '../../utils/git.js'

const route = useRoute()
const router = useRouter()
const changes = useChangesStore()
const commits = useCommitsStore()
const context = useReportContext()
const project = ref('')
const initialBase = ref('')
const initialTarget = ref('')
const parent = ref(0)
const submitError = ref('')
const eligible = computed(() => String(commits.selectedProject?.id) === project.value &&
  commits.selectedProject?.status === 'active')
const target = computed(() => commits.selectedTargetCommit)
const base = computed(() => commits.selectedBaseCommit)
const ready = computed(() => eligible.value && target.value &&
  (changes.compareMode === 'parent' ? parent.value < Math.max(1, target.value.parent_shas.length) : base.value))
const recent = computed(() => commits.commits?.items || [])

watch(() => [route.query.project, route.query.mode, route.query.base, route.query.target],
  ([id, mode, baseSha, targetSha]) => {
    project.value = numericContext(id)
    changes.compareMode = mode === 'custom' ? 'custom' : 'parent'
    initialBase.value = typeof baseSha === 'string' ? baseSha : ''
    initialTarget.value = typeof targetSha === 'string' ? targetSha : ''
  }, { immediate: true })
watch(project, async (id) => {
  submitError.value = ''
  await commits.open(id || null)
  if (project.value === id && String(commits.selectedProject?.id) === id) {
    context.select(id, commits.selectedProject.name)
  }
  if (eligible.value && project.value === id) await commits.loadCommits(id, { page_size: 20 })
}, { immediate: true })
watch(target, () => { parent.value = 0 })
function chooseProject(id) {
  context.select(id)
  router.replace({ path: '/changes', query: id ? { project: id } : {} })
}
function swap() {
  const previous = commits.selectedBaseCommit
  commits.selectedBaseCommit = commits.selectedTargetCommit
  commits.selectedTargetCommit = previous
}
async function submit() {
  if (!ready.value || changes.comparing) return
  submitError.value = ''
  const id = project.value
  const payload = { compare_mode: changes.compareMode, target_commit: target.value.sha }
  if (changes.compareMode === 'custom') payload.base_commit = base.value.sha
  else payload.parent_index = parent.value
  try {
    const result = await changes.create(id, payload)
    if (result && route.path === '/changes' && project.value === id) router.push(`/changes/${result.comparison_id}`)
  } catch (error) {
    if (project.value === id) submitError.value = normalizeError(error).message
  }
}
</script>

<template>
  <PageHeader title="代码变更分析" description="固定两次提交，检查实际文件与行级差异。">
    <template #actions><RouterLink class="project-link" :to="{ path: '/changes/history', query: project ? { project } : {} }">比较历史</RouterLink></template>
  </PageHeader>
  <section class="panel git-workspace">
    <div class="git-inline git-toolbar">
      <ProjectPicker :model-value="project" @update:model-value="chooseProject" />
      <RouterLink v-if="project" class="project-link" :to="`/projects/${project}/commits`">浏览提交历史</RouterLink>
    </div>
    <p v-if="project && commits.errors.project" class="git-error" role="alert">{{ commits.errors.project }}</p>
    <p v-if="project && commits.selectedProject && !eligible">
      {{ commits.selectedProject.status === 'empty' ? '仓库暂无提交，可先浏览提交历史。' : '仓库不可用。可以查看已保存的比较。' }}
    </p>
    <fieldset class="git-mode" :disabled="changes.comparing">
      <legend>比较方式</legend>
      <label><input v-model="changes.compareMode" type="radio" value="parent">分析单次提交</label>
      <label><input v-model="changes.compareMode" type="radio" value="custom">自定义版本比较</label>
    </fieldset>
    <div class="git-versions">
      <CommitSelector v-if="changes.compareMode === 'custom'" id="base-commit" v-model="commits.selectedBaseCommit"
        title="基准版本" :project="eligible ? project : ''" :initial="initialBase" :items="recent" />
      <CommitSelector id="target-commit" v-model="commits.selectedTargetCommit"
        title="目标版本" :project="eligible ? project : ''" :initial="initialTarget" :items="recent" />
    </div>
    <div v-if="changes.compareMode === 'parent' && target" class="git-inline git-toolbar">
      <p v-if="target.is_root">初始提交，基准为空文件树。</p>
      <label v-else>父提交
        <select v-model.number="parent" aria-label="父提交">
          <option v-for="(sha, index) in target.parent_shas" :key="sha" :value="index">
            {{ shortSha(sha) }}{{ index === 0 ? '（第一父提交，默认）' : `（第 ${index + 1} 父提交）` }}
          </option>
        </select>
      </label>
    </div>
    <div class="git-inline git-toolbar">
      <ElButton v-if="changes.compareMode === 'custom'" :disabled="!target || !base || changes.comparing" @click="swap">交换版本</ElButton>
      <ElButton type="primary" :disabled="!ready" :loading="changes.comparing" @click="submit">开始比较</ElButton>
    </div>
    <p v-if="submitError" class="git-error" role="alert">{{ submitError }}</p>
    <p v-if="changes.comparing" role="status">正在读取 Git 差异并保存比较结果…</p>
  </section>
</template>
