import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import * as api from '../api/structures.js'
import { latestRequests } from '../utils/latest.js'

export const useStructuresStore = defineStore('structures', () => {
  const currentComparison = ref(null)
  const currentAnalysis = ref(null)
  const analyzedFiles = ref(null)
  const selectedFile = ref(null)
  const symbols = ref(null)
  const symbolChanges = ref(null)
  const selectedSymbolChange = ref(null)
  const imports = ref(null)
  const calls = ref(null)
  const recent = ref(null)
  const history = ref(null)
  const availability = ref(null)
  const creating = ref(false)
  const requests = latestRequests()

  function clearFile() {
    for (const key of ['changes', 'symbols', 'detail', 'imports', 'calls']) requests.cancel(key)
    symbols.value = symbolChanges.value = selectedSymbolChange.value = imports.value = calls.value = null
  }

  async function open(id) {
    requests.cancel('files')
    clearFile()
    currentAnalysis.value = analyzedFiles.value = selectedFile.value = null
    await requests.run('analysis', (options) => api.getStructureAnalysis(id, options),
      (value) => { currentAnalysis.value = value })
  }

  function files(id, params) {
    return requests.run('files', (options) => api.getAnalyzedFiles(id, params, options),
      (value) => { analyzedFiles.value = value })
  }

  function selectFile(file) {
    clearFile()
    selectedFile.value = file
  }

  function changes(id, params) {
    requests.cancel('detail')
    selectedSymbolChange.value = null
    return requests.run('changes', (options) => api.getSymbolChanges(id, params, options),
      (value) => { symbolChanges.value = value })
  }

  function loadSymbols(id, params) {
    return requests.run('symbols', (options) => api.getSymbols(id, params, options),
      (value) => { symbols.value = value })
  }

  function detail(id, change) {
    selectedSymbolChange.value = null
    return requests.run('detail', (options) => api.getSymbolChangeDetail(id, change, options),
      (value) => { selectedSymbolChange.value = value })
  }

  function references(id, kind, params) {
    const destination = kind === 'imports' ? imports : calls
    const load = kind === 'imports' ? api.getImports : api.getCalls
    return requests.run(kind, (options) => load(id, params, options), (value) => { destination.value = value })
  }

  function list(id, page = 1) {
    if (id !== currentComparison.value) {
      currentComparison.value = id
      availability.value = history.value = null
      requests.run('availability', (options) => api.getStructureAvailability(id, options),
        (value) => { availability.value = value })
    }
    return requests.run('history', (options) => api.getStructureAnalyses(id, { page, page_size: 10 }, options),
      (value) => { history.value = value })
  }

  function loadRecent() {
    return requests.run('recent', (options) => api.getStructureAnalyses(null, { page_size: 3 }, options),
      (value) => { recent.value = value })
  }

  async function create(id) {
    if (creating.value) return null
    creating.value = true
    try { return await api.createStructureAnalysis(id) }
    finally { creating.value = false }
  }

  return { currentComparison, currentAnalysis, analyzedFiles, selectedFile, symbols, symbolChanges,
    selectedSymbolChange, imports, calls, history, availability, recent, creating,
    statistics: computed(() => currentAnalysis.value?.statistics),
    warnings: computed(() => currentAnalysis.value?.warnings || []),
    loading: requests.loading, errors: requests.errors, open, files, selectFile,
    changes, loadSymbols, detail, references, list, loadRecent, create }
})
