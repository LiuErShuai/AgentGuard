<script setup>
import { computed } from 'vue'
import SignatureComparison from './SignatureComparison.vue'
import { symbolChanges, symbolTypes } from '../../utils/structure.js'

const props = defineProps({ item: { type: Object, required: true }, comparisonId: Number })
const selected = computed(() => props.item.new_symbol || props.item.old_symbol)
const ranges = (symbol) => symbol ? `${symbol.start_line}–${symbol.end_line}` : '—'
const labelImport = (value) =>
  [value.relative_level ? '.'.repeat(value.relative_level) + (value.module || '') : value.module,
    value.imported_name, value.alias ? `as ${value.alias}` : ''].filter(Boolean).join(' · ')
const diffs = [
  ['added_imports', '新增导入'], ['removed_imports', '删除导入'],
  ['added_calls', '新增调用点'], ['removed_calls', '删除调用点'],
]
const flags = [
  ['body_changed', '函数体或类体变化'], ['decorators_changed', '装饰器变化'],
  ['inheritance_changed', '基类变化'], ['docstring_changed', '文档字符串变化'],
  ['location_changed', '位置变化'],
]
const matches = { logical_key: '稳定逻辑标识', git_renamed_path: 'Git 文件重命名对应',
  unique_body_and_signature: '同作用域内唯一相同函数体与签名', duplicate_unique_structure: '同名的唯一结构',
  duplicate_ambiguous: '同名定义存在歧义', unavailable_side: '一侧不可比较', not_matched: '无匹配定义' }
</script>

<template>
  <article class="structure-detail" aria-label="符号详情">
    <header class="git-inline">
      <h2><code>{{ selected.qualified_name }}</code></h2>
      <span class="structure-pill" :data-kind="item.change_type">{{ symbolChanges[item.change_type] }}</span>
    </header>
    <p>{{ symbolTypes[selected.symbol_type] }} · <code>{{ selected.file_path }}</code></p>
    <p>基准 L{{ ranges(item.old_symbol) }} · 目标 L{{ ranges(item.new_symbol) }}</p>
    <p class="git-muted">匹配依据：{{ matches[item.matching_method] || item.matching_method }}</p>
    <p v-for="warning in item.warnings" :key="warning" class="git-error">{{ warning }}</p>
    <SignatureComparison :before="item.old_symbol?.signature" :after="item.new_symbol?.signature" :details="item.details" />
    <section class="structure-section" aria-label="结构变化">
      <h3>结构与成员</h3>
      <ul class="structure-list">
        <template v-for="[field, label] in flags" :key="field"><li v-if="item.details[field]">{{ label }}</li></template>
        <li v-for="child in item.details.added_children || []" :key="'added-' + child.local_key">新增成员 <code>{{ child.name }}</code></li>
        <li v-for="child in item.details.removed_children || []" :key="'removed-' + child.local_key">删除成员 <code>{{ child.name }}</code></li>
        <li v-for="child in item.details.modified_children || []" :key="'modified-' + child.local_key">修改成员 <code>{{ child.name }}</code></li>
      </ul>
      <p v-if="selected.decorators.length">装饰器 <code>{{ selected.decorators.join(', ') }}</code></p>
      <p v-if="selected.bases.length || item.old_symbol?.bases.length">基类 <code>{{ item.old_symbol?.bases.join(', ') || '—' }} → {{ item.new_symbol?.bases.join(', ') || '—' }}</code></p>
    </section>
    <section class="structure-section">
      <h3>导入与调用点</h3>
      <p class="git-muted">按源码提取，调用目标静态未解析。</p>
      <dl class="structure-values">
        <template v-for="[field, label] in diffs" :key="field">
          <div v-if="item.details[field]?.length"><dt>{{ label }}</dt>
            <dd v-for="(ref, index) in item.details[field]" :key="index"><code>{{ ref.callee_expression || labelImport(ref) }}</code></dd>
          </div>
        </template>
      </dl>
      <details v-if="selected.imports.length || selected.calls.length">
        <summary>查看当前版本的提取记录</summary>
        <ul class="structure-list">
          <li v-for="(value, index) in selected.imports" :key="'imp-' + index">L{{ value.line_number }} · 导入 <code>{{ labelImport(value) }}</code></li>
          <li v-for="(value, index) in selected.calls" :key="'call-' + index">L{{ value.line_number }} · 调用点 <code>{{ value.callee_expression }}</code></li>
        </ul>
      </details>
    </section>
    <section class="structure-section" aria-label="Git Diff 证据">
      <h3>Git Diff 证据</h3>
      <RouterLink class="project-link" :to="{ path: `/changes/${comparisonId}`, query: { file: item.file_id } }">查看对应 Git Diff</RouterLink>
      <ul class="structure-list">
        <li v-for="(entry, index) in item.evidence" :key="index">
          <RouterLink class="project-link" :to="{ path: `/changes/${comparisonId}`,
            query: { file: item.file_id, side: entry.side, line: entry.line_number } }">
            {{ entry.side === 'base' ? '基准' : '目标' }} L{{ entry.line_number }}
          </RouterLink>
          <code> {{ entry.hunk_header }}</code>
        </li>
      </ul>
    </section>
  </article>
</template>
