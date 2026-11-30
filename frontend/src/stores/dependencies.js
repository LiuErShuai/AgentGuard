import { defineStore } from 'pinia'
import { computed, reactive, ref } from 'vue'
import * as api from '../api/dependencies.js'
import { latestRequests } from '../utils/latest.js'

const keys = ['analysis', 'graph', 'cycles', 'change', 'impact', 'history', 'paths', 'relations', 'nodes']
const initialFilters = () => ({ side: 'target', node_type: 'module', edge_type: '',
  resolution_status: '', file_path: '', node_key: '' })
const pageSize = 40

export const useDependenciesStore = defineStore('dependencies', () => {
  const requests = latestRequests()
  const data = reactive({})
  const filters = reactive(initialFilters())
  const selectedNode = ref(null)
  const selectedEdge = ref(null)
  const creating = ref(false)
  const current = computed(() => data.analysis)

  function reset(keysToReset) {
    for (const key of keysToReset) {
      requests.cancel(key)
      delete data[key]
    }
  }

  function read(key, callback) {
    return requests.run(key, callback, (value) => { data[key] = value })
  }

  async function open(id) {
    reset(keys)
    selectedNode.value = selectedEdge.value = null
    Object.assign(filters, initialFilters())
    await read('analysis', (options) => api.getDependencyAnalysis(id, options))
    if (String(current.value?.id) === String(id)) {
      filters.side = current.value.analysis_options?.default_side || 'target'
      await Promise.all([loadGraph(), loadCycles(), loadChange(), loadHistory(), loadNodes()])
    }
  }

  function graphParams(page = 1) {
    return { ...Object.fromEntries(Object.entries(filters).filter(([, value]) => value)),
      file_path: filters.file_path.trim() || undefined, page, page_size: pageSize }
  }

  function loadGraph(page = 1) {
    reset(['graph', 'relations'])
    selectedNode.value = selectedEdge.value = null
    return read('graph', (options) => api.getDependencyGraph(current.value.id, graphParams(page), options))
  }

  function sideChanged() {
    reset(['cycles', 'impact', 'paths', 'relations', 'nodes'])
    filters.node_key = ''
    return Promise.all([loadGraph(), loadCycles(), loadNodes()])
  }

  function loadNodes(page = 1, keyword = '') {
    return read('nodes', (options) => api.getDependencyNodes(current.value.id,
      { side: filters.side, page, page_size: 100, keyword: keyword || undefined }, options))
  }

  function loadCycles(page = 1) {
    return read('cycles', (options) => api.getCircularDependencies(current.value.id,
      { side: filters.side, page, page_size: 6 }, options))
  }

  function loadChange() {
    return read('change', (options) => api.getChangeImpact(current.value.id, options))
  }

  function loadHistory(page = 1) {
    return read('history', (options) => api.getImpactHistory(current.value.id, { page, page_size: 8 }, options))
  }

  function chooseNode(node) {
    reset(['relations'])
    selectedNode.value = node
    selectedEdge.value = null
  }

  function chooseEdge(edge) {
    reset(['relations'])
    selectedEdge.value = edge
    selectedNode.value = null
  }

  function neighbors(incoming, status = '', page = 1) {
    const action = incoming ? api.getDependents : api.getDirectDependencies
    reset(['relations'])
    return read('relations', (options) => action(current.value.id, selectedNode.value.node_key,
      { side: filters.side, edge_type: filters.edge_type || undefined,
        resolution_status: status || undefined, page, page_size: 10 }, options))
  }

  function paths(body) {
    reset(['paths'])
    return read('paths', (options) => api.findDependencyPath(current.value.id,
      { ...body, side: filters.side }, options))
  }

  function analyze(node, direct, depth, nodeType) {
    reset(['impact'])
    const action = direct ? api.analyzeDirectImpact : api.analyzeTransitiveImpact
    const id = current.value.id
    return read('impact', (options) => action(id, { node_key: node.node_key,
      side: filters.side, max_depth: depth, node_type: nodeType || undefined,
      relations: filters.edge_type ? [filters.edge_type] : undefined }, options))
      .then(() => { if (current.value?.id === id) loadHistory() })
  }

  function historyDetail(id) {
    reset(['impact'])
    return read('impact', (options) => api.getImpact(current.value.id, id, options))
  }

  async function create(id, body) {
    if (creating.value) return
    creating.value = true
    try {
      return await api.createDependencyAnalysis(id, body)
    } finally {
      creating.value = false
    }
  }

  return { data, current, filters, selectedNode, selectedEdge, creating,
    graphNodes: computed(() => data.graph?.nodes || []),
    graphEdges: computed(() => data.graph?.edges || []),
    statistics: computed(() => current.value?.graph_statistics.sides[filters.side]),
    loading: requests.loading, errors: requests.errors,
    open, loadGraph, sideChanged, loadNodes, loadCycles, loadHistory,
    chooseNode, chooseEdge, neighbors, paths, analyze, historyDetail, create }
})
