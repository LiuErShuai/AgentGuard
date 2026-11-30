<script setup>
import { ElTree } from 'element-plus'
import { computed } from 'vue'
import { structureTree, symbolChanges, symbolTypes } from '../../utils/structure.js'

const props = defineProps({ items: { type: Array, required: true } })
defineEmits(['select'])
const tree = computed(() => structureTree(props.items))
</script>

<template>
  <ElTree :data="tree" node-key="id" :expand-on-click-node="false" :default-expand-all="true"
    highlight-current aria-label="代码符号树" @node-click="$emit('select', $event.id)">
    <template #default="{ data }">
      <span class="structure-tree-row">
        <code class="structure-tree-label" :title="data.label">{{ data.label }}</code>
        <span class="structure-kind">{{ symbolTypes[data.kind] }}</span>
        <span class="structure-pill" :data-kind="data.status">{{ symbolChanges[data.status] }}</span>
      </span>
    </template>
  </ElTree>
</template>
