// @vitest-environment jsdom
import { createPinia, setActivePinia } from 'pinia'
import { createApp } from 'vue'
import { beforeEach, expect, it, vi } from 'vitest'
import * as api from '../src/api/knowledge.js'
import IndexingProgress from '../src/components/knowledge/IndexingProgress.vue'
import KnowledgeSearch from '../src/components/knowledge/KnowledgeSearch.vue'
import { useKnowledgeStore } from '../src/stores/knowledge.js'

vi.mock('../src/api/knowledge.js')
let pinia
beforeEach(() => {
  vi.resetAllMocks()
  pinia = createPinia()
  setActivePinia(pinia)
  api.getKnowledge.mockImplementation(async (id) => ({ id }))
  api.getKnowledgeStats.mockResolvedValue({ commits: [] })
  api.getDocuments.mockResolvedValue({ items: [] })
  api.getJobs.mockResolvedValue({ items: [] })
})

it('indexes once and refreshes from actual terminal job data', async () => {
  const store = useKnowledgeStore()
  await store.open(9)
  api.startIndex.mockResolvedValue({ id: 12, status: 'pending' })
  const job = store.start({ commit_sha: 'a'.repeat(40) }, true)
  expect(await store.start({}, false)).toBeNull()
  expect(await job).toEqual({ id: 12, status: 'pending' })
  expect(api.startIndex).toHaveBeenCalledOnce()
  expect(api.startIndex.mock.lastCall[2]).toBe(true)
  api.getJob.mockResolvedValue({ id: 12, status: 'partial', progress: 100 })
  await store.monitor(12)
  expect(store.data.job).toMatchObject({ status: 'partial', progress: 100 })
  expect(api.getDocuments).toHaveBeenCalledTimes(2)
})

it('rejects stale search responses on knowledge base change and shows API errors', async () => {
  const store = useKnowledgeStore()
  await store.open(7)
  let resolveEarlier
  api.searchKnowledge.mockImplementationOnce(() => new Promise((resolve) => { resolveEarlier = resolve }))
    .mockRejectedValueOnce(new Error('offline'))
  const old = store.search({ query: 'old' })
  await store.open(8)
  await store.search({ query: 'new' })
  resolveEarlier({ query: 'old', results: [] })
  await old
  expect(api.searchKnowledge.mock.calls[0][2].signal.aborted).toBe(true)
  expect(store.data.search).toBeUndefined()
  expect(store.errors.search).toBeTruthy()
})

it('displays snippets as literal untrusted evidence', () => {
  const store = useKnowledgeStore()
  const literal = '<img src=x onerror=alert(1)>'
  store.data.search = {
    total: 1, commit_sha: 'a'.repeat(40), warnings: [],
    results: [{ evidence_id: 'example', file_path: 'readme.md', content: literal, metadata: {},
      start_line: 1, end_line: 2, score: 0.8, similarity: 0.7 }],
    context: { items: [], truncated: false },
  }
  const element = document.createElement('div')
  const app = createApp(KnowledgeSearch)
  app.use(pinia)
  app.mount(element)
  try {
    expect(element.textContent).toContain(literal)
    expect(element.querySelector('img')).toBeNull()
    expect(element.textContent).toContain('readme.md · L1–2')
  } finally {
    app.unmount()
  }
})

it.each([
  ['completed', '已完成', { path: '__init__.py', reason: '空白文本，无需索引。', code: 'EMPTY_DOCUMENT' }],
  ['partial', '部分完成', { path: 'bad.pdf', reason: 'PDF 文件格式无效。' }],
  ['failed', '失败', { path: 'order.py', reason: 'ChromaDB 无法写入向量或元数据。' }],
])('renders the indexing state %s and its file detail', (status, label, issue) => {
  const element = document.createElement('div')
  const app = createApp(IndexingProgress, {
    job: { status, progress: 100, commit_sha: 'a'.repeat(40), issues: [issue] },
  })
  app.mount(element)
  try {
    expect(element.querySelector('[role=status]').textContent).toBe(label)
    expect(element.querySelector('details').textContent).toContain(issue.reason)
    expect(element.textContent.includes('正常跳过')).toBe(status === 'completed')
  } finally {
    app.unmount()
  }
})
