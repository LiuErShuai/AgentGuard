<script setup>
defineProps({ statistics: { type: Object, required: true } })
const labels = [
  ['total_files', '已处理文件'], ['added_files', '新增文件'], ['modified_files', '修改文件'],
  ['deleted_files', '删除文件'], ['renamed_files', '重命名'], ['copied_files', '复制'],
  ['type_changed_files', '类型变更'], ['binary_files', '二进制'],
  ['total_additions', '新增行'], ['total_deletions', '删除行'],
]
</script>

<template>
  <section class="panel git-workspace" aria-label="变更统计">
    <h2>变更统计</h2>
    <dl class="git-stats">
      <div v-for="[key, label] in labels" :key="key"><dt>{{ label }}</dt><dd class="mono">{{ statistics[key] }}</dd></div>
    </dl>
    <p v-if="statistics.unknown_line_count_files" class="git-muted">
      有 {{ statistics.unknown_line_count_files }} 个文件行数未知，行数合计只包含已知值。
    </p>
    <p v-if="statistics.unprocessed_files === null || statistics.unprocessed_files > 0" class="git-error">
      未处理文件数：{{ statistics.unprocessed_files ?? '未知' }}。
    </p>
  </section>
</template>
