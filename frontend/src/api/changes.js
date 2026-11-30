import { request } from './request.js'

const ref = (id) => `/comparisons/${encodeURIComponent(id)}`
export const createComparison = (project, payload) =>
  request.post(`/projects/${encodeURIComponent(project)}/comparisons`, payload, { timeout: 125_000 })
export const getComparisons = (params, options) => request.get('/comparisons', { ...options, params })
export const getComparison = (id, options) => request.get(ref(id), options)
export const getChangedFiles = (id, params, options) => request.get(`${ref(id)}/files`, { ...options, params })
export const getChangedFileDetail = (id, file, options) =>
  request.get(`${ref(id)}/files/${encodeURIComponent(file)}`, options)
export const deleteComparison = (id) => request.delete(ref(id))
