<script setup>
import { ElButton } from 'element-plus'
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import PageHeader from '../../components/common/PageHeader.vue'
import { useLLMStore } from '../../stores/llm.js'
import { localDate } from '../../utils/project.js'

const store = useLLMStore()
const data = store.data
const tab = ref('playground')
const form = reactive({ text: '', model: '', mode: 'chat', prompt: '', version: '', output: 'CodeExplanation',
  method: 'json_mode', project: '', comparison: '', structure: '', dependency: '', knowledge: '',
  commit: '', consent: false, embeddingConsent: false, context: false, tools: [] })
const previewText = ref('')
const previewVersion = ref('')
const statusFilter = ref('')
const history = ref([])
const tabs = { playground: '模型试验台', prompts: '提示模板', calls: '调用历史' }
const schemas = ['CodeExplanation', 'ChangeSummary', 'EvidenceBasedAnswer', 'ToolSelectionResult']
const scopeFields = { project: ['project_id', '项目 ID'], comparison: ['comparison_id', 'Git 比较 ID'],
  structure: ['structure_analysis_id', '结构分析 ID'], dependency: ['dependency_analysis_id', '依赖分析 ID'],
  knowledge: ['knowledge_base_id', '知识库 ID'], commit: ['commit_sha', '完整提交 SHA'] }
const selectedPrompt = computed(() => data.versions?.items.find((item) => item.version === Number(form.version))
  || data.versions?.items[0])
const needsScope = computed(() => form.tools.length > 0 || form.context)
const formatted = (value) => JSON.stringify(value, null, 2)
onMounted(() => store.initialize())
onBeforeUnmount(() => store.stop())
watch(() => data.models, (value) => { form.model = value?.items[0]?.model || '' })
watch(() => form.prompt, (id) => { form.version = ''; if (id) store.versions(id) })
watch(tab, (value) => { if (value === 'calls') store.history(1, statusFilter.value) })

async function send() {
  if (!form.text.trim() || store.busy) return
  const text = form.text.trim()
  const scope = Object.fromEntries(Object.entries(scopeFields).flatMap(([field, [key]]) =>
    form[field] ? [[key, field === 'commit' ? form[field].trim() : Number(form[field])]] : []))
  const body = { text, model: form.model, history: history.value,
    prompt_id: form.prompt || undefined, prompt_version: form.version ? Number(form.version) : undefined,
    scope: form.project ? scope : undefined, include_context: form.context, tools: [...form.tools],
    allow_external_context: form.consent, allow_external_embedding: form.embeddingConsent,
    request_id: globalThis.crypto.randomUUID() }
  if (form.mode === 'structured') {
    body.output_schema = form.output
    body.method = form.method
    body.tools = []
  }
  const result = await store.submit(form.mode, body)
  if (result?.content && !needsScope.value) history.value = [
    ...history.value.slice(-6), { role: 'user', content: text }, { role: 'assistant', content: result.content },
  ]
}
</script>

