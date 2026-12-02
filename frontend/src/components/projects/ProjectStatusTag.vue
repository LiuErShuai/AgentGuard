<script setup>
import { computed } from 'vue'
import StatusTag from '../common/StatusTag.vue'
import { projectStatus } from '../../utils/project.js'

const props = defineProps({ status: { type: String, required: true } })
const state = computed(() => projectStatus[props.status] || { label: '未知', tone: 'info' })
</script>

<template>
  <StatusTag :status="status" :label="state.label" :tone="state.tone" />
</template>
