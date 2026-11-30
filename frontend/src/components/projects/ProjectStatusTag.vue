<script setup>
import { ElTag } from 'element-plus'
import { computed } from 'vue'
import { projectStatus } from '../../utils/project.js'

const props = defineProps({ status: { type: String, required: true } })
const state = computed(() => projectStatus[props.status] || { label: '未知', tone: 'info' })
</script>

<template>
  <ElTag round effect="light" :type="state.tone">{{ state.label }}</ElTag>
</template>
