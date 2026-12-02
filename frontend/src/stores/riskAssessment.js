import { defineStore } from 'pinia'
import { ref } from 'vue'
import * as api from '../api/riskAssessment.js'

export function selectableBaseline(current, previous) {
  return current?.project_id === previous.project_id &&
    current.commit_sha !== previous.commit_sha && previous.created_at <= current.created_at
}

export const useRiskAssessmentStore = defineStore('riskAssessment', () => {
  const selected = ref(null)
  const list = ref({ items: [], total: 0 })
  const history = ref(null)
  const graph = ref(null)
  const reports = ref([])
  const pending = ref(false)
  const error = ref('')
  let revision = 0
  let historyRevision = 0
  let listRevision = 0

  async function refresh(page = 1, project) {
    const version = ++listRevision
    const result = await api.getAssessments({ page, page_size: 20, project_id: project || undefined })
    if (version === listRevision) list.value = result
  }

  async function select(id) {
    const version = ++revision
    historyRevision += 1
    pending.value = true
    error.value = ''
    selected.value = null
    graph.value = null
    history.value = null
    reports.value = []
    try {
      const [detail, graphData, historyData, reportList] = await Promise.all([
        api.getAssessment(id), api.getRiskGraph(id), api.getRiskHistory(id), api.listReports(id),
      ])
      if (version !== revision) return
      selected.value = detail
      graph.value = graphData.graph
      history.value = historyData
      reports.value = reportList.items
    } catch (problem) {
      if (version === revision) error.value = problem.message
    } finally {
      if (version === revision) pending.value = false
    }
  }

  async function compare(previousId) {
    if (!selected.value) return
    const id = selected.value.id
    const version = ++historyRevision
    try {
      const result = await api.getRiskHistory(id, previousId)
      if (version === historyRevision && selected.value?.id === id) history.value = result
    } catch (problem) {
      if (version === historyRevision) error.value = problem.message
    }
  }

  async function createReport() {
    if (!selected.value) return null
    const id = selected.value.id
    const report = await api.makeReport(id)
    if (selected.value?.id === id) reports.value = (await api.listReports(id)).items
    return report
  }

  return { selected, list, history, graph, reports, pending, error, select, refresh, compare, createReport }
})
