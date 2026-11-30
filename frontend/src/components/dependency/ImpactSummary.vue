<script setup>
import DependencyEvidence from './DependencyEvidence.vue'
import { impactLabels, nodeLabels, relationLabels } from '../../utils/dependency.js'

defineProps({ result: { type: Object, required: true }, unknown: { type: Number, default: 0 } })
defineEmits(['node'])
</script>

<template>
  <dl class="git-stats">
    <div v-for="item in ['direct', 'transitive', 'candidate']" :key="item">
      <dt>{{ impactLabels[item] }}</dt><dd>{{ result.counts?.[item] || 0 }}</dd>
    </div>
    <div v-for="item in ['module', 'function', 'class', 'method']" :key="item">
      <dt>影响{{ nodeLabels[item] }}</dt><dd>{{ result.counts?.[item] || 0 }}</dd>
    </div>
    <div><dt>无法确定</dt><dd>{{ unknown }}</dd></div>
  </dl>
  <p v-if="result.truncated || result.depth_limited" class="git-muted" role="status">
    {{ result.truncated ? '列表达到显示上限。' : '' }}{{ result.depth_limited ? '遍历达到传播深度上限。' : '' }}
  </p>
  <p v-if="!result.items?.length" class="git-muted">在当前图和条件下没有可达的使用方。</p>
  <ol v-else class="dependency-impact-list">
    <li v-for="row in result.items" :key="row.node.node_key">
      <details>
        <summary><code>{{ row.node.qualified_name }}</code> · {{ impactLabels[row.impact_type] }} · 深度 {{ row.impact_depth }}</summary>
        <button class="dependency-link" type="button" @click="$emit('node', row.node)">选中节点</button>
        <p>{{ nodeLabels[row.node.node_type] }} · {{ row.node.file_path || '命名空间' }}</p>
        <p>{{ row.relation_types.map((kind) => relationLabels[kind]).join(' / ') }} · <code>{{ row.path_names.join(' → ') }}</code></p>
        <DependencyEvidence :edges="row.evidence" />
      </details>
    </li>
  </ol>
</template>
