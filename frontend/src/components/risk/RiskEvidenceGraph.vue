<script setup>
import { computed, ref, watch } from 'vue'
import RiskChart from './RiskChart.vue'

const props = defineProps({ graph: Object, findingId: String })
const selected = ref(null)
const palette = { finding: '#944e34', evidence: '#215c6a', file: '#376b88', symbol: '#605785',
  module: '#397864', dependency_path: '#8b6327', project: '#526577', commit: '#526577',
  agent: '#767b8d', test: '#512d73', recommendation: '#896e39' }
const visible = computed(() => {
  const root = props.findingId ? 'finding:' + props.findingId : null
  if (!root) return props.graph || { nodes: [], edges: [] }
  const choices = new Set([root])
  const all = props.graph?.edges || []
  for (let depth = 0; depth < 4; depth += 1) {
    for (const edge of all) {
      if (choices.has(edge.source)) choices.add(edge.target)
    }
  }
  return { nodes: (props.graph?.nodes || []).filter((node) => choices.has(node.id)),
    edges: all.filter((edge) => choices.has(edge.source) && choices.has(edge.target)) }
})
const options = computed(() => ({
  tooltip: { renderMode: 'richText' },
  series: [{
    type: 'graph', layout: 'force', roam: true,
    force: { repulsion: 195, edgeLength: [75, 150], gravity: 0.16 },
    edgeSymbol: ['none', 'arrow'], edgeSymbolSize: 6,
    data: visible.value.nodes.map((node) => ({ id: node.id, name: node.label.slice(0, 45), node,
      symbolSize: node.type === 'finding' ? 23 : 14,
      itemStyle: { color: palette[node.type] || '#526577' },
      label: { show: node.type === 'finding' || node.type === 'file', position: 'bottom' },
    })),
    links: visible.value.edges.map((edge) => ({ source: edge.source, target: edge.target,
      name: edge.type, relationship: edge })),
    emphasis: { focus: 'adjacency', edgeLabel: { show: true, formatter: (p) => p.data.name } },
  }],
}))
const relations = computed(() => visible.value.edges.filter((row) =>
  selected.value && (row.source === selected.value.id || row.target === selected.value.id)))
function select(data) { selected.value = data?.node || null }
watch(() => [props.graph, props.findingId], () => { selected.value = null })
</script>

<template>
  <section aria-label="风险证据图">
    <RiskChart :options="options" label="风险证据关系图" @select="select" />
    <p v-if="graph?.truncated" class="risk-muted">画布达到节点上限，可从证据列表查看来源。</p>
    <div v-if="selected" class="risk-note">
      <strong>{{ selected.label }}</strong> · {{ selected.type }}
      <ul><li v-for="row in relations" :key="row.source + row.target">{{ row.type }}</li></ul>
    </div>
    <details><summary>节点与关系（{{ visible.nodes.length }} 个节点）</summary>
      <div class="risk-node-list">
        <button v-for="node in visible.nodes" :key="node.id" @click="select({ node })">{{ node.type }} · {{ node.label }}</button>
      </div>
    </details>
  </section>
</template>
