<script setup>
import { computed } from 'vue'

const props = defineProps({ status: { type: String, default: 'unknown' } })
const states = {
  healthy: { type: 'success', label: '正常' },
  checking: { type: 'primary', label: '检测中' },
  unavailable: { type: 'warning', label: '不可用' },
  offline: { type: 'danger', label: '离线' },
  unknown: { type: 'info', label: '未检测' },
}
const state = computed(() => states[props.status] || states.unknown)
</script>

<template>
  <el-tag class="status-tag" :data-state="props.status" :type="state.type" effect="light" size="default" round>
    <span class="status-dot" aria-hidden="true" />{{ state.label }}
  </el-tag>
</template>
