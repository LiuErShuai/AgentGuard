import { defineStore } from 'pinia'
import { ref } from 'vue'
import * as api from '../api/projects.js'
import { normalizeError } from '../utils/error.js'

export const useProjectsStore = defineStore('projects', () => {
  const projects = ref([])
  const currentProject = ref(null)
  const total = ref(0)
  const page = ref(1)
  const pageSize = ref(20)
  const keyword = ref('')
  const statusFilter = ref('')
  const sortBy = ref('created_at')
  const sortOrder = ref('desc')
  const loading = ref(false)
  const error = ref('')
  const detailLoading = ref(false)
  const detailError = ref(null)
  const mutating = ref(false)
  const statistics = ref(null)
  const statisticsLoading = ref(false)
  const statisticsError = ref('')
  let listRequest
  let detailRequest
  let statsRequest

  async function loadList() {
    listRequest?.abort()
    const controller = new AbortController()
    listRequest = controller
    loading.value = true
    error.value = ''
    const params = {
      page: page.value, page_size: pageSize.value,
      keyword: keyword.value.trim() || undefined, status: statusFilter.value || undefined,
      sort_by: sortBy.value, sort_order: sortOrder.value,
    }
    try {
      const options = { signal: controller.signal }
      let result = await api.getProjects(params, options)
      if (listRequest !== controller) return
      const lastPage = Math.max(1, Math.ceil(result.total / params.page_size))
      if (params.page > lastPage) {
        result = await api.getProjects({ ...params, page: lastPage }, options)
      }
      if (listRequest !== controller) return
      projects.value = result.items
      total.value = result.total
      page.value = result.page
    } catch (problem) {
      if (listRequest === controller) error.value = normalizeError(problem).message
    } finally {
      if (listRequest === controller) loading.value = false
    }
  }

  async function loadDetail(id) {
    detailRequest?.abort()
    const controller = new AbortController()
    detailRequest = controller
    currentProject.value = null
    detailError.value = null
    detailLoading.value = true
    try {
      const project = await api.getProject(id, { signal: controller.signal })
      if (detailRequest === controller) currentProject.value = project
    } catch (problem) {
      if (detailRequest === controller) detailError.value = normalizeError(problem)
    } finally {
      if (detailRequest === controller) detailLoading.value = false
    }
  }

  async function loadStatistics() {
    statsRequest?.abort()
    const controller = new AbortController()
    statsRequest = controller
    statisticsError.value = ''
    statisticsLoading.value = true
    try {
      const result = await api.getProjectStatistics({ signal: controller.signal })
      if (statsRequest === controller) statistics.value = result
    } catch (problem) {
      if (statsRequest === controller) {
        statistics.value = null
        statisticsError.value = normalizeError(problem).message
      }
    } finally {
      if (statsRequest === controller) statisticsLoading.value = false
    }
  }

  async function mutate(action, { updateStats = false, removedId, resetPage = false } = {}) {
    if (mutating.value) return
    mutating.value = true
    try {
      const result = await action()
      if (result?.id === currentProject.value?.id && result?.id) currentProject.value = result
      if (removedId && currentProject.value?.id === removedId) currentProject.value = null
      if (resetPage) page.value = 1
      await Promise.all([loadList(), updateStats ? loadStatistics() : null])
      return result
    } finally {
      mutating.value = false
    }
  }

  const create = (payload) => mutate(() => api.createProject(payload),
    { updateStats: true, resetPage: true })
  const update = (id, payload) => mutate(() => api.updateProject(id, payload))
  const remove = (id) => mutate(() => api.deleteProject(id), { updateStats: true, removedId: id })
  const refresh = (id) => mutate(() => api.refreshProject(id), { updateStats: true })

  return {
    projects, currentProject, total, page, pageSize, keyword, statusFilter, sortBy, sortOrder,
    loading, error, detailLoading, detailError, mutating, statistics, statisticsLoading,
    statisticsError, loadList, loadDetail, loadStatistics, create, update, remove, refresh,
  }
})
