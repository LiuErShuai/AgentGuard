<script setup>
import { ElButton } from 'element-plus'
import { ref } from 'vue'
import { copyGitText, shortSha } from '../../utils/git.js'
import { localDate } from '../../utils/project.js'

const props = defineProps({ commit: { type: Object, required: true } })
defineEmits(['parent', 'compare', 'base', 'target'])
const feedback = ref('')
async function copy() {
  try { await copyGitText(props.commit.sha); feedback.value = 'SHA 已复制。' }
  catch { feedback.value = '无法访问剪贴板，可手动复制完整 SHA。' }
}
</script>

<template>
  <section class="git-commit-detail" aria-label="提交详情">
    <div class="git-inline"><code>{{ commit.sha }}</code><ElButton text @click="copy">复制 SHA</ElButton></div>
    <p v-if="feedback" role="status">{{ feedback }}</p>
    <pre class="git-message">{{ commit.message }}</pre>
    <dl class="git-commit-meta">
      <div><dt>作者</dt><dd>{{ commit.author_name }} · {{ commit.author_email }}</dd></div>
      <div><dt>作者时间</dt><dd>{{ localDate(commit.authored_at) }}</dd></div>
      <div><dt>提交者</dt><dd>{{ commit.committer_name }}</dd></div>
      <div><dt>提交时间</dt><dd>{{ localDate(commit.committed_at) }}</dd></div>
    </dl>
    <p v-if="commit.is_root">初始提交 · 无父提交</p>
    <div v-else class="git-inline">
      <span>{{ commit.is_merge ? '合并提交的父版本' : '父版本' }}</span>
      <ElButton v-for="(sha, index) in commit.parent_shas" :key="sha" text
        @click="$emit('parent', sha)">{{ shortSha(sha) }}{{ index === 0 ? '（默认）' : '' }}</ElButton>
    </div>
    <div class="git-inline">
      <ElButton type="primary" @click="$emit('compare', commit.sha)">分析此次提交</ElButton>
      <ElButton @click="$emit('base', commit.sha)">设为基准</ElButton>
      <ElButton @click="$emit('target', commit.sha)">设为目标</ElButton>
    </div>
  </section>
</template>
