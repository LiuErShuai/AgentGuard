<script setup>
import { CanvasRenderer } from 'echarts/renderers'
import { GraphChart } from 'echarts/charts'
import { init, use } from 'echarts/core'
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { nodeLabels, relationLabels, statusLabels } from '../../utils/dependency.js'

use([CanvasRenderer, GraphChart])
const props = defineProps({ nodes: Array, edges: Array, selected: String })
const emit = defineEmits(['node', 'edge'])
const canvas = ref(null)
const palette = { module: '#3d63d5', class: '#7b56b2', function: '#007f7a', method: '#ad5d24' }
const connections = { IMPORT: '#4967ba', CALL: '#19827c', INHERIT: '#9a548d' }
let chart
let resize

function render() {
  if (!chart) return
  const positions = new Map(props.nodes.map((node, i) => [node.node_key, i]))
  const visible = props.edges.filter((edge) => positions.has(edge.target_node_key) && positions.has(edge.source_node_key))
  const streams = new Map()
  const links = visible.map((edge) => {
    const pair = [edge.source_node_key, edge.target_node_key].sort().join(',')
    const index = streams.get(pair) || 0
    streams.set(pair, index + 1)
    return { source: edge.source_node_key, target: edge.target_node_key, edge,
      lineStyle: { color: connections[edge.edge_type], opacity: 0.8,
        curveness: index ? (index % 2 ? 1 : -1) * Math.min(0.5, (index + 1) * 0.12) : 0,
        type: edge.resolution_status === 'candidate' ? 'dashed' : 'solid' } }
  })
  chart.setOption({ series: [{
    type: 'graph', layout: 'force', roam: true, draggable: true,
    force: { repulsion: 330, edgeLength: [110, 180], gravity: 0.16 },
    scaleLimit: { min: 0.35, max: 4 },
    edgeSymbol: ['none', 'arrow'], edgeSymbolSize: 8,
    emphasis: { focus: 'adjacency' }, label: { show: true, position: 'bottom', color: '#263553', fontSize: 11 },
    data: props.nodes.map((node) => ({
      id: node.node_key, name: node.name, node, symbolSize: props.selected === node.node_key ? 27 : 18,
      itemStyle: { color: palette[node.node_type], borderWidth: 2, borderColor: '#ffffff' },
    })),
    links,
  }] }, { notMerge: true })
}

onMounted(() => {
  chart = init(canvas.value)
  chart.on('click', ({ data }) => {
    if (data?.node) emit('node', data.node)
    if (data?.edge) emit('edge', data.edge)
  })
  resize = new ResizeObserver(() => chart?.resize())
  resize.observe(canvas.value)
  render()
})
watch(() => [props.nodes, props.edges], render)
onBeforeUnmount(() => { resize?.disconnect(); chart?.dispose() })
</script>

<template>
  <div class="dependency-graph">
    <div class="dependency-legend">
      <span v-for="(color, kind) in palette" :key="kind"><i :style="{ background: color }"></i>{{ nodeLabels[kind] }}</span>
      <span v-for="(color, kind) in connections" :key="kind"><i class="dependency-dash" :style="{ color }"></i>{{ relationLabels[kind] }}</span>
      <span><i class="dependency-dash dashed"></i>候选</span>
    </div>
    <div ref="canvas" class="dependency-canvas" role="img" aria-label="依赖关系图"></div>
    <p class="git-muted">可拖动节点或缩放画布。未解析和外部关系可在关系列表中查看。</p>
    <details class="dependency-graph-list">
      <summary>节点列表（{{ nodes.length }}）</summary>
      <ul><li v-for="node in nodes" :key="node.node_key">
        <button type="button" class="dependency-link" @click="$emit('node', node)">{{ node.qualified_name }}</button>
        <span>{{ nodeLabels[node.node_type] }}</span>
      </li></ul>
    </details>
    <details class="dependency-graph-list">
      <summary>关系列表（{{ edges.length }}）</summary>
      <ul><li v-for="edge in edges" :key="edge.id">
        <button type="button" class="dependency-link" @click="$emit('edge', edge)">
          {{ relationLabels[edge.edge_type] }} · {{ edge.source_file }}:{{ edge.line_number }}
        </button>
        <span>{{ statusLabels[edge.resolution_status] }}</span>
      </li></ul>
    </details>
  </div>
</template>
