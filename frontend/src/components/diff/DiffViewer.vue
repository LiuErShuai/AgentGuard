<script setup>
import { ElButton } from 'element-plus'
import { computed, ref, watch, watchPostEffect } from 'vue'
import { changeTypes, copyGitText } from '../../utils/git.js'

const props = defineProps({ file: { type: Object, required: true },
  focusSide: { type: String, default: '' }, focusLine: { type: Number, default: 0 } })
const feedback = ref('')
const visible = ref(1000)
const diffBody = ref(null)
watch(() => props.file.id, () => { visible.value = 1000; feedback.value = '' })
const totalLines = computed(() => props.file.hunks.reduce((sum, hunk) => sum + hunk.lines.length, 0))
function focused(line) {
  return props.focusLine > 0 && (props.focusSide === 'base' ? line.old_line_number :
    props.focusSide === 'target' ? line.new_line_number : null) === props.focusLine
}
watch(() => [props.file.id, props.focusLine, props.focusSide], () => {
  let offset = 0
  for (const hunk of props.file.hunks) {
    const index = hunk.lines.findIndex(focused)
    if (index >= 0) { visible.value = Math.max(visible.value, offset + index + 1); break }
    offset += hunk.lines.length
  }
}, { immediate: true })
const hunks = computed(() => {
  let remaining = visible.value
  const result = []
  for (const hunk of props.file.hunks) {
    if (remaining <= 0) break
    result.push({ ...hunk, lines: hunk.lines.slice(0, remaining) })
    remaining -= hunk.lines.length
  }
  return result
})
watchPostEffect(() => {
  if (props.focusLine && props.focusSide && hunks.value.length) {
    diffBody.value?.querySelector('.diff-focus')?.scrollIntoView?.({ block: 'center', inline: 'nearest' })
  }
})
const mark = { addition: '+', deletion: '−', context: ' ', metadata: '\\' }
async function copy() {
  try { await copyGitText(props.file.patch_text); feedback.value = '已复制保存的 Patch。' }
  catch { feedback.value = '无法访问剪贴板，可手动选择文本。' }
}
</script>

<template>
  <section class="diff-viewer" aria-label="文件差异">
    <div class="git-inline diff-file-heading">
      <h2><code>{{ file.new_path || file.old_path }}</code></h2>
      <ElButton v-if="file.patch_text" text @click="copy">复制 Patch</ElButton>
    </div>
    <dl class="git-commit-meta">
      <div v-if="file.old_path"><dt>旧路径</dt><dd><code>{{ file.old_path }}</code></dd></div>
      <div v-if="file.new_path"><dt>新路径</dt><dd><code>{{ file.new_path }}</code></dd></div>
      <div><dt>变更</dt><dd>{{ changeTypes[file.change_type] }}<span v-if="file.similarity !== null"> · {{ file.similarity }}% 相似</span></dd></div>
      <div v-if="file.old_mode !== file.new_mode"><dt>文件模式</dt><dd>{{ file.old_mode || '—' }} → {{ file.new_mode || '—' }}</dd></div>
    </dl>
    <p v-if="feedback" role="status">{{ feedback }}</p>
    <p v-if="file.truncated" class="git-error" role="status">Patch 已截断或超出分析范围。</p>
    <p v-if="file.hunks_truncated" class="git-muted">结构化预览达到行数上限，可复制已保存的 Patch。</p>
    <p v-for="warning in file.warnings" :key="warning" class="git-error">{{ warning }}</p>
    <p v-if="file.is_binary" class="git-muted">二进制文件没有文本差异。</p>
    <p v-else-if="!hunks.length" class="git-muted">
      {{ file.truncated ? '没有可展示的完整文本行。' : '没有文本行变化。' }}
    </p>
    <div v-else ref="diffBody" class="diff-scroll" tabindex="0" aria-label="统一差异，可横向滚动">
      <template v-for="(hunk, index) in hunks" :key="index">
        <div class="diff-hunk">{{ hunk.header }}</div>
        <div v-for="(line, lineIndex) in hunk.lines" :key="lineIndex"
          :class="[`diff-line diff-${line.type}`, { 'diff-focus': focused(line) }]">
          <span class="diff-number" aria-label="旧行号">{{ line.old_line_number ?? '' }}</span>
          <span class="diff-number" aria-label="新行号">{{ line.new_line_number ?? '' }}</span>
          <span class="diff-mark">{{ line.type === 'metadata' ? '' : mark[line.type] }}</span>
          <code>{{ line.content }}</code>
        </div>
      </template>
    </div>
    <ElButton v-if="totalLines > visible" text type="primary" @click="visible += 1000">
      继续显示（{{ visible }} / {{ totalLines }} 行）
    </ElButton>
  </section>
</template>
