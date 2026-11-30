import { request } from './request.js'

const record = (id) => `/structure-analyses/${encodeURIComponent(id)}`
const comparison = (id) => `/comparisons/${encodeURIComponent(id)}`
const list = (path, params, options) => request.get(path, { ...options, params })

export const createStructureAnalysis = (id) =>
  request.post(`${comparison(id)}/structure-analyses`, undefined, { timeout: 130_000 })
export const getStructureAnalyses = (id, params, options) =>
  list(id ? `${comparison(id)}/structure-analyses` : '/structure-analyses', params, options)
export const getStructureAvailability = (id, options) =>
  request.get(`${comparison(id)}/structure-availability`, options)
export const getStructureAnalysis = (id, options) => request.get(record(id), options)
export const getAnalyzedFiles = (id, params, options) => list(`${record(id)}/files`, params, options)
export const getAnalyzedFile = (id, file, options) =>
  request.get(`${record(id)}/files/${encodeURIComponent(file)}`, options)
export const getSymbols = (id, params, options) => list(`${record(id)}/symbols`, params, options)
export const getSymbolChanges = (id, params, options) => list(`${record(id)}/changes`, params, options)
export const getSymbolChangeDetail = (id, change, options) =>
  request.get(`${record(id)}/changes/${encodeURIComponent(change)}`, options)
export const getImports = (id, params, options) => list(`${record(id)}/imports`, params, options)
export const getCalls = (id, params, options) => list(`${record(id)}/calls`, params, options)
export const deleteStructureAnalysis = (id) => request.delete(record(id))
