<script setup>
import { computed, ref, watch } from 'vue'
import ReportChart from './ReportChart.vue'
import { colors, findPath } from './reportCharts.js'

const props = defineProps({ graph:Object, kind:String })
const emit = defineEmits(['select'])
const from = ref('')
const to = ref('')
watch(() => props.graph, () => { from.value = ''; to.value = '' })
const graph = computed(() => {
  const nodes = (props.graph?.nodes || []).slice(0, 300)
  const keys = new Set(nodes.map((item) => item.id))
  return {nodes,edges:(props.graph?.edges || []).filter((item) => keys.has(item.source) && keys.has(item.target)).slice(0,1000)}
})
const path = computed(() => findPath(graph.value.edges, from.value, to.value))
const labels = { dependency:'依赖关系图', risk:'证据关系图', workflow:'工作流拓扑' }
const option = computed(() => ({
  series:[{ type:'graph', layout:'circular', roam:true, symbolSize:10,
    label:{show:graph.value.nodes.length <= 25,position:'right',width:120,overflow:'truncate'},
    data:graph.value.nodes.map((item)=>({id:item.id,name:item.name || item.label || item.id,
      itemStyle:{color:item.active || path.value.includes(item.id) ? colors.highlight : colors.base}})),
    links:graph.value.edges.map((edge)=>({source:edge.source,target:edge.target,
      lineStyle:{color:path.value.some((id,i)=>id===edge.source && path.value[i+1]===edge.target) ? colors.highlight : '#a1b4bf'}})),
    edgeSymbol:['none','arrow'],edgeSymbolSize:5, emphasis:{focus:'adjacency'},
  }],
}))
</script>

<template>
  <div v-if="graph.nodes.length" class="report-graph">
    <div v-if="kind === 'dependency'" class="report-actions">
      <label>路径起点 <select v-model="from" aria-label="路径起点"><option value="">选择节点</option><option v-for="node in graph.nodes" :value="node.id" :key="node.id">{{ node.name }}</option></select></label>
      <label>路径终点 <select v-model="to" aria-label="路径终点"><option value="">选择节点</option><option v-for="node in graph.nodes" :value="node.id" :key="node.id">{{ node.name }}</option></select></label>
    </div>
    <p v-if="from && to">{{ path.length ? '已高亮当前报告中的路径' : '当前报告范围内未找到路径' }}</p>
    <ReportChart :label="labels[kind]" :option="option" @select="emit('select', $event.id)" />
  </div>
</template>
