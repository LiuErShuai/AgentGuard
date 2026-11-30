import { defineStore } from 'pinia'
import { reactive, ref } from 'vue'
import * as api from '../api/knowledge.js'
import { latestRequests } from '../utils/latest.js'
import { normalizeError } from '../utils/error.js'

export const jobRunning = (job) => ['pending', 'running'].includes(job?.status)
export const documentLabels = { source_code: '源代码', documentation: '项目文档', config: '配置文档', analysis: '历史分析' }
export const jobLabels = { pending: '等待开始', running: '索引中', completed: '已完成',
  partial: '部分完成', failed: '失败', cancelled: '已取消' }

export const useKnowledgeStore = defineStore('knowledge', () => {
  const { run, cancel, loading, errors } = latestRequests()
  const data = reactive({})
  const actionError = ref('')
  const busy = ref(false)
  const read = (key, operation) => run(key, operation, (value) => { data[key] = value })

  function clear(...keys) {
    for (const key of keys) { cancel(key); delete data[key] }
  }

  async function open(id) {
    clear('base', 'stats', 'docs', 'jobs', 'job', 'search', 'evidence', 'document')
    actionError.value = ''
    await read('base', (options) => api.getKnowledge(id, options))
    if (String(data.base?.id) !== String(id)) return
    await Promise.all([stats(), documents(), history()])
    if (String(data.base?.id) === String(id) && !data.job && data.jobs?.items.length) data.job = data.jobs.items[0]
  }

  function list(params) { return read('bases', (options) => api.listKnowledge(params, options)) }
  function stats(sha) {
    return read('stats', (options) => api.getKnowledgeStats(data.base.id, { commit_sha: sha || undefined }, options))
  }
  function documents(params) {
    return read('docs', (options) => api.getDocuments(data.base.id, params, options))
  }
  function document(id) {
    clear('document')
    return read('document', (options) => api.getDocument(data.base.id, id, options))
  }
  function history(page = 1) {
    return read('jobs', (options) => api.getJobs(data.base.id, { page, page_size: 8 }, options))
  }
  function monitor(jobId) {
    const id = data.base.id
    return read('job', (options) => api.getJob(jobId, options)).then(async () => {
      if (data.base?.id !== id || loading.job || errors.job || data.job?.id !== jobId || jobRunning(data.job)) return
      await read('base', (options) => api.getKnowledge(id, options))
      if (data.base?.id === id) await Promise.all([stats(), documents(), history()])
    })
  }
  function search(body) {
    clear('search', 'evidence')
    return read('search', (options) => api.searchKnowledge(data.base.id, body, options))
  }
  function evidence(row) {
    clear('evidence')
    return read('evidence', (options) => api.getEvidence(data.base.id, row.document_id, row.evidence_id, options))
  }
  async function mutate(action) {
    if (busy.value) return null
    busy.value = true
    actionError.value = ''
    try { return await action() ?? true }
    catch (error) { actionError.value = normalizeError(error).message; return null }
    finally { busy.value = false }
  }
  const create = (payload) => mutate(() => api.createKnowledge(payload))
  const update = (id, payload) => mutate(async () => { data.base = await api.updateKnowledge(id, payload); return data.base })
  const remove = (id) => mutate(() => api.deleteKnowledge(id))
  function start(body, rebuild) {
    const id = data.base.id
    return mutate(async () => {
      const result = await api.startIndex(id, body, rebuild)
      if (data.base?.id === id) data.job = result
      return result
    })
  }
  function cancelCurrent() {
    const id = data.job.id
    return mutate(async () => { data.job = await api.cancelJob(id); return data.job })
  }
  function retry(consent) {
    return mutate(async () => { data.job = await api.retryJob(data.job.id, consent); return data.job })
  }
  function removeDocument(doc, filters) {
    const id = data.base.id
    return mutate(async () => {
      await api.deleteDocument(id, doc)
      if (data.base?.id === id) await Promise.all([documents(filters), stats(filters?.commit_sha)])
    })
  }
  return { data, loading, errors, actionError, busy, open, list, stats, documents, document, history, monitor,
    search, evidence, create, update, remove, start, cancelCurrent, retry, removeDocument }
})
