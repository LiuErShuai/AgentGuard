import { request } from './request.js'

const projects = '/projects'
const project = (id) => `${projects}/${encodeURIComponent(id)}`

export const validateRepository = (repositoryPath, options) =>
  request.post(`${projects}/validate`, { repository_path: repositoryPath }, options)
export const getProjects = (params, options) => request.get(projects, { ...options, params })
export const createProject = (payload) => request.post(projects, payload)
export const getProject = (id, options) => request.get(project(id), options)
export const updateProject = (id, payload) => request.patch(project(id), payload)
export const deleteProject = (id) => request.delete(project(id))
export const refreshProject = (id) => request.post(`${project(id)}/refresh`)
export const getProjectStatistics = (options) => request.get(`${projects}/statistics`, options)
