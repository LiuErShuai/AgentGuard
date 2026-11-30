<script setup>
import { ElAlert, ElButton, ElDialog, ElForm, ElFormItem, ElInput, ElOption, ElSelect } from 'element-plus'
import { computed, reactive, ref, watch } from 'vue'
import { validateRepository } from '../../api/projects.js'
import { useProjectsStore } from '../../stores/projects.js'
import { normalizeError } from '../../utils/error.js'
import { branchLabel } from '../../utils/project.js'
import ProjectStatusTag from './ProjectStatusTag.vue'

const props = defineProps({ modelValue: Boolean, project: { type: Object, default: null } })
const emit = defineEmits(['update:modelValue'])
const store = useProjectsStore()
const opened = computed({
  get: () => props.modelValue,
  set: (value) => emit('update:modelValue', value),
})
const languageOptions = ['Python', 'JavaScript', 'TypeScript', 'Java', 'Go', 'C/C++', 'Other']
const form = reactive({ name: '', repository_path: '', language: 'Python', description: '' })
const verification = ref(null)
const validating = ref(false)
const error = ref('')
const pathError = ref('')
let verificationRequest

function clearVerification() {
  verificationRequest?.abort()
  verificationRequest = undefined
  verification.value = null
  validating.value = false
  pathError.value = ''
}

watch(() => props.modelValue, (value) => {
  clearVerification()
  error.value = ''
  if (value) Object.assign(form, {
    name: props.project?.name || '',
    repository_path: props.project?.repository_path || '',
    language: props.project?.language || 'Python',
    description: props.project?.description || '',
  })
}, { immediate: true })
watch(() => form.repository_path, clearVerification, { flush: 'sync' })

function absolutePath() {
  const path = form.repository_path.trim()
  if (!/^[a-z]:[\\/]/i.test(path)) {
    pathError.value = '请输入 Windows 本地绝对路径，例如 D:\\Projects\\example。'
    return null
  }
  pathError.value = ''
  return path
}

async function verify() {
  const path = absolutePath()
  if (!path || validating.value) return
  const controller = new AbortController()
  verificationRequest = controller
  verification.value = null
  validating.value = true
  try {
    const result = await validateRepository(path, { signal: controller.signal })
    if (verificationRequest === controller) verification.value = result
  } catch (problem) {
    if (verificationRequest === controller) pathError.value = normalizeError(problem).message
  } finally {
    if (verificationRequest === controller) validating.value = false
  }
}

async function save() {
  if (store.mutating) return
  error.value = ''
  const name = form.name.trim()
  const language = form.language.trim()
  const repositoryPath = props.project ? null : absolutePath()
  if (!name || !language) {
    error.value = '请填写项目名称和主要语言。'
    return
  }
  if (!props.project && !repositoryPath) return
  const payload = { name, language, description: form.description.trim() || null }
  try {
    if (props.project) await store.update(props.project.id, payload)
    else await store.create({ ...payload, repository_path: repositoryPath })
    opened.value = false
  } catch (problem) {
    error.value = normalizeError(problem).message
  }
}
</script>

<template>
  <ElDialog v-model="opened" :title="project ? '编辑项目' : '新增项目'"
    width="min(40rem, calc(100vw - 2rem))" destroy-on-close
    :close-on-click-modal="false" :close-on-press-escape="!store.mutating" :show-close="!store.mutating">
    <ElForm label-position="top" @submit.prevent="save">
      <ElAlert v-if="error" :title="error" type="error" :closable="false" show-icon />
      <ElFormItem label="项目名称" required>
        <ElInput v-model="form.name" maxlength="100" placeholder="例如 AgentGuard" />
      </ElFormItem>
      <ElFormItem label="本地 Git 仓库路径" required :error="pathError">
        <div class="repo-input">
          <ElInput v-model="form.repository_path" :readonly="Boolean(project)" placeholder="D:\Projects\example" />
          <ElButton v-if="!project" :loading="validating" :disabled="store.mutating" @click="verify">验证仓库</ElButton>
        </div>
        <p v-if="!project" class="form-hint">粘贴本地绝对路径。仓库子目录也会解析为工作区根目录。</p>
      </ElFormItem>
      <section v-if="verification?.valid" class="repo-verification" aria-label="仓库验证结果">
        <div class="repo-verification-heading"><strong>仓库验证通过</strong>
          <ProjectStatusTag :status="verification.status" /></div>
        <dl>
          <div><dt>实际根目录</dt><dd class="mono">{{ verification.repository_path }}</dd></div>
          <div><dt>当前分支</dt><dd class="mono">{{ branchLabel(verification) }}</dd></div>
          <div><dt>HEAD Commit</dt><dd class="mono">{{ verification.head_commit || '无提交' }}</dd></div>
          <div><dt>提交状态</dt><dd>{{ verification.has_commits ? '已有提交' : '尚无提交' }}</dd></div>
        </dl>
      </section>
      <ElAlert v-else-if="verification" :title="verification.message || '仓库验证失败。'"
        type="warning" :closable="false" show-icon />
      <ElFormItem label="项目主要语言" required>
        <ElSelect v-model="form.language" aria-label="项目主要语言">
          <ElOption v-for="option in languageOptions" :key="option" :label="option" :value="option" />
          <ElOption v-if="form.language && !languageOptions.includes(form.language)"
            :label="form.language" :value="form.language" />
        </ElSelect>
        <p class="form-hint">语言仅用于登记。V1.0 优先支持 Python 静态分析。</p>
      </ElFormItem>
      <ElFormItem label="项目描述">
        <ElInput v-model="form.description" type="textarea" :rows="3" maxlength="2000" />
      </ElFormItem>
    </ElForm>
    <template #footer>
      <ElButton :disabled="store.mutating" @click="opened = false">取消</ElButton>
      <ElButton type="primary" :loading="store.mutating" @click="save">保存项目</ElButton>
    </template>
  </ElDialog>
</template>
