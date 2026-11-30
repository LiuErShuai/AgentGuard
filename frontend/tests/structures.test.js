// @vitest-environment jsdom
import { createPinia, setActivePinia } from 'pinia'
import { createApp } from 'vue'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import * as api from '../src/api/structures.js'
import SignatureComparison from '../src/components/structure/SignatureComparison.vue'
import { useStructuresStore } from '../src/stores/structures.js'
import { structureTree } from '../src/utils/structure.js'

vi.mock('../src/api/structures.js')
beforeEach(() => {
  vi.resetAllMocks()
  setActivePinia(createPinia())
})

describe('structure analysis', () => {
  it('keeps the latest analysis and ignores a detail after the file changes', async () => {
    let resolveOld
    api.getStructureAnalysis.mockImplementationOnce(() => new Promise((resolve) => { resolveOld = resolve }))
      .mockResolvedValueOnce({ id: 2, statistics: { changed_symbols: 5 } })
    const store = useStructuresStore()
    const old = store.open(1)
    await store.open(2)
    resolveOld({ id: 1 })
    await old
    expect(api.getStructureAnalysis.mock.calls[0][1].signal.aborted).toBe(true)
    expect(store.currentAnalysis.id).toBe(2)
    expect(store.statistics.changed_symbols).toBe(5)

    let resolveDetail
    api.getSymbolChangeDetail.mockImplementation(() => new Promise((resolve) => { resolveDetail = resolve }))
    store.selectFile({ file_id: 7 })
    const detail = store.detail(2, 1)
    store.selectFile({ file_id: 8 })
    resolveDetail({ id: 1 })
    await detail
    expect(store.selectedSymbolChange).toBeNull()
    expect(api.getSymbolChangeDetail.mock.calls[0][2].signal.aborted).toBe(true)
  })

  it('blocks duplicate creation and clears loading after a failure', async () => {
    api.createStructureAnalysis.mockRejectedValueOnce(new Error('offline')).mockResolvedValueOnce({ id: 1 })
    const store = useStructuresStore()
    const creating = store.create(8)
    expect(store.creating).toBe(true)
    expect(await store.create(8)).toBeNull()
    await expect(creating).rejects.toThrow('offline')
    expect(store.creating).toBe(false)
    expect(await store.create(8)).toEqual({ id: 1 })
    expect(api.createStructureAnalysis).toHaveBeenCalledTimes(2)
  })

  it('places a deleted method under its old class and an added method under its new class', () => {
    function symbol(key, name, type, parent = null) {
      return { symbol_key: key, parent_symbol_key: parent, name, symbol_type: type }
    }
    const tree = structureTree([
      { id: 1, change_type: 'renamed', old_symbol: symbol('old', 'C', 'class'), new_symbol: symbol('new', 'C2', 'class') },
      { id: 2, change_type: 'deleted', old_symbol: symbol('old-f', 'f', 'method', 'old') },
      { id: 3, change_type: 'added', new_symbol: symbol('new-g', 'g', 'method', 'new') },
    ])
    expect(tree).toHaveLength(1)
    expect(tree[0].children.map(({ label, status }) => [label, status])).toEqual([['f', 'deleted'], ['g', 'added']])
  })

  it('renders signature deltas as literal text', () => {
    const host = document.createElement('div')
    const escaped = '<img src=x onerror=alert(1)>'
    const app = createApp(SignatureComparison, {
      before: { display: 'f(a=0, dropped=3)', returns: null },
      after: { display: `f(a: str='${escaped}', extra=1) -> str`, returns: 'str' },
      details: { signature_changed: true, added_parameters: [{ name: 'extra', default: null, kind: 'keyword_only' }],
        removed_parameters: [{ name: 'dropped' }], parameter_order_changed: true, returns_changed: true,
        modified_parameters: [{ name: 'a', fields: ['default', 'annotation'], old: { default: '0' },
          new: { default: escaped, annotation: 'str' } }] },
    })
    app.mount(host)
    try {
      for (const label of ['必填', '删除参数', '参数顺序变化', '返回注解', escaped]) {
        expect(host.textContent).toContain(label)
      }
      expect(host.querySelector('img')).toBeNull()
    } finally {
      app.unmount()
    }
  })
})
