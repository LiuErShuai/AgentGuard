<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { init, use } from 'echarts/core'
import { BarChart, GraphChart, LineChart } from 'echarts/charts'
import { GridComponent, TooltipComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'

use([BarChart, GraphChart, LineChart, GridComponent, TooltipComponent, CanvasRenderer])
const props = defineProps({ option: { type:Object, required:true }, label:String })
const emit = defineEmits(['select'])
const container = ref(null)
let chart, observer

function draw() {
  chart?.setOption({ animation:false, tooltip:{ renderMode:'richText' }, ...props.option }, { notMerge:true })
}
onMounted(() => {
  chart = init(container.value)
  chart.on('click', (event) => emit('select', event.data))
  draw()
  observer = new ResizeObserver(() => chart?.resize())
  observer.observe(container.value)
})
watch(() => props.option, draw)
onBeforeUnmount(() => {
  observer?.disconnect()
  chart?.dispose()
})
</script>

<template><div ref="container" class="report-chart" role="img" :aria-label="label" /></template>
<style scoped>.report-chart{width:100%;height:255px;min-width:0}</style>
