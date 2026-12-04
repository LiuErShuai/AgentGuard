<script setup>
import { ElButton, ElProgress } from 'element-plus'
import { jobLabels, jobRunning } from '../../stores/knowledge.js'

defineProps({ job: { type: Object, required: true }, busy: Boolean })
defineEmits(['cancel', 'retry'])
const counts = {
  total_documents: '总文档', processed_documents: '已处理', successful_documents: '成功',
  skipped_documents: '跳过', failed_documents: '失败', total_chunks: '分块',
  embedded_chunks: '新向量', reused_chunks: '复用向量',
}
</script>

<template>
  <section aria-label="索引进度" class="panel git-workspace knowledge-panel">
    <div class="section-heading">
      <div><h2>索引进度</h2><p><code>{{ job.commit_sha }}</code></p></div>
      <span role="status" class="structure-pill" :data-kind="job.status">{{ jobLabels[job.status] }}</span>
    </div>
    <ElProgress :percentage="job.progress" :status="job.status === 'failed' ? 'exception' : undefined" />
    <dl class="git-stats">
      <div v-for="(label, key) in counts" :key="key"><dt>{{ label }}</dt><dd>{{ job[key] }}</dd></div>
    </dl>
    <p v-if="job.error_message" class="git-error">{{ job.error_message }}</p>
    <details v-if="job.issues.length" class="dependency-graph-list">
      <summary>索引明细（{{ job.issues.length }}）</summary>
      <ul><li v-for="(item, index) in job.issues" :key="index">
        <span v-if="item.code === 'EMPTY_DOCUMENT'">正常跳过 · </span>
        <code>{{ item.path }}</code> {{ item.reason }}
      </li></ul>
    </details>
    <ElButton v-if="jobRunning(job)" size="small" :disabled="busy || job.cancel_requested"
      @click="$emit('cancel')">{{ job.cancel_requested ? '正在取消' : '取消索引' }}</ElButton>
    <ElButton v-else-if="['failed', 'partial', 'cancelled'].includes(job.status)" size="small" :disabled="busy"
      @click="$emit('retry')">重试索引</ElButton>
  </section>
</template>
