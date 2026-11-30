<script setup>
import { ElButton } from 'element-plus'
import { ref, watch } from 'vue'
import { getCommitDetail } from '../../api/commits.js'
import { latestRequests } from '../../utils/latest.js'
import { shortSha } from '../../utils/git.js'
import { localDate } from '../../utils/project.js'

const props = defineProps({
  id: { type: String, required: true }, project: { type: String, required: true },
  title: { type: String, required: true }, initial: { type: String, default: '' },
  modelValue: { type: Object, default: null }, items: { type: Array, default: () => [] },
})
const emit = defineEmits(['update:modelValue'])
const input = ref('')
const requests = latestRequests()
function change(value) {
  requests.cancel('commit')
  input.value = value
  emit('update:modelValue', null)
}
function resolve() {
  if (!props.project || !input.value.trim()) return
  emit('update:modelValue', null)
  return requests.run('commit', (options) =>
    getCommitDetail(props.project, input.value.trim(), options), (value) => {
    input.value = value.sha
    emit('update:modelValue', value)
  })
}
watch(() => [props.project, props.initial], () => {
  change(props.initial)
  resolve()
}, { immediate: true })
watch(() => props.modelValue, (commit) => {
  if (commit && input.value !== commit.sha) {
    requests.cancel('commit')
    input.value = commit.sha
  }
})
</script>

<template>
  <section class="git-version" :aria-label="title">
    <label :for="id">{{ title }}</label>
    <div class="git-inline">
      <input :id="id" :value="input" :list="`${id}-commits`" :disabled="!project"
        placeholder="输入或选择完整 SHA" maxlength="64"
        @input="change($event.target.value)" @keydown.enter.prevent="resolve">
      <datalist :id="`${id}-commits`">
        <option v-for="item in items" :key="item.sha" :value="item.sha">{{ item.summary }}</option>
      </datalist>
      <ElButton :disabled="!project || !input.trim()" :loading="requests.loading.commit"
        @click="resolve">读取提交</ElButton>
    </div>
    <p v-if="requests.errors.commit" class="git-error" role="alert">{{ requests.errors.commit }}</p>
    <div v-if="modelValue" class="git-version-result">
      <code>{{ shortSha(modelValue.sha) }}</code>
      <strong>{{ modelValue.summary || '无提交摘要' }}</strong>
      <time :datetime="modelValue.committed_at">{{ localDate(modelValue.committed_at) }}</time>
    </div>
  </section>
</template>
