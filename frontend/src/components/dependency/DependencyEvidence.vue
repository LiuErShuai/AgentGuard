<script setup>
import { expression, relationLabels, statusLabels } from '../../utils/dependency.js'

defineProps({ edges: { type: Array, default: () => [] } })
</script>

<template>
  <ul v-if="edges.length" class="dependency-evidence">
    <li v-for="(edge, index) in edges" :key="edge.id ?? index">
      <span class="structure-pill" :data-kind="edge.resolution_status">{{ statusLabels[edge.resolution_status] }}</span>
      {{ relationLabels[edge.edge_type] }} · <code>{{ expression(edge) }}</code>
      <small>{{ edge.source_file }}:{{ edge.line_number }}{{ edge.evidence.line_precision === 'class_start' ? '（类定义起始行）' : '' }}</small>
    </li>
  </ul>
</template>
