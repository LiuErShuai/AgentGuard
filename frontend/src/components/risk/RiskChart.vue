<script setup>
import { BarChart, GraphChart, LineChart } from 'echarts/charts'
import { GridComponent, TooltipComponent } from 'echarts/components'
import { init, use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'

use([BarChart, GraphChart, LineChart, GridComponent, TooltipComponent, CanvasRenderer])
const props = defineProps({ options: Object, label: String })
const emit = defineEmits(['select'])
const canvas = ref(null)
let chart
let observer
function render() {
  chart?.setOption({ animation: false, ...props.options }, { notMerge: true })
}
onMounted(() => {
  chart = init(canvas.value)
  chart.on('click', ({ data }) => emit('select', data))
  observer = new ResizeObserver(() => chart?.resize())
  observer.observe(canvas.value)
  render()
})
watch(() => props.options, render)
onBeforeUnmount(() => { observer?.disconnect(); chart?.dispose() })
</script>

<template><div ref="canvas" class="risk-canvas" role="img" :aria-label="label"></div></template>
