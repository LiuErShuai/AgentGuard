<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import PageHeader from '../../components/common/PageHeader.vue'
import StatusTag from '../../components/common/StatusTag.vue'
import { request } from '../../api/request.js'

const service = ref(null)
const runtime = ref(null)
const pending = ref(false)
const error = ref('')
let controller
const groups = computed(() => [
  { title:'运行服务', rows:[
    ['FastAPI',service.value?.checks.fastapi], ['SQLite',service.value?.checks.sqlite],
    ['ChromaDB',service.value?.checks.chroma], ['任务队列',service.value?.checks.tasks],
    ['报告存储',service.value?.checks.report_storage],
  ] },
  { title:'分析能力', rows:[
    ['模型配置',service.value?.checks.model_configuration], ['Agent 工作流',runtime.value?.agent],
    ['测试执行',runtime.value?.sandbox],
  ] },
])
const labels = { ready:'就绪', unavailable:'不可用', unconfigured:'未配置', static_only:'仅静态验证' }
const tones = { ready:'success', unavailable:'danger', unconfigured:'warning', static_only:'info' }

async function refresh() {
  controller?.abort()
  const active = new AbortController()
  controller = active
  pending.value = true
  error.value = ''
  try {
    const [dependencies, info] = await Promise.all([
      request.get('/health/dependencies',{ signal:active.signal }),
      request.get('/health/runtime',{ signal:active.signal }),
    ])
    if (!active.signal.aborted) {
      service.value = dependencies
      runtime.value = info
    }
  } catch (problem) {
    if (!active.signal.aborted) error.value = problem.message
  } finally {
    if (!active.signal.aborted) pending.value = false
  }
}
onMounted(refresh)
onBeforeUnmount(() => controller?.abort())
</script>

<template>
  <PageHeader title="系统状态" description="检查本地服务、存储和分析功能。">
    <template #actions><el-button :loading="pending" @click="refresh">刷新状态</el-button></template>
  </PageHeader>
  <el-alert v-if="error" :title="error" type="error" show-icon :closable="false" />
  <p v-if="pending" role="status">正在检查本地服务…</p>
  <section v-if="runtime" class="status-banner" aria-label="运行环境">
    <div><strong>{{ runtime.application }} {{ runtime.version }}</strong><code>Python {{ runtime.python }}</code></div>
    <StatusTag :status="service.status" :label="service.status==='ready' ? '依赖就绪' : '部分功能不可用'"
      :tone="service.status==='ready' ? 'success' : 'warning'" />
  </section>
  <div v-if="runtime" class="status-grid">
    <section v-for="group in groups" :key="group.title" class="panel status-panel">
      <h2>{{ group.title }}</h2>
      <dl>
        <div v-for="[label, state] in group.rows" :key="label">
          <dt>{{ label }}</dt><dd><StatusTag :status="state" :label="labels[state]" :tone="tones[state]" /></dd>
        </div>
      </dl>
    </section>
  </div>
</template>

<style scoped>
.status-banner { margin: 1rem 0; padding: 1.2rem 1.4rem; background: #203948; color: #f2f7f7; border-left: 4px solid #67b6a7; display: flex; justify-content: space-between; align-items: center; gap: .8rem; flex-wrap: wrap; }
.status-banner div { display: grid; gap: .45rem; }
.status-banner code { color: #c2e3e0; }
.status-grid { display: grid; grid-template-columns: repeat(auto-fit,minmax(min(100%,19rem),1fr)); gap: 1rem; }
.status-panel { padding: 1.1rem 1.3rem; }
.status-panel h2 { margin: 0; font-size: 1.1rem; }
.status-panel dl { margin: .8rem 0 0; }
.status-panel dl div { display: flex; align-items: center; justify-content: space-between; gap: .8rem; border-top: 1px solid #dbe4e5; padding: .65rem 0; }
.status-panel dd { margin: 0; }
.status-grid :deep(.status-tag[data-state="ready"]), .status-banner :deep(.status-tag[data-state="ready"]) {
  color: #165d48; background: #e9f5ef; border-color: #c7e5d6;
}
.status-grid :deep(.status-tag[data-state="unconfigured"]), .status-banner :deep(.status-tag[data-state="degraded"]) {
  color: #714c13; background: #fff2db; border-color: #e7c991;
}
.status-grid :deep(.status-tag[data-state="static_only"]) { color: #385367; background: #edf3f7; border-color: #d1dfe8; }
</style>
