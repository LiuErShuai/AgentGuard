import { request } from './request.js'

const root = (project) => `/projects/${encodeURIComponent(project)}`
const commit = (project, sha) => `${root(project)}/commits/${encodeURIComponent(sha)}`
export const getBranches = (id, options) => request.get(`${root(id)}/branches`, options)
export const getCommits = (id, params, options) => request.get(`${root(id)}/commits`, { ...options, params })
export const getCommitDetail = (id, sha, options) => request.get(commit(id, sha), options)
export const getCommitParents = (id, sha, options) => request.get(`${commit(id, sha)}/parents`, options)
