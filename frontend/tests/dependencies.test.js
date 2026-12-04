// @vitest-environment jsdom
import { createPinia, setActivePinia } from 'pinia'
import { createApp, h, nextTick, ref } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'
import { beforeEach, expect, it, vi } from 'vitest'
import * as api from '../src/api/dependencies.js'
import { getStructureAnalyses } from '../src/api/structures.js'
import DependencyEntry from '../src/components/dependency/DependencyEntry.vue'
import ImpactSummary from '../src/components/dependency/ImpactSummary.vue'
import { useDependenciesStore } from '../src/stores/dependencies.js'
import { expression } from '../src/utils/dependency.js'

vi.mock('../src/api/dependencies.js')
vi.mock('../src/api/structures.js')
beforeEach(() => {
  vi.resetAllMocks()
  setActivePinia(createPinia())
  for (const method of ['getCircularDependencies', 'getChangeImpact', 'getImpactHistory', 'getDependencyNodes']) {
    api[method].mockResolvedValue({ items: [] })
  }
})

it('keeps the explicit structure when the old comparison request completes', async () => {
  let completeList
  getStructureAnalyses.mockImplementation(() => new Promise((resolve) => { completeList = resolve }))
  api.getComparisonDependencies.mockResolvedValue({ items: [] })
  api.getStructureDependencies.mockResolvedValue({ items: [] })
  api.createDependencyAnalysis.mockResolvedValue(undefined)
  const structure = ref()
  const router = createRouter({ history: createMemoryHistory(), routes: [] })
  const host = document.createElement('div')
  const app = createApp({ render: () => h(DependencyEntry, {
    comparisonId: 1, structureId: structure.value,
  }) }).use(createPinia()).use(router)
  app.mount(host)
  try {
    structure.value = 22
    await nextTick()
    completeList({ items: [{ id: 11, status: 'completed' }] })
    await vi.waitFor(() => expect(getStructureAnalyses.mock.calls[0][2].signal.aborted).toBe(true))
    await nextTick()
    host.querySelector('button').click()
    expect(api.createDependencyAnalysis).toHaveBeenCalledWith(22, expect.any(Object))
  } finally {
    app.unmount()
  }
})

it('keeps the current graph when an earlier response completes out of order', async () => {
  api.getDependencyAnalysis.mockImplementation(async (id) => ({ id, analysis_options: {}, graph_statistics: { sides: {} } }))
  let resolveOld
  api.getDependencyGraph.mockImplementation((id) =>
    id === 3 ? new Promise((resolve) => { resolveOld = resolve })
      : Promise.resolve({ nodes: [{ node_key: 'new' }], edges: [{ id: 8 }], total_nodes: 200, truncated: true }))
  const store = useDependenciesStore()
  const old = store.open(3)
  await vi.waitFor(() => expect(resolveOld).toBeTypeOf('function'))
  await store.open(4)
  resolveOld({ nodes: [{ node_key: 'stale' }], edges: [] })
  await old
  expect(api.getDependencyGraph.mock.calls[0][2].signal.aborted).toBe(true)
  expect(store.graphNodes).toEqual([{ node_key: 'new' }])
  expect(store.graphEdges).toEqual([{ id: 8 }])
  expect(store.data.graph.truncated).toBe(true)
  store.filters.node_type = 'method'
  store.filters.edge_type = 'CALL'
  await store.loadGraph(2)
  expect(api.getDependencyGraph.mock.lastCall[1]).toMatchObject({ page: 2, page_size: 40, node_type: 'method', edge_type: 'CALL' })
})

it('handles a graph error and prevents duplicate submissions', async () => {
  api.getDependencyAnalysis.mockResolvedValue({ id: 3, analysis_options: {}, graph_statistics: { sides: {} } })
  api.getDependencyGraph.mockRejectedValueOnce(new Error('offline')).mockResolvedValue({ nodes: [], edges: [] })
  const store = useDependenciesStore()
  await store.open(3)
  expect(store.errors.graph).toBeTruthy()
  await store.loadGraph()
  expect(store.errors.graph).toBe('')
  api.createDependencyAnalysis.mockRejectedValueOnce(new Error('retry')).mockResolvedValue({ id: 7 })
  const creation = store.create(1, {})
  expect(await store.create(1, {})).toBeUndefined()
  await expect(creation).rejects.toThrow('retry')
  expect(await store.create(1, {})).toEqual({ id: 7 })
  expect(api.createDependencyAnalysis).toHaveBeenCalledTimes(2)
})

it('renders categories and evidence literally', () => {
  const element = document.createElement('div')
  const harmful = '<img src=x onerror=alert(1)>'
  const edge = { edge_type: 'CALL', source_file: 'sample.py', line_number: 14,
    evidence: { callee_expression: harmful }, resolution_status: 'candidate' }
  const app = createApp(ImpactSummary, { unknown: 3, result: { counts: { candidate: 1 }, items: [{
    node: { node_key: 'k', qualified_name: 'caller', node_type: 'function', file_path: 'sample.py' },
    impact_type: 'candidate', impact_depth: 1, path_names: ['caller', 'callee'],
    evidence: [edge], relation_types: ['CALL'],
  }] } })
  app.mount(element)
  try {
    expect(element.textContent).toContain('候选影响')
    expect(element.textContent).toContain('无法确定')
    expect(element.textContent).toContain('caller → callee')
    expect(element.textContent).toContain(harmful)
    expect(element.querySelector('img')).toBeNull()
    expect(expression({ edge_type: 'IMPORT', evidence: { import_type: 'from', relative_level: 2,
      module: 'pkg', imported_name: 'function', alias: 'fn' } })).toBe('from ..pkg import function as fn')
  } finally {
    app.unmount()
  }
})
