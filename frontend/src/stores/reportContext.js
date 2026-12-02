import { defineStore } from 'pinia'
import { ref } from 'vue'

export const useReportContext = defineStore('reportContext', () => {
  const project = ref('')
  const projectName = ref('')
  const comparison = ref('')
  const base = ref('')
  const target = ref('')
  function select(value, name = '') {
    const id = numericContext(value)
    if (id !== project.value) {
      setComparison('')
      projectName.value = ''
    }
    project.value = id
    if (id && name) projectName.value = name
  }
  function setComparison(value, baseCommit = '', targetCommit = '') {
    comparison.value = numericContext(value)
    base.value = baseCommit || ''
    target.value = targetCommit || ''
  }
  function selectComparison(row) {
    select(row.project_id, row.project_name)
    setComparison(row.comparison_id, row.base_commit_sha, row.target_commit_sha)
  }
  function destination(path) {
    const query = project.value ? { project: project.value } : {}
    if (comparison.value && ['/agents', '/reports', '/testing', '/tasks'].includes(path)) {
      query.comparison = comparison.value
    }
    if (target.value && path === '/changes') {
      query.target = target.value
      if (base.value) Object.assign(query, { base: base.value, mode: 'custom' })
    }
    return { path, query }
  }
  return { project, projectName, comparison, base, target, select, setComparison, selectComparison, destination }
})

export function numericContext(value) {
  return /^[1-9]\d{0,15}$/.test(String(value)) ? String(value) : ''
}
