import axios from 'axios'
import { normalizeError, RequestError } from '../utils/error.js'

export const apiPrefix = __AGENTGUARD_API_PREFIX__

export const request = axios.create({ baseURL: apiPrefix, timeout: 10_000 })

request.interceptors.request.use((config) => {
  if (!config.url?.startsWith('/') || config.url.startsWith('//') ||
    config.url.includes('\\')) {
    throw new RequestError('API 请求必须使用站内路径。', { code: 'INVALID_API_PATH' })
  }
  config.headers.set('Accept', 'application/json')
  return config
})

request.interceptors.response.use(
  (response) => response.data,
  (error) => Promise.reject(normalizeError(error)),
)
