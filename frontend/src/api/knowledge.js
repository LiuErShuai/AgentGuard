import { request } from './request.js'

const root = '/knowledge-bases'
const base = (id) => `${root}/${encodeURIComponent(id)}`
const jobs = (id) => `/knowledge-index-jobs/${encodeURIComponent(id)}`
const document = (id, doc) => `${base(id)}/documents/${encodeURIComponent(doc)}`
const list = (path, params, options) => request.get(path, { ...options, params })

export const listKnowledge = (params, options) => list(root, params, options)
export const createKnowledge = (payload) => request.post(root, payload)
export const getKnowledge = (id, options) => request.get(base(id), options)
export const updateKnowledge = (id, body) => request.patch(base(id), body)
export const deleteKnowledge = (id) => request.delete(base(id))
export const getKnowledgeStats = (id, params, options) => list(`${base(id)}/statistics`, params, options)
export const getDocuments = (id, params, options) => list(`${base(id)}/documents`, params, options)
export const getDocument = (id, doc, options) => request.get(document(id, doc), options)
export const deleteDocument = (id, doc) => request.delete(document(id, doc))
export const getEvidence = (id, doc, chunk, options) =>
  request.get(`${document(id, doc)}/chunks/${encodeURIComponent(chunk)}`, options)
export const getJobs = (id, params, options) => list(`${base(id)}/index-jobs`, params, options)
export const getJob = (id, options) => request.get(jobs(id), options)
export const startIndex = (id, body, rebuild) =>
  request.post(`${base(id)}/${rebuild ? 'rebuild' : 'index'}`, body)
export const cancelJob = (id) => request.post(`${jobs(id)}/cancel`)
export const retryJob = (id, consent) =>
  request.post(`${jobs(id)}/retry`, undefined, { params: { allow_external: consent } })
export const searchKnowledge = (id, body, options) =>
  request.post(`${base(id)}/search`, body, { timeout: 130_000, ...options })
