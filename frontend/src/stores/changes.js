import { defineStore } from 'pinia'
import { ref } from 'vue'
import * as api from '../api/changes.js'
import { latestRequests } from '../utils/latest.js'

export const useChangesStore = defineStore('changes', () => {
  const compareMode = ref('parent')
  const currentComparison = ref(null)
  const changedFiles = ref(null)
  const fileDiff = ref(null)
  const comparisonHistory = ref(null)
  const comparing = ref(false)
  const requests = latestRequests()

  function open(id) {
    requests.cancel('files')
    requests.cancel('file')
    currentComparison.value = changedFiles.value = fileDiff.value = null
    return requests.run('comparison', (options) => api.getComparison(id, options),
      (value) => { currentComparison.value = value })
  }
  function loadFiles(id, params) {
    return requests.run('files', (options) => api.getChangedFiles(id, params, options),
      (value) => { changedFiles.value = value })
  }
  function loadFile(id, fileId) {
    fileDiff.value = null
    return requests.run('file', (options) => api.getChangedFileDetail(id, fileId, options),
      (value) => { fileDiff.value = value })
  }
  function history(params) {
    return requests.run('history', (options) => api.getComparisons(params, options),
      (value) => { comparisonHistory.value = value })
  }
  async function create(project, payload) {
    if (comparing.value) return null
    comparing.value = true
    try { return await api.createComparison(project, payload) }
    finally { comparing.value = false }
  }
  return { compareMode, currentComparison, changedFiles, fileDiff, comparisonHistory, comparing,
    loading: requests.loading, errors: requests.errors, open, loadFiles, loadFile, history, create }
})
