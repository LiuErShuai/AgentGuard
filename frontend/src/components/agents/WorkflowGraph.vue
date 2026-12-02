<script setup>
defineProps({ agents: Array, states: Object, plan: Object, ended: Boolean })
const route = [
  ['supervisor'],
  ['change_analysis', 'code_structure', 'dependency_impact', 'knowledge', 'test_impact'],
  ['risk_assessment'],
  ['review'],
]
const labels = {
  PENDING: '待执行', RUNNING: '执行中', COMPLETED: '已结束', FAILED: '失败',
  SKIPPED: '未分配', PARTIAL: '部分完成', BLOCKED: '缺少输入',
}
function state(name, states, plan, ended) {
  return states[name] || { status: ended || (plan && !plan.required_agents.includes(name) && route[1].includes(name)) ? 'SKIPPED' : 'PENDING' }
}
</script>
<template>
  <section class="workflow-graph" aria-label="工作流图">
    <div v-for="(lane, index) in route" :key="lane[0]" class="workflow-lane">
      <span class="workflow-lane-name">{{ ['规划', '并行分析', '风险评估', '复核'][index] }}</span>
      <div class="workflow-lane-track">
        <details v-for="name in lane" :key="name" class="workflow-node" :data-status="state(name, states, plan, ended).status">
          <summary>
            <span>{{ agents.find((agent) => agent.name === name)?.label || name }}</span>
            <small>{{ labels[state(name, states, plan, ended).status] }}</small>
          </summary>
          <p v-if="states[name]?.duration_ms != null">{{ states[name].duration_ms }} ms</p>
          <code v-if="states[name]?.error_code">{{ states[name].error_code }}</code>
          <ul v-if="states[name]?.tools?.length">
            <li v-for="(tool, position) in states[name].tools" :key="position">{{ tool.name }} · {{ labels[tool.status] }}</li>
          </ul>
        </details>
      </div>
    </div>
  </section>
</template>