<template>
  <PageHeader title="模型试验台" description="验证已配置模型的回复、结构化输出和历史证据工具。" />
  <nav class="dependency-tabs" aria-label="模型工作区">
    <button v-for="(label, key) in tabs" :key="key" type="button" :aria-current="tab === key ? 'page' : undefined" @click="tab = key">{{ label }}</button>
  </nav>
  <div v-if="tab === 'playground'" class="llm-layout">
    <section class="panel git-workspace llm-panel" aria-label="模型请求">
      <h2>请求</h2>
      <form @submit.prevent="send">
        <div class="dependency-tools">
          <label class="dependency-field">对话模型<select v-model="form.model" aria-label="对话模型" required>
            <option value="">选择模型</option><option v-for="row in data.models?.items" :key="row.model" :value="row.model">{{ row.model }}</option>
          </select></label>
          <label class="dependency-field">调用模式<select v-model="form.mode" aria-label="调用模式">
            <option value="chat">普通对话</option><option value="stream">流式对话</option>
            <option value="structured">结构化输出</option><option value="tools">只读工具调用</option>
          </select></label>
          <label class="dependency-field">提示模板<select v-model="form.prompt" aria-label="提示模板">
            <option value="">默认提示</option><option v-for="item in data.prompts?.items" :key="item.prompt_id" :value="item.prompt_id">{{ item.name }}</option>
          </select></label>
          <label v-if="form.prompt" class="dependency-field">模板版本<select v-model="form.version" aria-label="模板版本">
            <option value="">最新版本</option><option v-for="item in data.versions?.items" :key="item.version" :value="item.version">v{{ item.version }}</option>
          </select></label>
        </div>
        <div v-if="form.mode === 'structured'" class="dependency-tools">
          <label class="dependency-field">输出 Schema<select v-model="form.output" aria-label="输出 Schema">
            <option v-for="schema in schemas" :key="schema">{{ schema }}</option>
          </select></label>
          <label class="dependency-field">输出模式<select v-model="form.method" aria-label="输出模式">
            <option value="json_mode">JSON Mode</option><option value="function_calling">结构化工具</option>
          </select></label>
        </div>
        <label class="knowledge-field">问题<textarea v-model="form.text" rows="5" maxlength="20000" required placeholder="例如：Python AST 可以用来做什么？"></textarea></label>
        <details class="llm-details">
          <summary>项目范围和只读工具</summary>
          <div class="dependency-tools">
            <label v-for="([,label], key) in scopeFields" :key="key" class="dependency-field">{{ label }}
              <input v-model="form[key]" :aria-label="label" :type="key === 'commit' ? 'text' : 'number'" min="1">
            </label>
          </div>
          <label><input v-model="form.context" type="checkbox">附加所选项目的历史分析上下文</label>
          <p v-if="form.mode === 'tools' || form.mode === 'stream'" class="llm-checks">
            <label v-for="tool in data.tools?.items" :key="tool.name"><input v-model="form.tools" type="checkbox" :value="tool.name" :disabled="!tool.enabled"> {{ tool.name }}</label>
          </p>
          <label class="llm-consent"><input v-model="form.consent" type="checkbox">授权向对话模型发送所选项目范围内的证据</label>
          <label class="llm-consent"><input v-model="form.embeddingConsent" type="checkbox">如知识库使用外部 Embedding，授权发送本次问题</label>
        </details>
        <details v-if="selectedPrompt" class="llm-details"><summary>查看系统提示</summary><pre>{{ selectedPrompt.system_template }}</pre></details>
        <div class="dependency-tools">
          <ElButton type="primary" native-type="submit" :loading="store.busy"
            :disabled="!form.model || (needsScope && (!form.project || !form.consent))">发送请求</ElButton>
          <ElButton :disabled="!store.busy" @click="store.stop()">停止生成</ElButton>
          <ElButton text :disabled="!history.length || store.busy" @click="history = []">清空对话历史</ElButton>
        </div>
      </form>
      <p v-if="store.actionError" class="git-error" role="alert">{{ store.actionError }}</p>
      <p v-if="store.stopped" role="status">已停止接收。</p>
    </section>
    <aside class="panel git-workspace llm-panel" aria-label="模型状态">
      <h2>模型状态</h2>
      <p v-if="store.loading.health" role="status">正在检查…</p>
      <template v-if="data.health">
        <p><code>{{ data.health.model || '未配置模型' }}</code></p>
        <p role="status">{{ data.health.status === 'ready' ? (data.health.probed ? '连接正常' : '配置就绪') : data.health.message }}</p>
      </template>
      <ElButton size="small" @click="store.health(true)">检测连接</ElButton>
      <h3>本次用量</h3>
      <dl class="llm-usage"><dt>输入</dt><dd>{{ store.result?.usage?.input_tokens ?? '—' }}</dd>
        <dt>输出</dt><dd>{{ store.result?.usage?.output_tokens ?? '—' }}</dd>
        <dt>耗时</dt><dd>{{ store.result ? `${store.result.latency_ms} ms` : '—' }}</dd>
        <dt>估算费用</dt><dd>{{ store.result?.estimated_cost ?? '—' }}</dd></dl>
    </aside>
    <section class="panel git-workspace llm-panel llm-response" aria-label="模型响应">
      <h2>响应</h2>
      <p v-if="!store.reply && !store.result" class="git-muted">{{ store.busy ? '等待模型返回…' : '发送请求后查看结果。' }}</p>
      <pre v-if="store.reply" class="llm-output">{{ store.reply }}</pre>
      <pre v-if="store.result?.structured_data" class="llm-output">{{ formatted(store.result.structured_data) }}</pre>
      <p v-if="store.result" class="git-muted">请求 <code>{{ store.result.request_id }}</code></p>
      <ol v-if="store.trail.length" class="llm-trail" aria-label="工具调用记录">
        <li v-for="item in store.trail" :key="item.id"><code>{{ item.name }}</code> ·
          {{ item.status === 'completed' ? '已返回证据' : '失败' }} · {{ item.duration_ms }} ms <span>{{ item.code }}</span>
          <details v-if="item.evidence_preview"><summary>证据预览</summary><pre class="llm-output">{{ item.evidence_preview }}</pre></details>
        </li>
      </ol>
    </section>
  </div>
  <section v-else-if="tab === 'prompts'" class="panel git-workspace llm-panel" aria-label="提示模板管理">
    <h2>提示模板</h2>
    <div class="dependency-tools">
      <label class="dependency-field">模板<select v-model="form.prompt" aria-label="模板">
        <option value="">选择模板</option><option v-for="item in data.prompts?.items" :value="item.prompt_id" :key="item.prompt_id">{{ item.name }}</option>
      </select></label>
      <label v-if="form.prompt" class="dependency-field">版本<select v-model="previewVersion" aria-label="预览版本">
        <option value="">最新版本</option><option v-for="item in data.versions?.items" :key="item.version" :value="item.version">v{{ item.version }}</option>
      </select></label>
    </div>
    <ul v-if="data.versions?.items.length" class="git-commits"><li v-for="item in data.versions.items" :key="item.version">
      <strong>v{{ item.version }}</strong> {{ item.description }} <code>{{ item.content_hash.slice(0,12) }}</code>
    </li></ul>
    <form v-if="form.prompt" @submit.prevent="store.preview(form.prompt, { variables: { question: previewText }, version: previewVersion ? Number(previewVersion) : undefined })">
      <label class="knowledge-field">变量 question<input v-model="previewText" required maxlength="2000"></label>
      <ElButton type="primary" native-type="submit">校验并预览</ElButton>
    </form>
    <p v-if="store.errors.preview" class="git-error" role="alert">{{ store.errors.preview }}</p>
    <pre v-if="data.preview" class="llm-output">{{ formatted(data.preview.messages) }}</pre>
  </section>
  <section v-else class="panel git-workspace llm-panel" aria-label="模型调用历史">
    <h2>调用历史</h2>
    <form class="dependency-tools" @submit.prevent="store.history(1, statusFilter)">
      <label class="dependency-field">调用状态<select v-model="statusFilter" aria-label="调用状态">
        <option value="">全部</option><option value="completed">已完成</option><option value="failed">失败</option>
        <option value="cancelled">已取消</option><option value="running">运行中</option>
      </select></label>
      <ElButton native-type="submit">刷新历史</ElButton>
    </form>
    <p v-if="data.usage" class="git-muted">{{ data.usage.calls }} 条记录 · {{ data.usage.total_tokens ?? '—' }} Token</p>
    <p v-if="store.errors.calls" class="git-error" role="alert">{{ store.errors.calls }}</p>
    <p v-else-if="store.loading.calls" role="status">正在读取记录…</p>
    <p v-else-if="!data.calls?.items.length" class="git-muted">暂无调用记录。</p>
    <ul v-else class="git-commits"><li v-for="row in data.calls.items" :key="row.id">
      <button type="button" class="dependency-link" @click="store.detail(row.id)">{{ row.model }} #{{ row.id }}</button>
      <span>{{ row.status }} · {{ row.total_tokens ?? '—' }} Token · {{ row.latency_ms ?? '—' }} ms · {{ row.tool_count }} 工具</span>
      <span v-if="row.prompt_id">{{ row.prompt_id }} v{{ row.prompt_version }}</span><time>{{ localDate(row.created_at) }}</time>
    </li></ul>
    <div v-if="data.calls && data.calls.total > data.calls.page_size" class="git-pagination">
      <ElButton :disabled="data.calls.page === 1" @click="store.history(data.calls.page - 1, statusFilter)">上一页</ElButton>
      <ElButton :disabled="data.calls.page * data.calls.page_size >= data.calls.total" @click="store.history(data.calls.page + 1, statusFilter)">下一页</ElButton>
    </div>
    <p v-if="store.errors.call" role="alert" class="git-error">{{ store.errors.call }}</p>
    <pre v-if="data.call" class="llm-output">{{ formatted(data.call) }}</pre>
  </section>
</template>
