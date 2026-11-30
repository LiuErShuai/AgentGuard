<script setup>
import { ElButton } from 'element-plus'
import { computed, reactive, watch } from 'vue'
import { documentLabels, useKnowledgeStore } from '../../stores/knowledge.js'

const props = defineProps({ consent: Boolean })
const store = useKnowledgeStore()
const data = store.data
const form = reactive({ query: '', commit_sha: '', top_k: 5, min_similarity: 0,
  document_type: '', language: '', file_path: '', symbol_type: '', source_type: '' })
const result = computed(() => data.search)
watch(() => data.base?.id, () => { form.query = form.commit_sha = '' })

function submit() {
  if (!form.query.trim()) return
  const { query, commit_sha, top_k, min_similarity, ...filters } = form
  store.search({ query: query.trim(), commit_sha: commit_sha || undefined, top_k, min_similarity,
    filters: Object.fromEntries(Object.entries(filters).filter(([, value]) => value)),
    allow_external: props.consent })
}
</script>

<template>
  <section class="panel git-workspace knowledge-panel" aria-label="知识检索">
    <h2>检索项目知识</h2>
    <form @submit.prevent="submit">
      <label class="knowledge-field">
        查询问题
        <input v-model="form.query" required maxlength="2000" autocomplete="off" placeholder="例如：订单创建方法在哪里？">
      </label>
      <div class="dependency-tools">
        <label class="dependency-field">检索提交<select v-model="form.commit_sha" aria-label="检索提交">
          <option value="">默认版本</option>
          <option v-for="sha in data.stats?.commits" :key="sha" :value="sha">{{ sha.slice(0, 12) }}</option>
        </select></label>
        <label class="dependency-field">Top-K<input v-model.number="form.top_k" type="number" min="1" max="50" required></label>
        <label class="dependency-field">最低相似度<input v-model.number="form.min_similarity" type="number" min="-1" max="1" step="0.01" required></label>
        <label class="dependency-field">文档类型<select v-model="form.document_type" aria-label="文档类型">
          <option value="">全部</option><option v-for="(label, key) in documentLabels" :value="key" :key="key">{{ label }}</option>
        </select></label>
        <label class="dependency-field">语言<select v-model="form.language" aria-label="语言">
          <option value="">全部</option><option v-for="item in ['python','markdown','text','rst','json','yaml','toml','pdf']" :key="item">{{ item }}</option>
        </select></label>
        <ElButton type="primary" native-type="submit" :loading="store.loading.search">检索</ElButton>
      </div>
      <details>
        <summary>路径和来源筛选</summary>
        <div class="dependency-tools">
          <label class="dependency-field">仓库相对路径<input v-model.trim="form.file_path" maxlength="1024"></label>
          <label class="dependency-field">符号类型
            <select v-model="form.symbol_type"><option value="">全部</option>
              <option v-for="kind in ['module','class','function','async_function','method','async_method','nested_function']" :key="kind">{{ kind }}</option>
            </select>
          </label>
          <label class="dependency-field">来源<select v-model="form.source_type">
            <option value="">全部</option><option value="git">Git 快照</option><option value="analysis">历史分析</option>
          </select></label>
        </div>
      </details>
    </form>
    <p v-if="store.errors.search" role="alert" class="git-error">{{ store.errors.search }}</p>
    <div v-if="result" aria-label="检索结果" role="region">
      <h3>检索结果（{{ result.total }}）</h3>
      <p v-if="result.commit_sha" class="git-muted"><code>{{ result.commit_sha }}</code></p>
      <p v-for="warning in result.warnings" :key="warning" class="git-muted">{{ warning }}</p>
      <p v-if="!result.results.length" class="git-muted">当前提交和筛选条件下没有匹配分块。</p>
      <article v-for="row in result.results" :key="row.evidence_id" class="knowledge-evidence">
        <header class="git-inline"><strong>{{ row.symbol_name || row.file_path }}</strong>
          <span class="structure-pill">排序 {{ row.score.toFixed(3) }} · 相似度 {{ row.similarity.toFixed(3) }}</span>
        </header>
        <code>{{ row.file_path }} · L{{ row.start_line }}–{{ row.end_line }}</code>
        <p v-if="row.metadata.heading_path" class="git-muted">{{ row.metadata.heading_path }}</p>
        <pre>{{ row.content }}</pre>
        <div class="git-inline">
          <ElButton text @click="store.evidence(row)">查看来源位置</ElButton>
          <details><summary>完整来源信息</summary><pre>{{ JSON.stringify(row.metadata, null, 2) }}</pre></details>
        </div>
      </article>
      <p v-if="result.context.items.length" class="git-muted">上下文包含 {{ result.context.items.length }} 条证据<span v-if="result.context.truncated">，达到长度上限</span>。</p>
    </div>
  </section>
  <section v-if="store.loading.evidence || store.errors.evidence || data.evidence"
    aria-label="来源位置" class="panel git-workspace knowledge-panel">
    <h2>来源位置</h2>
    <p v-if="store.loading.evidence" role="status">正在读取证据…</p>
    <p v-else-if="store.errors.evidence" class="git-error" role="alert">{{ store.errors.evidence }}</p>
    <template v-else-if="data.evidence">
      <p><code>{{ data.evidence.metadata.source_path }} · L{{ data.evidence.metadata.start_line }}–{{ data.evidence.metadata.end_line }}</code></p>
      <p><code>{{ data.evidence.metadata.commit_sha }}</code></p>
      <p v-if="data.evidence.metadata.page">PDF 页码 {{ data.evidence.metadata.page }}</p>
      <pre>{{ data.evidence.content }}</pre>
    </template>
  </section>
</template>
