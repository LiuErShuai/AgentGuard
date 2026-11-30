import { request } from './request.js'

export function getBackendHealth(options) {
  return request.get('/health', options)
}

export function getDatabaseHealth(options) {
  return request.get('/health/database', options)
}
