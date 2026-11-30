<script setup>
import { ElButton, ElOption, ElSelect } from 'element-plus'
import { onMounted, ref } from 'vue'
import { getProjects } from '../../api/projects.js'
import { latestRequests } from '../../utils/latest.js'

defineProps({ modelValue: { type: String, default: '' } })
defineEmits(['update:modelValue'])
const result = ref(null)
const requests = latestRequests()
const keyword = ref('')
const page = ref(1)
function load() {
  return requests.run('projects', (options) =>
    getProjects({ page: page.value, page_size: 100, keyword: keyword.value || undefined }, options),
  (data) => { result.value = data })
}
function search(term) {
  keyword.value = term
  page.value = 1
  load()
}
onMounted(load)
</script>

<template>
  <div class="git-project-picker">
    <ElSelect :model-value="modelValue" aria-label="选择项目" placeholder="选择已注册项目"
      filterable remote clearable :remote-method="search" :loading="requests.loading.projects"
      @update:model-value="$emit('update:modelValue', $event || '')">
      <ElOption v-for="project in result?.items || []" :key="project.id"
        :label="project.name" :value="String(project.id)" />
    </ElSelect>
    <div v-if="result?.total > 100" class="git-pagination">
      <ElButton :disabled="page === 1" @click="page--; load()">上一页项目</ElButton>
      <ElButton :disabled="page * 100 >= result.total" @click="page++; load()">下一页项目</ElButton>
    </div>
    <p v-if="requests.errors.projects" class="git-error" role="alert">{{ requests.errors.projects }}</p>
  </div>
</template>
