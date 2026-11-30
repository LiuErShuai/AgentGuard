// @vitest-environment jsdom
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { createApp, h } from 'vue'
import * as changes from '../src/api/changes.js'
import * as commits from '../src/api/commits.js'
import DiffViewer from '../src/components/diff/DiffViewer.vue'
import { useChangesStore } from '../src/stores/changes.js'
import { useCommitsStore } from '../src/stores/commits.js'
import { RequestError } from '../src/utils/error.js'

vi.mock('../src/api/changes.js', () => ({
  createComparison: vi.fn(), getComparisons: vi.fn(), getComparison: vi.fn(),
  getChangedFiles: vi.fn(), getChangedFileDetail: vi.fn(),
}))
vi.mock('../src/api/commits.js', () => ({
  getBranches: vi.fn(), getCommitDetail: vi.fn(), getCommits: vi.fn(),
}))

let app
beforeEach(() => { vi.resetAllMocks(); setActivePinia(createPinia()) })
afterEach(() => { app?.unmount(); app = null; document.body.replaceChildren() })

it('loads branches, a filtered commit page and detail, then clears the previous project', async () => {
  const store = useCommitsStore()
  commits.getBranches.mockResolvedValue({ items: [{ name: 'main' }], head_sha: 'a' })
  commits.getCommits.mockResolvedValue({ items: [], page: 2, has_more: false, total: null })
  commits.getCommitDetail.mockResolvedValue({ sha: 'b', parent_shas: ['a', 'c'], is_merge: true })
  await store.loadBranches(1)
  await store.loadCommits(1, { page: 2, keyword: 'text', author: 'author' })
  await store.loadDetail(1, 'b')
  expect(store.branches.items[0].name).toBe('main')
  expect(commits.getCommits.mock.calls[0][1]).toMatchObject({ page: 2, keyword: 'text' })
  expect(store.currentCommit.parent_shas).toEqual(['a', 'c'])
  await store.open(null)
  expect(store.branches).toBeNull()
  expect(store.currentCommit).toBeNull()
})

it('ignores old history requests that resolve after a newer query', async () => {
  let complete
  commits.getCommits.mockReturnValueOnce(new Promise((resolve) => { complete = resolve }))
    .mockResolvedValueOnce({ items: [], total: 0, resolved_ref_sha: null })
  const store = useCommitsStore()
  const old = store.loadCommits(1, { ref: 'old' })
  await store.loadCommits(1, { ref: 'new' })
  complete({ items: [{ sha: 'old' }] })
  await old
  expect(commits.getCommits.mock.calls[0][2].signal.aborted).toBe(true)
  expect(store.commits).toMatchObject({ items: [], total: 0, resolved_ref_sha: null })
})

it('guards duplicate comparisons and releases the guard after a failure', async () => {
  const store = useChangesStore()
  const payload = { compare_mode: 'parent', target_commit: 'b', parent_index: 1 }
  changes.createComparison.mockResolvedValueOnce({ comparison_id: 7 })
  const pending = store.create(1, payload)
  expect(await store.create(1, payload)).toBeNull()
  expect(await pending).toEqual({ comparison_id: 7 })
  expect(changes.createComparison).toHaveBeenCalledTimes(1)
  changes.createComparison.mockRejectedValueOnce(new RequestError('Git 超时'))
  await expect(store.create(1, { compare_mode: 'custom', base_commit: 'b', target_commit: 'a' }))
    .rejects.toThrow('Git 超时')
  expect(store.comparing).toBe(false)
})

it('loads statistics, metadata filters and file patches independently', async () => {
  const store = useChangesStore()
  changes.getComparisons.mockResolvedValue({ items: [], total: 0 })
  changes.getComparison.mockResolvedValue({ comparison_id: 8, statistics: { total_files: 1 } })
  changes.getChangedFiles.mockResolvedValue({ items: [{ id: 2 }], total: 1 })
  changes.getChangedFileDetail.mockResolvedValue({ id: 2, hunks: [] })
  await store.history({ project_id: 2 })
  await store.open(8)
  await store.loadFiles(8, { change_type: 'added', is_binary: false })
  expect(store.fileDiff).toBeNull()
  await store.loadFile(8, 2)
  expect(store.fileDiff).toMatchObject({ id: 2 })
  expect(store.currentComparison.statistics.total_files).toBe(1)
  expect(changes.getChangedFiles.mock.calls[0][1]).toEqual({ change_type: 'added', is_binary: false })
})

it('renders source as literal text, maintains both line numbers and shows truncation', () => {
  const host = document.body.appendChild(document.createElement('div'))
  const code = '<img src=x onerror=alert(1)>'
  app = createApp({ render: () => h(DiffViewer, { file: {
    id: 1, new_path: '中文.py', old_path: '中文.py', change_type: 'modified', similarity: null,
    warnings: [], truncated: true, hunks: [{ header: '@@ -9 +9 @@', lines: [
      { type: 'context', old_line_number: 9, new_line_number: 9, content: '同一行' },
      { type: 'addition', old_line_number: null, new_line_number: 10, content: code },
    ] }],
  } }) })
  app.mount(host)
  expect(host.querySelector('img')).toBeNull()
  expect(host.querySelector('.diff-addition code').textContent).toBe(code)
  expect([...host.querySelectorAll('.diff-number')].map((el) => el.textContent)).toEqual(['9', '9', '', '10'])
  expect(host.textContent).toContain('Patch 已截断')
})

it('uses a binary notice without manufacturing textual hunks', () => {
  const host = document.body.appendChild(document.createElement('div'))
  app = createApp({ render: () => h(DiffViewer, { file: {
    id: 2, new_path: 'binary.dat', change_type: 'modified', is_binary: true,
    similarity: null, warnings: [], hunks: [],
  } }) })
  app.mount(host)
  expect(host.textContent).toContain('二进制文件没有文本差异')
  expect(host.querySelector('.diff-line')).toBeNull()
})
