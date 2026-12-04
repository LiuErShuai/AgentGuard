<script setup>
defineProps({ finding: { type: Object, required: true } })
</script>

<template>
  <div v-if="finding.narrative" aria-label="风险事实与推断">
    <strong>代码事实</strong>
    <p>{{ finding.description }}</p>
    <ul>
      <li v-for="reference in [...new Set(finding.narrative.facts.map(fact => fact.evidence_ref))]" :key="reference">
        <code>{{ reference }}</code>
      </li>
    </ul>
    <template v-if="finding.narrative.inferences.length">
      <strong>风险推断</strong>
      <ul>
        <li v-for="(item, index) in finding.narrative.inferences" :key="index">
          {{ item.statement }} · 适用范围 {{ item.scope }}
        </li>
      </ul>
    </template>
    <template v-if="finding.narrative.unknowns.length">
      <strong>未知内容</strong>
      <ul><li v-for="(note, index) in finding.narrative.unknowns" :key="index">{{ note }}</li></ul>
    </template>
  </div>
  <p v-else>{{ finding.description }}</p>
</template>
