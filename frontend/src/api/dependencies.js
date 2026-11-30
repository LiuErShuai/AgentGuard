import { request } from './request.js'

const collection = '/dependency-analyses'
const encode = encodeURIComponent
const record = (id) => `${collection}/${encode(id)}`
const structures = (id) => `/structure-analyses/${encode(id)}${collection}`
const get = (path, params, options) => request.get(path, { ...options, params })

export const createDependencyAnalysis = (id, body, options) =>
  request.post(structures(id), body, { timeout: 150_000, ...options })
export const getDependencyHistory = (params, options) => get(collection, params, options)
export const getStructureDependencies = (id, params, options) => get(structures(id), params, options)
export const getComparisonDependencies = (id, params, options) =>
  get(`/comparisons/${encode(id)}${collection}`, params, options)
export const getDependencyAnalysis = (id, options) => request.get(record(id), options)
export const getDependencyGraph = (id, params, options) => get(`${record(id)}/graph`, params, options)
export const getDependencyNodes = (id, params, options) => get(`${record(id)}/nodes`, params, options)
export const getDependencyEdges = (id, params, options) => get(`${record(id)}/edges`, params, options)
export const getDependencyStatistics = (id, options) => request.get(`${record(id)}/statistics`, options)
export const getCircularDependencies = (id, params, options) => get(`${record(id)}/cycles`, params, options)
export const getDirectDependencies = (id, key, params, options) =>
  get(`${record(id)}/nodes/${encode(key)}/dependencies`, params, options)
export const getDependents = (id, key, params, options) =>
  get(`${record(id)}/nodes/${encode(key)}/dependents`, params, options)
export const analyzeDirectImpact = (id, query, options) =>
  request.post(`${record(id)}/impact/direct`, query, options)
export const analyzeTransitiveImpact = (id, query, options) =>
  request.post(`${record(id)}/impact/transitive`, query, options)
export const findDependencyPath = (id, query, options) =>
  request.post(`${record(id)}/paths`, query, options)
export const getChangeImpact = (id, options) => request.get(`${record(id)}/change-impact`, options)
export const getImpactHistory = (id, params, options) =>
  get(id ? `${record(id)}/impacts` : '/dependency-impacts', params, options)
export const getImpact = (id, impact, options) => request.get(`${record(id)}/impacts/${encode(impact)}`, options)
export const deleteDependencyAnalysis = (id) => request.delete(record(id))
