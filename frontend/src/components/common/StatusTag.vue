<script setup>
import { computed } from 'vue'

const props = defineProps({
  status: { type: String, default: 'unknown' },
  label: String,
  tone: String,
})
const states = {
  healthy: { type: 'success', label: '正常' },
  checking: { type: 'primary', label: '检测中' },
  unavailable: { type: 'warning', label: '不可用' },
  offline: { type: 'danger', label: '离线' },
  unknown: { type: 'info', label: '未检测' },
  COMPLETED: { type: 'success', label: '已完成' },
  COMPLETE: { type: 'success', label: '完整' },
  PASSED: { type: 'success', label: '通过' },
  APPROVED: { type: 'success', label: '已批准' },
  READY: { type: 'success', label: '可检索' },
  RUNNING: { type: 'primary', label: '运行中' },
  PARTIAL: { type: 'warning', label: '部分完成' },
  PARTIALLY_VERIFIED: { type: 'warning', label: '静态验证' },
  PAUSED: { type: 'warning', label: '已暂停' },
  BLOCKED: { type: 'warning', label: '受阻' },
  WAITING_APPROVAL: { type: 'warning', label: '等待审批' },
  FAILED: { type: 'danger', label: '失败' },
  ERROR: { type: 'danger', label: '错误' },
  TIMEOUT: { type: 'danger', label: '超时' },
  REJECTED: { type: 'danger', label: '已拒绝' },
  NOT_RUN: { type: 'info', label: '未执行' },
  SKIPPED: { type: 'info', label: '已跳过' },
  UNAVAILABLE: { type: 'info', label: '暂无来源' },
  QUEUED: { type: 'info', label: '排队' },
  CANCELLED: { type: 'info', label: '已取消' },
}
const state = computed(() => states[props.status] || states[props.status?.toUpperCase()] ||
  { type:'info', label:props.status })
</script>

<template>
  <el-tag class="status-tag" :data-state="props.status" :type="tone || state.type" effect="light" round>
    <span class="status-dot" aria-hidden="true" />{{ label || state.label }}
  </el-tag>
</template>
